"""Predeclared SYNTHETIC_VERIFICATION_ONLY instances, never automotive estimates."""
from copy import deepcopy
from itertools import product
from fractions import Fraction as F
from .schema import VERSION,zero_order

SCOPE = 'SYNTHETIC_VERIFICATION_ONLY'


def state(s, node='N', material=None, initial=0, terminal=False, locked=False, holding='0', cap=10000):
    return dict(id=s, node=node, material=material or s, unit='item', volume=1, initial=initial,
                terminal=terminal, locked=locked, holding_cost=holding, bound=10000,
                pre_capacity=cap, capacity=cap)


def activity(a, phase, inputs, outputs, lead=0, kind='PRODUCTION', cost='0', resources=None, order=None, bound=2):
    return dict(id=a, phase=phase, kind=kind, inputs=inputs, outputs=outputs, lead=lead,
                cost=cost, pipeline_cost='0', resources=resources or {}, order=order, max_batch=bound)


def resource(h, W, H, cap=2, quota=2, interface='P', tail=0):
    return dict(id=h, unit='batch/day', interface=interface,
                pre={str(t): cap for t in range(-W, 1)}, total_pre=quota,
                post={str(t): cap for t in range(1, H + tail + 1)},
                past_occupation={str(t): 0 for t in range(1, H + tail + 1)})


def base(name, states, activities, orders, W=0, H=1, budget=20, resources=()):
    return dict(schema_version=VERSION, id=name, scope=SCOPE, W=W, H=H, budget=budget,
                order_mode='BTO', plan_mode='UPPER', cost_accounting='FLOW_INCREMENTAL_NO_TERMINAL_VALUE',
                qualification_source='Synthetic explicit state/activity qualification table',
                zero_event_order={phase:zero_order(activities,phase) for phase in ('PRE','POST')},
                parameter_evidence={k: dict(category='DESIGN_FACTOR', source=SCOPE + ':' + name,
                                            unit=u) for k, u in dict(time='day', stock='item', flow='batch',
                                            resource='batch/day or dedicated batch quota', cost='normalized reference kit cost',
                                            risk='dimensionless cumulative fraction', order='complete vehicle').items()},
                nodes=[dict(id=n, pre_capacity=100000, capacity=100000) for n in sorted({s['node'] for s in states})],
                states=states, activities=activities, orders=orders, resources=list(resources),
                plans=[], history=[], scenarios=[])


def order(o, s, demand=1, release=1, due=1):
    return dict(id=o, state=s, demand=demand, release=release, due=due, weight=1)


def nominal(d, name='NR'):
    return dict(id=name, capacity={r['id']: deepcopy(r['post']) for r in d['resources']},
                history_delay={l['id']: 0 for l in d['history']},
                release={s['id']: {str(t): '1' for t in range(d['H'] + 1)} for s in d['states'] if s['locked']})


def simple(name='no_risk', initial=1):
    d = base(name, [state('raw', initial=initial), state('car')],
             [activity('assemble', 'POST', {'raw': 1}, {'car': 1}, kind='ASSEMBLY', order='o', bound=1)],
             [order('o', 'car')])
    d['scenarios'] = [nominal(d)]; return d


