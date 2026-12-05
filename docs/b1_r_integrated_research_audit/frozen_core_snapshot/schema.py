"""Strict, rational JSON contract for the BTO finite-event implementation domain."""
from copy import deepcopy
from fractions import Fraction as F
from collections import Counter

VERSION = 'B1-P1-0.1'
EVIDENCE = {'RAW_CASE', 'DERIVED', 'PHYSICAL_BOUND', 'LITERATURE_PROXY', 'DESIGN_FACTOR', 'UNKNOWN'}


def rational(value):
    if isinstance(value, (float, bool)) or value is None:
        raise ValueError('use exact integer or rational string, never missing/float/bool')
    return F(value)


def nonnegative(value):
    v = rational(value)
    if v < 0:
        raise ValueError('negative physical quantity or cost')
    return v


def integer(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError('integer domain')
    return value


def unique(rows, key='id'):
    result = {r[key]: r for r in rows}
    if len(result) != len(rows) or any(not isinstance(k, str) or not k or '|' in k for k in result):
        raise ValueError('duplicate/empty/unsafe identity')
    return result


def exact_keys(row, required, optional=()):
    required=set(required.split());allowed=required|set(optional)
    if set(row)-allowed or required-set(row):
        raise ValueError('missing/unsupported fields: '+str((required-set(row),set(row)-allowed)))


def zero_order(activities, phase):
    """Topological activity order. Zero-lead material cycles are outside this domain."""
    zero = [a for a in activities if a['phase'] == phase and a['lead'] == 0]
    graph = {a['id']: set() for a in zero}
    for a in zero:
        if set(a['inputs']) & set(a['outputs']):
            raise ValueError('zero-day self cycle')
        for b in zero:
            if a['id'] != b['id'] and set(a['outputs']) & set(b['inputs']):
                graph[b['id']].add(a['id'])
    order = []
    while graph:
        ready = sorted(k for k, deps in graph.items() if not deps)
        if not ready:
            raise ValueError('zero-day cycle')
        for k in ready:
            order.append(k); del graph[k]
        for deps in graph.values():
            deps.difference_update(ready)
    return order


def validate_instance(raw):
    """Missing fields raise; defaults never invent numerical case parameters."""
    d = deepcopy(raw)
    exact_keys(d,'schema_version id scope W H budget order_mode plan_mode cost_accounting qualification_source parameter_evidence zero_event_order nodes states activities orders resources plans history scenarios',('fixed_terminal',))
    unique([{'id':d['id']}])
    if d['schema_version'] != VERSION or d['order_mode'] != 'BTO':
        raise ValueError('unsupported version or MTS (allocation proof deferred)')
    integer(d['W']); integer(d['H'], 1); nonnegative(d['budget'])
    if d['plan_mode'] not in ('FIXED', 'UPPER'):
        raise ValueError('independent plan mode required')
    for group in ('time', 'stock', 'flow', 'resource', 'cost', 'risk', 'order'):
        e = d['parameter_evidence'][group]
        if e['category'] not in EVIDENCE - {'UNKNOWN'} or not isinstance(e['source'],str) or not e['source'] or not isinstance(e['unit'],str) or not e['unit']:
            raise ValueError('active parameter evidence/unit is missing')
    if not d['qualification_source'] or not d['cost_accounting'] == 'FLOW_INCREMENTAL_NO_TERMINAL_VALUE':
        raise ValueError('qualification/cost accounting contract')
    nodes = unique(d['nodes']); states = unique(d['states']); acts = unique(d['activities'])
    resources = unique(d['resources']); orders = unique(d['orders']); scenarios = unique(d['scenarios'])
    if not nodes or not states or not orders or not scenarios:
        raise ValueError('empty model domain')
    for n in nodes.values():
        exact_keys(n,'id pre_capacity capacity')
        nonnegative(n['pre_capacity']); nonnegative(n['capacity'])
    physical = {}
    for s in states.values():
        exact_keys(s,'id node material unit volume initial terminal locked holding_cost bound pre_capacity capacity')
        if s['node'] not in nodes or not isinstance(s['material'],str) or not s['material'] or not isinstance(s['unit'],str) or not s['unit']:
            raise ValueError('invalid physical state')
        integer(s['initial']); integer(s['bound']); nonnegative(s['volume'])
        integer(s['pre_capacity']); integer(s['capacity']); nonnegative(s['holding_cost'])
        if type(s['terminal']) is not bool or type(s['locked']) is not bool:
            raise ValueError('fixed cohort qualification required')
        signature = (s['capacity'], s['pre_capacity'], s['volume'], s['unit'])
        key = s['node'], s['material']
        if key in physical and physical[key] != signature:
            raise ValueError('physical SKU attributes must agree across labels')
        physical[key] = signature
        if s['bound'] < s['initial']:
            raise ValueError('invalid finite variable bound')
    for r in resources.values():
        exact_keys(r,'id unit interface pre total_pre post past_occupation')
        if r['interface'] not in ('S', 'P', 'D') or not r['unit']:
            raise ValueError('resource interface')
        if set(r['pre'])!={str(t) for t in range(-d['W'],1)} or set(r['post'])!=set(r['past_occupation']):
            raise ValueError('resource calendar/occupation domain')
        for t in range(-d['W'], 1):
            nonnegative(r['pre'][str(t)])
        for t in range(1, d['H'] + 1):
            nonnegative(r['post'][str(t)]); nonnegative(r['past_occupation'][str(t)])
        for time,cap in r['post'].items():
            if not isinstance(time,str) or str(int(time))!=time or int(time)<1:
                raise ValueError('noncanonical post resource day')
            nonnegative(cap);nonnegative(r['past_occupation'][time])
        nonnegative(r['total_pre'])
    for a in acts.values():
        exact_keys(a,'id phase kind inputs outputs lead cost pipeline_cost resources order max_batch')
        if a['phase'] not in ('PRE', 'POST') or a['kind'] not in ('PURCHASE', 'PRODUCTION', 'TRANSPORT', 'ASSEMBLY'):
            raise ValueError('activity domain')
        integer(a['lead']); integer(a['max_batch'])
        nonnegative(a['cost']); nonnegative(a['pipeline_cost'])
        if not a['outputs'] or a['kind'] == 'PURCHASE' and a['inputs']:
            raise ValueError('purchase/production balance')
        if not a['inputs'] and a['kind'] != 'PURCHASE':
            raise ValueError('free non-purchase output')
        for s, qty in list(a['inputs'].items()) + list(a['outputs'].items()):
            if s not in states:
                raise ValueError('unqualified state in activity')
            integer(qty, 1)
        for h, kernel in a['resources'].items():
            if h not in resources:
                raise ValueError('unqualified resource')
            if a['phase']=='PRE' and (len(kernel)!=1 or any(rational(v)<=0 for v in kernel.values())):
                raise ValueError('multi-day PRE or noncanonical zero kernel needs independent quota scope; use one positive coefficient or omit the resource')
            interface=resources[h]['interface']
            if interface=='S' and (a['kind']!='PURCHASE' or set(kernel)!={str(a['lead'])}):
                raise ValueError('supply availability counts purchase completion day')
            if interface=='D' and (a['kind']!='TRANSPORT' or set(kernel)!={'0'}):
                raise ValueError('departure interruption is transport startup only')
            for offset, coef in kernel.items():
                if not isinstance(offset,str) or str(int(offset))!=offset:
                    raise ValueError('noncanonical resource kernel offset')
                integer(int(offset)); nonnegative(coef)
                if a['phase'] == 'POST':
                    for day in range(1, d['H'] + 1):
                        r = resources[h]
                        nonnegative(r['post'][str(day + int(offset))])
                        nonnegative(r['past_occupation'][str(day + int(offset))])
        if a['kind']=='TRANSPORT':
            def cargo(mapping):
                total=Counter()
                for s,quantity in mapping.items():total[states[s]['material'],states[s]['unit']]+=quantity
                return total
            if cargo(a['inputs'])!=cargo(a['outputs']):
                raise ValueError('transport cannot convert physical material')
            if {states[s]['node'] for s in a['inputs']} & {states[s]['node'] for s in a['outputs']}:
                raise ValueError('transport requires distinct physical nodes')
        if a['kind']=='PRODUCTION':
            def physical(mapping):
                total=Counter()
                for s,qty in mapping.items():total[states[s]['node'],states[s]['material'],states[s]['unit']]+=qty
                return total
            if physical(a['inputs'])==physical(a['outputs']) and a['inputs']!=a['outputs']:
                raise ValueError('pure cohort relabel needs an independently specified qualification process; unsupported')
        if a['kind'] == 'ASSEMBLY':
            if a['phase'] != 'POST' or a['order'] not in orders:
                raise ValueError('BTO prep assembly or missing order')
            o = orders[a['order']]
            if a['outputs'] != {o['state']: 1}:
                raise ValueError('one complete vehicle per assembly batch')
        elif a['order'] is not None:
            raise ValueError('only final assembly has order identity')
    cars = set()
    for o in orders.values():
        exact_keys(o,'id state demand release due weight')
        integer(o['demand'], 1); integer(o['release'], 1); integer(o['due'], o['release']); integer(o['weight'], 1)
        if o['state'] not in states or o['state'] in cars:
            raise ValueError('BTO order state must be unique')
        cars.add(o['state'])
        if states[o['state']]['initial'] or states[o['state']]['terminal']:
            raise ValueError('BTO initial or protective cars prohibited')
        producers = [a for a in acts.values() if o['state'] in a['outputs']]
        if not producers or any(a['kind'] != 'ASSEMBLY' or a['order'] != o['id'] for a in producers):
            raise ValueError('BTO procurement/relabel shortcut')
    history = unique(d['history'])
    for lot in history.values():
        exact_keys(lot,'id state quantity dispatch arrival in_initial occupation')
        if lot['state'] not in states or lot['state'] in cars or lot['in_initial'] is not False:
            raise ValueError('historical identity overlaps initial/BTO car')
        integer(lot['quantity'], 1); integer(lot['arrival'], 1)
        if type(lot['dispatch']) is not int or lot['dispatch'] > 0:
            raise ValueError('not a pre-reveal history lot')
        for h, coefficient in lot['occupation'].items():
            if h not in resources:
                raise ValueError('history resource qualification')
            nonnegative(coefficient)
    for s in states.values():
        # A safe bound independent of same-period consumption; no free unbounded source.
        supply = s['initial'] + sum(l['quantity'] for l in history.values() if l['state'] == s['id'])
        for a in acts.values():
            days = d['W'] + 1 if a['phase'] == 'PRE' else d['H']
            supply += a['outputs'].get(s['id'], 0) * a['max_batch'] * days
        if s['bound'] < supply:
            raise ValueError('state bound lacks safe gross-supply proof: ' + s['id'])
    for omega in scenarios.values():
        exact_keys(omega,'id capacity history_delay release')
        if set(omega['capacity']) != set(resources) or set(omega['history_delay']) != set(history):
            raise ValueError('incomplete scenario resources/history')
        locked = {s for s, item in states.items() if item['locked']}
        if set(omega['release']) != locked:
            raise ValueError('incomplete cumulative release')
        for h, r in resources.items():
            if set(omega['capacity'][h]) != set(r['post']):
                raise ValueError('scenario capacity tail not complete')
            for t, cap in omega['capacity'][h].items():
                if nonnegative(cap) > rational(r['post'][t]):
                    raise ValueError('risk increases capacity')
        for qty in omega['history_delay'].values():
            integer(qty)
        for rho in omega['release'].values():
            if set(rho) != {str(t) for t in range(d['H'] + 1)}:
                raise ValueError('release boundary/horizon incomplete')
            values = [rational(rho[str(t)]) for t in range(d['H'] + 1)]
            if any(not 0 <= v <= 1 for v in values) or values != sorted(values):
                raise ValueError('cumulative release cannot relock')
    for p in d['plans']:
        exact_keys(p,'day amount activities')
        integer(p['day'], 1); integer(p['amount'])
        if p['day'] > d['H'] or not p['activities']:
            raise ValueError('invalid plan day')
        for a, coefficient in p['activities'].items():
            if a not in acts or acts[a]['phase'] != 'POST':
                raise ValueError('invalid plan qualification')
            integer(coefficient, 1)
    if set(d['zero_event_order'])!={'PRE','POST'}:
        raise ValueError('explicit ex-ante event order required')
    for phase in ('PRE','POST'):
        legal=zero_order(d['activities'],phase);specified=d['zero_event_order'][phase]
        if len(set(specified))!=len(specified) or set(specified)!=set(legal):
            raise ValueError('incomplete zero-event order')
        position={a:i for i,a in enumerate(specified)}
        for a in specified:
            for b in specified:
                if set(acts[a]['outputs'])&set(acts[b]['inputs']) and position[a]>=position[b]:
                    raise ValueError('event order violates material dependency')
    return d
