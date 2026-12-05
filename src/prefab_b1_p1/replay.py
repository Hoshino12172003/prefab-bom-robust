"""Deterministic event replay of supplied flows (not an optimizer)."""
from fractions import Fraction as F
from .direct import timeline


def replay(model, flows, deliveries, eta=None):
    """Fill all state/floor columns from independently supplied integer decisions."""
    d = model.context['instance']; states = {s['id']: s for s in d['states']}
    acts = {a['id']: a for a in d['activities']}
    values = {key: 0 for key in model.variables}
    for key, value in flows.items():
        phase, w, a, day = key
        name = f'q|{phase}|{w}|{a}|{day}'
        if name not in values:
            raise ValueError('unqualified flow ' + name)
        values[name] = value
    for (w, order, day), value in deliveries.items():
        name = f'y|{w}|{order}|{day}'
        if name not in values:
            raise ValueError('unqualified delivery')
        values[name] = value

    def run(phase, w, balances, scenario=None):
        for index, (t, kind, aid) in enumerate(timeline(d, phase)):
            if kind == 'ARRIVE':
                for (p, ww, a, start), qty in flows.items():
                    if p == phase and ww == w and acts[a]['lead'] and start + acts[a]['lead'] == t:
                        for s, coef in acts[a]['outputs'].items():
                            balances[s] += coef * qty
                if phase == 'POST':
                    for s, item in states.items():
                        if item['locked']:
                            balances[s] += values[f'K|{w}|{s}|{t}'] - values[f'K|{w}|{s}|{t-1}']
                    for lot in d['history']:
                        if lot['arrival'] + scenario['history_delay'][lot['id']] == t:
                            balances[lot['state']] += lot['quantity']
            elif kind == 'START':
                qty = flows.get((phase, w, aid, t), 0)
                for s, coef in acts[aid]['inputs'].items():
                    balances[s] -= coef * qty
            elif kind == 'FINISH':
                qty = flows.get((phase, w, aid, t), 0)
                for s, coef in acts[aid]['outputs'].items():
                    balances[s] += coef * qty
            elif kind == 'DELIVER':
                order = next(o for o in d['orders'] if o['id'] == aid)
                balances[order['state']] -= deliveries.get((w, aid, t), 0)
            for s, qty in balances.items():
                name = f'J|{s}|{index}' if phase == 'PRE' else f'F|{w}|{s}|{index}'
                if name in values:values[name] = qty
        return balances

    terminal = run('PRE', '', dict.fromkeys(states, 0))
    for s, qty in terminal.items():
        values['X|' + s] = qty
    services = []
    for scenario in d['scenarios']:
        w = scenario['id']; initial = {}
        for s, item in states.items():
            if item['locked']:
                for t in range(d['H'] + 1):
                    values[f'K|{w}|{s}|{t}'] = (F(scenario['release'][s][str(t)]) * terminal[s]).__floor__()
                free = values[f'K|{w}|{s}|0']
            else:
                free = terminal[s]
            initial[s] = item['initial'] + free
        run('POST', w, initial, scenario)
        services.append(sum(o['weight'] * qty for (ww, oid, t), qty in deliveries.items() if ww == w
                            for o in d['orders'] if o['id'] == oid and o['release'] <= t <= o['due']))
    values['eta'] = min(services) if eta is None else eta
    return values


def operational_accounting(model,assignment):
    """Derived order and pipeline records; no extra decision or duplicated inventory."""
    d=model.context['instance'];result=dict(orders={},pre_pipeline_batches={},post_terminal_pipeline={})
    for w,deliveries in model.context['deliveries'].items():
        result['orders'][w]={}
        for o in d['orders']:
            quantities={t:e.value(assignment) for (oid,t),e in deliveries.items() if oid==o['id']}
            total=sum(quantities.values());ontime=sum(q for t,q in quantities.items() if t<=o['due'])
            result['orders'][w][o['id']]=dict(delivered=int(total),ontime=int(ontime),late=int(total-ontime),
                unmet=o['demand']-int(total),backlog={str(t):o['demand']-int(sum(q for day,q in quantities.items() if day<=t))
                                                   for t in range(o['release'],d['H']+1)})
    for a in d['activities']:
        if a['phase']=='PRE':
            result['pre_pipeline_batches'][a['id']]={str(t):int(sum(expr.value(assignment)
                for (aid,start),expr in model.context['flows']['PRE',''].items() if aid==a['id'] and start<=t<start+a['lead']))
                for t in range(-d['W'],1)}
    for w,values in model.context['pipelines'].items():
        result['post_terminal_pipeline'][w]=dict(new_batches_by_activity={a:int(expr.value(assignment)) for a,expr in values['new_by_activity'].items()},
                                                  historical_lot_ids=values['historical'])
    return result