def t1(name='T1_base', da=1, db=1, h=1, k=1, budget=4, ca=3, cb=3, cc=1, source=6):
    # All material value enters via one purchase, processing increments once.
    if ca < cc or cb < cc:
        raise ValueError('flow implementation requires nonnegative incremental processing')
    W = 0; H = 1
    rs = [resource('pre_process', W, H, k, k), resource('source', W, H, source, source, 'S'),
          resource('convA', W, H, da, 0), resource('convB', W, H, h, 0),
          resource('finishA', W, H, da, 0), resource('finishB', W, H, db, 0)]
    acts = [activity('purchase', 'PRE', {}, {'C': 1}, kind='PURCHASE', cost=str(cc), resources={'source': {'0': 1}}, bound=source),
            activity('preA', 'PRE', {'C': 1}, {'A': 1}, cost=str(ca-cc), resources={'pre_process': {'0': 1}}, bound=da),
            activity('preB', 'PRE', {'C': 1}, {'B': 1}, cost=str(cb-cc), resources={'pre_process': {'0': 1}}, bound=db),
            activity('postA', 'POST', {'C': 1}, {'A': 1}, resources={'convA': {'0': 1}}, bound=da),
            activity('postB', 'POST', {'C': 1}, {'B': 1}, resources={'convB': {'0': 1}}, bound=db),
            activity('finalA', 'POST', {'A': 1}, {'carA': 1}, kind='ASSEMBLY', order='a', resources={'finishA': {'0': 1}}, bound=da),
            activity('finalB', 'POST', {'B': 1}, {'carB': 1}, kind='ASSEMBLY', order='b', resources={'finishB': {'0': 1}}, bound=db)]
    d = base(name, [state('C', terminal=True), state('A', terminal=True), state('B', terminal=True), state('carA'), state('carB')],
             acts, [order('a', 'carA', da), order('b', 'carB', db)], budget=budget, resources=rs)
    r1 = nominal(d, 'R1'); r2 = nominal(d, 'R2')
    r1['capacity']['convA']['1'] = 0; r1['capacity']['finishB']['1'] = 0
    r2['capacity']['finishA']['1'] = 0
    d['scenarios'] = [r1, r2]; return d


def t1_reference(da, db, h, k, budget, ca, cb, cc, source, extra=()):
    """Independent endpoint finite enumeration, not the MILP matrix/row builder."""
    rows = []
    for a, b, x in product(range(da+1), range(db+1), range(source+1)):
        cost = ca*a + cb*b + cc*x
        if a+b <= k and a+b+x <= source and cost <= budget and all(ra*a+rb*b+rx*x <= rhs for ra, rb, rx, rhs in extra):
            rows.append(dict(policy=[a, b, x], service=min(a, b+min(x, h), da, db), cost=cost))
    v = max(r['service'] for r in rows); c = min(r['cost'] for r in rows if r['service'] == v)
    policies = [r['policy'] for r in rows if r['service'] == v and r['cost'] == c]
    return dict(service=v, cost=c, optimal_policies=policies,
                policy_coordinates=['A', 'B', 'C'], policy_ranges={s: [min(p[i] for p in policies), max(p[i] for p in policies)]
                for i, s in enumerate(('A', 'B', 'C'))}, reference_method='INDEPENDENT_ENDPOINT_ENUMERATION',
                feasible_policy_count=len(rows), certification='PRE_SOLVER_REFERENCE')


