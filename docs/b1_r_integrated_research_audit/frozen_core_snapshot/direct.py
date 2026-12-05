"""Complete finite-scenario BTO integer formulation on ordered daily subevents."""
from fractions import Fraction as F
from .schema import validate_instance, VERSION
from .linear import Model, Expr


def timeline(d, phase):
    days = range(-d['W'], 1) if phase == 'PRE' else range(1, d['H'] + 1)
    activities = {a['id']: a for a in d['activities'] if a['phase'] == phase}
    result = []
    for t in days:
        result.append((t, 'ARRIVE', ''))
        for a in d['zero_event_order'][phase]:
            result.extend(((t, 'START', a), (t, 'FINISH', a)))
        for a in sorted(k for k, a in activities.items() if a['lead']):
            result.append((t, 'START', a))
        if phase == 'POST':
            result.extend((t, 'DELIVER', o['id']) for o in d['orders'])
        result.append((t, 'CLOSE', ''))
    return result


def build_direct(raw):
    d = validate_instance(raw)
    m = Model(metadata=dict(schema_version=VERSION, instance_id=d['id'], order_mode='BTO',
                            plan_mode=d['plan_mode'], execution_authorized=False, model='FINITE_SCENARIO_DIRECT'))
    states = {s['id']: s for s in d['states']}; acts = {a['id']: a for a in d['activities']}
    resources = {r['id']: r for r in d['resources']}; orders = {o['id']: o for o in d['orders']}
    physical = {}
    for s, item in states.items():
        physical.setdefault((item['node'], item['material']), []).append(s)
    pre = timeline(d, 'PRE'); post = timeline(d, 'POST')
    flows, inventories, releases = {}, {}, {}

    def variables(phase, omega, events):
        q = {}
        for day, kind, aid in events:
            if kind != 'START':
                continue
            a = acts[aid]
            if phase == 'PRE':
                last_usage = max([a['lead'], *(int(j) for k in a['resources'].values() for j in k)])
                if day + last_usage > 0:
                    continue
            elif a['order'] and day < orders[a['order']]['release']:
                continue
            q[aid, day] = m.var(f'q|{phase}|{omega}|{aid}|{day}', a['max_batch'], phase)
        flows[phase, omega] = q
        return q

    def capacities(phase, omega, q, scenario=None):
        for h, r in resources.items():
            dates = r['pre'] if phase == 'PRE' else r['post']
            for time, nominal in dates.items():
                t = int(time)
                load = sum((F(a['resources'].get(h, {}).get(str(t - day), 0)) * value
                            for (aid, day), value in q.items() for a in (acts[aid],)), Expr())
                cap = nominal if phase == 'PRE' else scenario['capacity'][h][time]
                if phase == 'POST':
                    load += F(r['past_occupation'][time])
                    load += sum((F(l['occupation'].get(h, 0)) * l['quantity'] for l in d['history']
                                 if l['dispatch'] <= t < l['arrival'] + scenario['history_delay'][l['id']]), F(0))
                m.row(f'resource|{phase}|{omega}|{h}|{t}', load, rhs=F(cap))
            if phase == 'PRE':
                total = sum((sum((F(v) for v in acts[aid]['resources'].get(h, {}).values()), F(0)) * value
                             for (aid, day), value in q.items()), Expr())
                m.row(f'quota|{h}', total, rhs=F(r['total_pre']))

    def storage(phase, omega, event, balances, locked, changed=None):
        for group, ss in physical.items():
            if changed is not None and not set(ss)&changed:
                continue
            cap = states[ss[0]]['pre_capacity' if phase == 'PRE' else 'capacity']
            m.row(f'stockcap|{phase}|{omega}|{event}|{group}',
                  sum((balances[s] + locked.get(s, 0) for s in ss), Expr()), rhs=cap)
        for n in d['nodes']:
            if changed is not None and not any(states[s]['node']==n['id'] for s in changed):
                continue
            load = sum((F(item['volume']) * (balances[s] + locked.get(s, 0)) for s, item in states.items()
                        if item['node'] == n['id']), Expr())
            m.row(f'nodecap|{phase}|{omega}|{event}|{n["id"]}', load,
                  rhs=F(n['pre_capacity' if phase == 'PRE' else 'capacity']))

    prepq = variables('PRE', '', pre); capacities('PRE', '', prepq)
    previous = {s: Expr() for s in states}; cost = Expr(); exposure = {s: Expr() for s in states}
    for (aid, day), q in prepq.items():
        a = acts[aid]; cost += (F(a['cost']) + F(a['pipeline_cost']) * a['lead']) * q

    def net_at(events, index, phase, q):
        t, kind, aid = events[index]
        delta = {s: Expr() for s in states}
        if kind == 'START' and (aid, t) in q:
            for s, coef in acts[aid]['inputs'].items():
                delta[s] -= coef * q[aid, t]
        completions = []
        if kind == 'FINISH' and (aid, t) in q:
            completions.append((acts[aid], q[aid, t]))
        if kind == 'ARRIVE':
            completions += [(acts[a], value) for (a, day), value in q.items() if acts[a]['lead'] > 0 and day + acts[a]['lead'] == t]
        for a, quantity in completions:
            for s, coef in a['outputs'].items():
                delta[s] += coef * quantity
        return delta

    for index, event in enumerate(pre):
        delta = net_at(pre, index, 'PRE', prepq)
        changed={s for s,e in delta.items() if e.terms or e.constant}
        balances=previous.copy()
        for s in sorted(changed):
            balances[s]=m.var(f'J|{s}|{index}',states[s]['bound'],'PRE')
            m.row(f'pre_balance|{s}|{index}', balances[s] - previous[s] - delta[s], '=')
        for s in states:
            gap = pre[index + 1][0] - event[0] if index + 1 < len(pre) else 0
            exposure[s] += gap * balances[s]
            cost += F(states[s]['holding_cost']) * gap * balances[s]
        storage('PRE', '', index, balances, {},changed)
        previous = balances
    terminal = {s: m.var('X|' + s, item['bound'] if item['terminal'] else 0, 'PRE') for s, item in states.items()}
    for s in states:
        m.row('terminal|' + s, terminal[s] - previous[s], '=')
    m.row('budget', cost, rhs=F(d['budget']))
    demand_upper = sum(o['weight'] * o['demand'] for o in orders.values())
    eta = m.var('eta', demand_upper, 'MASTER')
    pipelines = {}; services = {}; delivery_map = {}
    for scenario in d['scenarios']:
        w = scenario['id']; q = variables('POST', w, post); capacities('POST', w, q, scenario)
        k = {}
        for s, item in states.items():
            if item['locked']:
                for t in range(d['H'] + 1):
                    rho = F(scenario['release'][s][str(t)])
                    v = m.var(f'K|{w}|{s}|{t}', item['bound'], w)
                    residual = rho.numerator * terminal[s] - rho.denominator * v
                    m.row(f'floor_upper|{w}|{s}|{t}', residual, rhs=rho.denominator - 1)
                    m.row(f'floor_lower|{w}|{s}|{t}', -1 * residual)
                    k[s, t] = v
        releases[w] = k
        previous = {s: item['initial'] + (k[s, 0] if item['locked'] else terminal[s]) for s, item in states.items()}
        locked = {s: terminal[s] - k[s, 0] for s, item in states.items() if item['locked']}
        storage('POST', w, 'REVEAL', previous, locked)
        deliveries = {}; service = Expr()
        for index, event in enumerate(post):
            t, kind, aid = event; delta = net_at(post, index, 'POST', q)
            if kind == 'ARRIVE':
                for s, item in states.items():
                    if item['locked']:
                        delta[s] += k[s, t] - k[s, t - 1]
                for lot in d['history']:
                    if t == lot['arrival'] + scenario['history_delay'][lot['id']]:
                        delta[lot['state']] += lot['quantity']
            if kind == 'DELIVER':
                order = orders[aid]
                y = m.var(f'y|{w}|{aid}|{t}', order['demand'] if t >= order['release'] else 0, w)
                deliveries[aid, t] = y; delta[order['state']] -= y
                if t <= order['due']:
                    service += order['weight'] * y
            changed={s for s,e in delta.items() if e.terms or e.constant}
            balances=previous.copy()
            for s in sorted(changed):
                balances[s]=m.var(f'F|{w}|{s}|{index}',states[s]['bound'],w)
                m.row(f'post_balance|{w}|{s}|{index}', balances[s] - previous[s] - delta[s], '=')
            locked = {s: terminal[s] - k[s, t] for s, item in states.items() if item['locked']}
            storage('POST', w, index, balances, locked,changed); previous = balances
        for o in orders.values():
            m.row(f'demand|{w}|{o["id"]}', sum((v for (oid, t), v in deliveries.items() if oid == o['id']), Expr()), rhs=o['demand'])
            m.row(f'assembly_count|{w}|{o["id"]}', sum((v for (a, t), v in q.items() if acts[a]['order'] == o['id']), Expr()), rhs=o['demand'])
        for i, p in enumerate(d['plans']):
            load = sum((F(p['activities'].get(a, 0)) * v for (a, t), v in q.items() if t == p['day']), Expr())
            m.row(f'plan|{w}|{i}', load, '=' if d['plan_mode'] == 'FIXED' else '<=', p['amount'])
        m.row(f'worst_service|{w}', eta - service)
        services[w] = service; delivery_map[w] = deliveries
        pipelines[w] = dict(new=sum((v for (a, t), v in q.items() if t + acts[a]['lead'] > d['H']), Expr()),
                            new_by_activity={a:sum((v for (aid,t),v in q.items() if aid==a and t+acts[a]['lead']>d['H']),Expr())
                                             for a in acts if acts[a]['phase']=='POST'},
                            historical=[l['id'] for l in d['history'] if l['arrival'] + scenario['history_delay'][l['id']] > d['H']])
    m.objectives = [('max', eta), ('min', cost)]
    m.metadata.update(statistics=m.statistics(), terminal_columns={s: next(iter(v.terms)) for s, v in terminal.items()},
                      pre_events=len(pre), post_events=len(post), finite_state_bound_proof='GROSS_SUPPLY',
                      primary_then_certified_secondary=True)
    m.context = dict(instance=d, flows=flows, terminal=terminal, cost=cost, exposure=exposure,
                     release=releases, services=services, deliveries=delivery_map, pipelines=pipelines,
                     pre_events=pre, post_events=post)
    if 'fixed_terminal' in d:
        from .execution import fix_terminal_policy
        fix_terminal_policy(m, d['fixed_terminal'])
    return m