def catalog():
    """Freeze definitions and expected answers before any SDK authorization."""
    cases = []
    def add(d, service, cost=0, reason='', **extra):
        cases.append(dict(instance=d, expected=dict(feasible=True, service=service, cost=cost,
                          reference_method='HAND_CALCULATION', derivation=reason, **extra)))
    add(simple(), 1, reason='one raw item, one one-unit complete BTO order')
    d = simple('multilevel'); d['states'].append(state('mid'))
    d['activities'].insert(0, activity('convert', 'POST', {'raw': 1}, {'mid': 1}, bound=1))
    d['activities'][-1]['inputs'] = {'mid': 1}
    add(d, 1, reason='one raw -> one mid -> one complete vehicle, acyclic zero-day chain')
    d = simple('shared_component'); d['states'].append(state('car2')); d['orders'].append(order('o2', 'car2'))
    d['activities'].append(activity('assemble2', 'POST', {'raw': 1}, {'car2': 1}, kind='ASSEMBLY', order='o2', bound=1))
    add(d, 1, reason='two products compete for one component; sum service <=1',
        optimal_order_allocations=[[1, 0], [0, 1]])
    d = simple('multi_input_output'); d['states'] += [state('aux', initial=1), state('A'), state('B'), state('car2')]
    d['orders'].append(order('o2', 'car2'))
    d['activities'][0]['inputs'] = {'A': 1}
    d['activities'] += [activity('coprocess', 'POST', {'raw': 1, 'aux': 1}, {'A': 1, 'B': 1}, bound=1),
                        activity('assemble2', 'POST', {'B': 1}, {'car2': 1}, kind='ASSEMBLY', order='o2', bound=1)]
    add(d, 2, reason='one joint batch consumes both inputs once, produces A and B once')
    for W in (0, 1, 2):
        d = simple(f'window_{W}', initial=0); d['W'] = W
        d['states'][0]['terminal'] = True
        d['activities'].insert(0, activity('purchase', 'PRE', {}, {'raw': 1}, lead=1, kind='PURCHASE', cost='1', bound=1))
        add(d, int(W >= 1), int(W >= 1), 'one-day acquisition must start at -1 or earlier; no pipeline at reveal')
    for name, args in [('T1_base', (1,1,1,1,4,3,3,1,6)),
                       ('T1_piecewise', (3,3,1,5,8,1,2,1,6)),
                       ('T1_equal_cost_multiopt', (2,2,2,4,8,2,2,2,6)),
                       ('T1_budget_only', (2,2,1,3,2,1,2,1,6)),
                       ('T1_capacity_only', (2,2,1,1,5,1,2,1,6)),
                       ('T1_joint_resources', (2,2,1,3,5,1,2,1,6))]:
        da,db,h,k,budget,ca,cb,cc,source = args
        d = t1(name, da,db,h,k,budget,ca,cb,cc,source)
        expected = t1_reference(da,db,h,k,budget,ca,cb,cc,source)
        expected['feasible'] = True; expected['derivation'] = 'B1-R T1 hypotheses; complete shared kit; fixed linear flow costs; no holding charge'
        cases.append(dict(instance=d, expected=expected))
    d = t1('T1_general_resource_interval', 2,2,1,3,5,1,2,1,3)
    expected = t1_reference(2,2,1,3,5,1,2,1,3)
    expected.update(feasible=True, derivation='general source row a+b+x<=3 truncates target2 requiring4 kits')
    cases.append(dict(instance=d, expected=expected))
    d = simple('BTO_release'); d['H'] = 2; d['orders'][0].update(release=2, due=2)
    add(d, 1, reason='final assembly day1 absent; day2 zero-lead assembly/delivery allowed')
    d = simple('history'); d['H'] = 2; d['states'][0]['initial'] = 0
    d['history'] = [dict(id='lot1', state='raw', quantity=1, dispatch=0, arrival=1, in_initial=False, occupation={}),
                    dict(id='lot2', state='raw', quantity=1, dispatch=0, arrival=3, in_initial=False, occupation={})]
    d['scenarios'] = [nominal(d)]
    add(d, 1, reason='one lot arrives before deadline; second lot remains terminal historical pipeline')
    d = simple('locked_release'); d['W'] = 0; d['H'] = 2
    d['states'][0].update(initial=0, terminal=True, locked=True)
    d['activities'].insert(0, activity('purchase', 'PRE', {}, {'raw': 1}, kind='PURCHASE', cost='1', bound=1))
    d['scenarios'] = [nominal(d)]; d['scenarios'][0]['release']['raw'] = {'0':'1/2','1':'1/2','2':'1'}
    d['orders'][0]['due'] = 2
    add(d, 1, 1, 'floor(1/2*1)=0 at boundary and day1; only day2 releases one')
    d = simple('hard_storage_infeasible', initial=1); d['states'][0]['capacity'] = 0
    cases.append(dict(instance=d, expected=dict(feasible=False, service=None, cost=None, reference_method='HAND_CONTRADICTION',
                                               derivation='reveal stock1 exceeds capacity0 before any recourse action')))
    for mode in ('FIXED', 'UPPER'):
        d = simple('plan_' + mode); d['plan_mode'] = mode
        d['resources'] = [resource('assembly', 0,1,1,0)]
        d['activities'][0]['resources'] = {'assembly': {'0': 1}}
        d['plans'] = [dict(day=1, amount=1, activities={'assemble':1})]
        d['scenarios'] = [nominal(d)]; d['scenarios'][0]['capacity']['assembly']['1'] = 0
        cases.append(dict(instance=d, expected=dict(feasible=mode=='UPPER', service=0 if mode=='UPPER' else None,
                          cost=0 if mode=='UPPER' else None, reference_method='HAND_CONTRADICTION_OR_ZERO',
                          derivation='FIXED q=1 conflicts cap0; UPPER q=0 allowed')))
    d = simple('legal_JIT'); d['W'] = 1; d['states'][0].update(initial=0, terminal=True, holding_cost='1')
    d['activities'].insert(0, activity('purchase', 'PRE', {}, {'raw':1}, kind='PURCHASE', cost='1', bound=1))
    add(d, 1, 1, 'buy at0, hold zero days; buy at-1 costs2, no artificial minimum dwell')
    d = simple('nonzero_exposure'); d['W'] = 1
    d['states'][0].update(initial=0, terminal=True, holding_cost='1')
    d['resources'] = [resource('purchase',1,1,1,1,'S')]
    d['resources'][0]['pre']['0'] = 0
    d['activities'].insert(0, activity('purchase', 'PRE', {}, {'raw':1}, kind='PURCHASE', cost='1', resources={'purchase':{'0':1}}, bound=1))
    d['scenarios'] = [nominal(d)]
    add(d, 1, 2, 'explicit synthetic day0 supply0 forces stock from-1; Hraw=1 item-day')
    d = simple('pipeline_cost'); d['W'] = 1; d['states'][0].update(initial=0, terminal=True, holding_cost='1')
    d['activities'].insert(0, activity('purchase', 'PRE', {}, {'raw':1}, lead=1, kind='PURCHASE', cost='1', bound=1))
    d['activities'][0]['pipeline_cost'] = '2'
    add(d, 1, 3, 'one pipeline batch-day charged2; no simultaneous node stock during transit')
    d = simple('zero_budget'); d['budget'] = 0; d['states'][0].update(initial=0, terminal=True)
    d['activities'].insert(0, activity('purchase', 'PRE', {}, {'raw':1}, kind='PURCHASE', cost='1', bound=1))
    add(d, 0, 0, 'positive acquisition cost and zero budget => no protective stock')
    # Three-family star: only the selected family's final complement is available.
    d = base('T1_star', [state('C', terminal=True)] + [state(s, terminal=True) for s in ('A','B','D')]
             + [state('car'+s) for s in ('A','B','D')], [], [], budget=5,
             resources=[resource('pre',0,1,2,2), resource('source',0,1,6,6,'S')])
    d['activities'] = [activity('purchase','PRE',{}, {'C':1},kind='PURCHASE',cost='1',resources={'source':{'0':1}},bound=6)]
    for s, h in zip(('A','B','D'), (0,1,2)):
        d['resources'] += [resource('conv'+s,0,1,h,0),resource('finish'+s,0,1,2,0)]
        d['orders'].append(order(s,'car'+s,2))
        d['activities'] += [activity('pre'+s,'PRE',{'C':1},{s:1},cost='1',resources={'pre':{'0':1}},bound=2),
                            activity('post'+s,'POST',{'C':1},{s:1},resources={'conv'+s:{'0':1}},bound=2),
                            activity('final'+s,'POST',{s:1},{'car'+s:1},kind='ASSEMBLY',order=s,resources={'finish'+s:{'0':1}},bound=2)]
    for selected in ('A','B','D'):
        omega = nominal(d,'only_'+selected)
        for s in ('A','B','D'):
            if s != selected:
                omega['capacity']['finish'+s]['1'] = 0
        d['scenarios'].append(omega)
    add(d,1,3,'v2 requires aA>=2,aB>=1 hence K>=3>2; v1 feasible with aA=1,x=1',
        optimal_policies=[[1,0,0,1]], policy_coordinates=['A','B','D','C'])
    d = base('T2_integer_triangle', [state(s,initial=1) for s in ('m1','m2','m3')]
             + [state('car'+s) for s in ('A','B','C')], [], [])
    for s, inputs in [('A',{'m1':1,'m3':1}),('B',{'m1':1,'m2':1}),('C',{'m2':1,'m3':1})]:
        d['orders'].append(order(s,'car'+s))
        d['activities'].append(activity('final'+s,'POST',inputs,{'car'+s:1},kind='ASSEMBLY',order=s,bound=1))
    d['scenarios']=[nominal(d)]
    add(d,1,reason='sum three component rows gives 2 sum(y)<=3; integer sum(y)<=1',
        optimal_order_allocations=[[1,0,0],[0,1,0],[0,0,1]], LP_fractional_witness='(1/2,1/2,1/2), service3/2; classical CG sum<=1')
    for a,b,name in ((0,2,'T3_flip_left'),(2,0,'T3_flip_right'),(0,0,'T3_shared_mask'),(0,2,'T3_third_cap')):
        d=t1(name,2,2,1,2,3,1,1,1,6)
        next(r for r in d['resources'] if r['id']=='convA')['post']['1']=1
        for omega in d['scenarios']:
            omega['capacity']['finishA']['1']=2;omega['capacity']['finishB']['1']=2
            omega['capacity']['convA']['1']=1;omega['capacity']['convB']['1']=1
        d['scenarios'][0]['capacity']['convA']['1']=0
        d['scenarios'][1]['capacity']['convB']['1']=0
        d['fixed_terminal']={s['id']:0 for s in d['states']};d['fixed_terminal'].update(A=a,B=b,C=1)
        if name=='T3_third_cap':
            d['resources'].append(resource('third',0,1,2,0))
            for act in d['activities']:
                if act['kind']=='ASSEMBLY':act['resources']['third']={'0':1}
            for omega in d['scenarios']:omega['capacity']['third']={'1':2}
        qs=[a+b+min(1,1,2-b),a+b+min(1,1,2-a)]
        if name=='T3_third_cap':qs=[min(q,2) for q in qs]
        add(d,min(qs),a+b+1,'T3 independent two remaining-conversion formula, fixed cohort policy',
            scenario_Q=qs,optimal_policies=[[a,b,1]],policy_coordinates=['A','B','C'])
    # B0-shaped complete 10/6/4 kit with arrival lead20, processing1, transport1.
    for W, form in ((20,'Cell'),(21,'T1'),(22,'OEM')):
        ids=['c1','c2','c3','T','O','car'];ss=[state(s,node='PROD' if s.startswith('c') and s!='car' else 'T1' if s=='T' else 'OEM',
             material='Pack' if s in ('T','O') else s,terminal=s in ('c1','c2','c3','T','O'),locked=s in ('c1','c2','c3')) for s in ids]
        aa=[activity('buykit','PRE',{},dict(zip(('c1','c2','c3'),(10,6,4))),lead=20,kind='PURCHASE',cost='1',bound=1),
            activity('pack','PRE',dict(zip(('c1','c2','c3'),(10,6,4))),{'T':1},lead=1,cost='1',bound=1),
            activity('ship','PRE',{'T':1},{'O':1},lead=1,kind='TRANSPORT',cost='1',bound=1),
            activity('postpack','POST',dict(zip(('c1','c2','c3'),(10,6,4))),{'T':1},lead=1,bound=1),
            activity('postship','POST',{'T':1},{'O':1},lead=1,kind='TRANSPORT',bound=1),
            activity('final','POST',{'O':1},{'car':1},kind='ASSEMBLY',order='o',bound=1)]
        d=base('B0_map_'+form,ss,aa,[order('o','car',due=3)],W=W,H=3,budget=3)
        d['scenarios']=[nominal(d)]
        # Each form is a constrained experiment, not a claim that the free model prefers it.
        for s in ss:s['terminal']=s['id'] in {'Cell':{'c1','c2','c3'},'T1':{'T'},'OEM':{'O'}}[form]
        add(d,1,{'Cell':1,'T1':2,'OEM':3}[form],'10/6/4 acquisition shared batch; nominal cumulative lock; RSP-C normal battery credits0',
            B0_equivalence='CONDITIONAL_START_ENDPOINT_AND_RESOURCE_KERNEL_MATCH_REQUIRED')
    for location in ('T1','OEM'):
        d=base('L3_'+location,[state('T',node='T1',material='Pack',terminal=location=='T1'),state('O',node='OEM',material='Pack',terminal=location=='OEM'),state('car',node='OEM')],
            [activity('prepare','PRE',{}, {'T':1},kind='PURCHASE',cost='1',bound=1),
             activity('pretransport','PRE',{'T':1},{'O':1},lead=1,kind='TRANSPORT',cost='1',bound=1),
             activity('transport','POST',{'T':1},{'O':1},lead=1,kind='TRANSPORT',resources={'transport':{'0':1}},bound=1),
             activity('final','POST',{'O':1},{'car':1},kind='ASSEMBLY',order='o',bound=1)],
            [order('o','car',due=2)],W=1,H=2,resources=[resource('transport',1,2,1,0,'D')])
        d['scenarios']=[nominal(d,'L3')]
        d['scenarios'][0]['capacity']['transport']={'1':0,'2':0}
        add(d, int(location=='OEM'),2*int(location=='OEM'), 'synthetic qualified Pack purchase at T1; OEM stock requires one-day pretransport; post departure capacity0')
    for case in cases:
        d=case['instance']
        d['zero_event_order']={phase:zero_order(d['activities'],phase) for phase in ('PRE','POST')}
    return cases


def reference_witness(case):
    """Explicit hand schedules; all other starts and deliveries are zero."""
    d=case['instance'];name=d['id'];flows={}; deliveries={}
    def q(a,t,value=1,phase='POST',w='NR'):
        if value:flows[phase,w if phase=='POST' else '',a,t]=value
    def y(o,t,value=1,w='NR'):
        if value:deliveries[w,o,t]=value
    if not case['expected']['feasible']:
        return flows,deliveries
    if name.startswith('T1_') and name!='T1_star':
        a,b,x=case['expected']['optimal_policies'][0]
        q('purchase',0,a+b+x,'PRE');q('preA',0,a,'PRE');q('preB',0,b,'PRE')
        q('finalA',1,a,w='R1');y('a',1,a,w='R1')
        h=next(r for r in d['resources'] if r['id']=='convB')['post']['1']
        db=next(o for o in d['orders'] if o['id']=='b')['demand']
        converted=min(x,h,db-b)
        q('postB',1,converted,w='R2');q('finalB',1,b+converted,w='R2');y('b',1,b+converted,w='R2')
    elif name=='T1_star':
        q('purchase',0,2,'PRE');q('preA',0,1,'PRE')
        for s in ('A','B','D'):
            w='only_'+s
            if s!='A':q('post'+s,1,1,w=w)
            q('final'+s,1,1,w=w);y(s,1,1,w=w)
    elif name.startswith('T3_'):
        p=d['fixed_terminal'];a,b,x=p['A'],p['B'],p['C']
        q('purchase',0,a+b+x,'PRE');q('preA',0,a,'PRE');q('preB',0,b,'PRE')
        for i,w in enumerate(('R1','R2')):
            qa=0 if i==0 else min(x,1,2-a);qb=min(x,1,2-b) if i==0 else 0
            q('postA',1,qa,w=w);q('postB',1,qb,w=w)
            ya,yb=a+qa,b+qb
            if name=='T3_third_cap':ya=min(ya,2);yb=min(yb,2-ya)
            q('finalA',1,ya,w=w);q('finalB',1,yb,w=w);y('a',1,ya,w=w);y('b',1,yb,w=w)
    elif name.startswith('B0_map_'):
        form=name[7:];start={'Cell':-20,'T1':-21,'OEM':-22}[form]
        q('buykit',start,1,'PRE')
        if form in ('T1','OEM'):q('pack',-1 if form=='T1' else -2,1,'PRE')
        if form=='OEM':q('ship',-1,1,'PRE')
        if form=='Cell':q('postpack',1);q('postship',2);final=3
        elif form=='T1':q('postship',1);final=2
        else:final=1
        q('final',final);y('o',final)
    elif name=='T2_integer_triangle':q('finalA',1);y('A',1)
    elif name.startswith('L3_'):
        if name=='L3_OEM':q('prepare',-1,1,'PRE');q('pretransport',-1,1,'PRE');q('final',1,w='L3');y('o',1,w='L3')
    elif name=='multi_input_output':q('coprocess',1);q('assemble',1);q('assemble2',1);y('o',1);y('o2',1)
    elif name=='multilevel':q('convert',1);q('assemble',1);y('o',1)
    elif name=='BTO_release':q('assemble',2);y('o',2)
    elif name=='locked_release':q('purchase',0,1,'PRE');q('assemble',2);y('o',2)
    elif name in ('legal_JIT','nonzero_exposure','pipeline_cost') or name.startswith('window_'):
        if case['expected']['service']:
            day=-1 if name in ('nonzero_exposure','pipeline_cost') or name.startswith('window_') else 0
            q('purchase',day,1,'PRE');q('assemble',1);y('o',1)
    elif case['expected']['service']:
        q('assemble',1);y('o',1)
    return flows,deliveries


def build_case(case):
    from .direct import build_direct
    from .execution import fix_terminal_policy
    model=build_direct(case['instance'])
    if 'fixed_terminal' in case['instance']:
        fix_terminal_policy(model,case['instance']['fixed_terminal'])
    return model
