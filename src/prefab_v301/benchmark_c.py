"""Synthetic Dataset C. Compile frozen draws into the existing BTO Direct input."""
import csv
import json
from collections import Counter
from dataclasses import replace
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from random import Random

from prefab_v301.adapter import (Activity, FinishedState, Instance, OBJECTIVES,
                                 Order, Scenario, TerminalPolicy, fingerprint, require)
from prefab_v301.direct_input import Input, START
from prefab_v301.verification import replay

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT/'experiments/configs/v301_phase7b2'
OUT = ROOT/'docs/v301_phase7b2'
SPEC = json.loads((DATA/'design.json').read_text())


def draw(size, rep):
    spec = SPEC['classes'][size]
    require(1 <= rep <= SPEC['replicates'], 'replicate')
    seed = spec['seed_base']+rep
    rng = Random(seed)
    branches = []
    for _ in range(rng.randint(*spec['branches'])):
        branches.append(dict(stages=rng.randint(*spec['stages']), upstream=rng.randint(1, 3),
                             downstream=rng.randint(1, 2), common=rng.randint(1, 3)))
    # Complement pairs ensure both module variants are used in every branch.
    half = rng.sample(range(2**(len(branches)-1)), spec['products']//2)
    codes = [format(v, f'0{len(branches)}b') for i in half
             for v in (i, 2**len(branches)-1-i)]
    rng.shuffle(codes)
    demand = [[rng.randint(1, 5) for _ in SPEC['waves']] for _ in codes]
    return dict(dataset=SPEC['dataset'], id=f'C-{size}-{rep:02}', seed=seed,
                branches=branches, codes=codes, demand=demand)


def network(row):
    branches = row['branches']
    depth = max(b['upstream']+b['stages']+b['downstream'] for b in branches)
    horizon = depth+max(SPEC['waves'])+1+SPEC['tail']
    acts, orders, finished, producer = {}, {}, {}, {}
    raw = set()
    prices = SPEC['price_ticks']

    def add(key, kind, lead, inputs, target, resource, owner=None):
        require(target not in producer and key not in acts, 'duplicate source')
        fee = None if owner else F(prices[kind],100)
        a = Activity(key,kind,lead,tuple(inputs),((target,1),),((resource,1),),fee,owner)
        acts[key] = producer[target] = a

    for j,b in enumerate(branches):
        u,t = f'U{j}',f'T{j}'
        for tag in 'GAB':
            sku = f'{tag}{j}'
            add('buy'+sku,'purchase',0,[],(u,sku),'S'+str(j))
            add('in'+sku,'transport',b['upstream'],[((u,sku),1)],(t,sku),'I'+str(j))
            raw.update([(u,sku),(t,sku)])
        for tag in 'AB':
            specific = (t,f'{tag}{j}')
            terms = [((t,f'G{j}'),b['common']),(specific,1)]
            for h in range(b['stages']):
                sku = f'M{j}-{tag}-{h}'
                add('make'+sku,'processing',1,terms,(t,sku),f'P{j}.{h}')
                terms = [((t,sku),1),(specific,1)]
            add('out'+sku,'transport',b['downstream'],[((t,sku),1)],('OEM',sku),f'T{j}')

    starts, sends, ref, load = Counter(), {}, Counter(), Counter()
    def emit(s, day, n, schedule):
        a = producer[s]
        day -= a.lead
        schedule[day,a.id] += n
        for part,q in a.inputs:
            emit(part,day,q*n,schedule)

    for p,code in enumerate(row['codes']):
        bom = tuple((('OEM',f"M{j}-{'AB'[int(bit)]}-{branches[j]['stages']-1}"),1)
                    for j,bit in enumerate(code))
        if p==0:
            for s,q in bom:
                emit(s,0,q,ref)
        for wave,n in zip(SPEC['waves'],row['demand'][p],strict=True):
            oid = f'P{p}-W{wave}'
            day = depth+wave
            ship = ('FG',oid)
            aid = 'finish'+oid
            add(aid,'assembly',0,bom,ship,'FINAL',oid)
            finished[ship] = FinishedState(code,oid)
            orders[oid] = Order(oid,n,wave,day,ship,aid,tuple(f'{oid}.{i}' for i in range(n)),
                                'OEM','NONE',code,bom)
            emit(ship,day,n,starts)
            sends[day,oid] = n

    for (t,k),q in starts.items():
        load[t,acts[k].uses[0][0]] += q
    resources = sorted({r for t,r in load})
    peak = {r:max(load[t,r] for t in range(horizon)) for r in resources}
    nominal = {r:(v,)*horizon for r,v in peak.items()}
    ref_load = Counter()
    for (t,k),n in ref.items():
        ref_load[t,acts[k].uses[0][0]] += n
    pre = {r:(max((v+SPEC['quota_divisor']-1)//SPEC['quota_divisor'],
                   max(ref_load[t,r] for t in range(-depth,0))),)*depth
           for r,v in peak.items() if r!='FINAL'}
    # All reference outputs immediately feed the next start or arrive at 0-minus.
    budget = sum(acts[k].pre_cost*n for (t,k),n in ref.items())
    allowed = frozenset(producer)-finished.keys()
    nodes = frozenset(n for n,_ in producer)
    # Sufficient finite slots for the whole normal witness and one PRE budget.
    slots = sum(starts.values())+int(budget/min(a.pre_cost for a in acts.values() if a.pre_cost))
    policy = TerminalPolicy('Unrestricted',allowed,frozenset(raw),allowed-raw,0,0,None,None)
    sha = fingerprint([SPEC,row])
    b = Instance('B',row['id'],sha,sha,SPEC['evidence'],{'design':fingerprint(SPEC)},
                 {'dataset':SPEC['dataset'],'seed':row['seed']},nodes,frozenset(producer),
                 acts,orders,finished,(),(),tuple(range(-depth,0)),tuple(range(horizon)),
                 {r:'starts/day' for r in resources},pre,nominal,{}, {},{},'NONE',(),
                 {s:slots for s in producer},{n:slots for n in nodes},policy,
                 {s:F(prices['holding'],100) for s in allowed},budget,OBJECTIVES)
    return b,starts,sends,ref,load


def shocks(row, b, load):
    # One upstream, processing or logistics resource per shock. No final-line shock.
    candidates = list(product(sorted(b.pre_caps), SPEC['waves'], sorted(SPEC['profiles'])))
    Random(row['seed']+10000).shuffle(candidates)
    caps = b.post_nominal_caps
    scenes = {'NR':Scenario('NR',fingerprint(caps),(),caps)}
    events = []
    for j,(r,wave,p) in enumerate(candidates[:max(SPEC['panels'])-1],1):
        onset = min(t for t,a in load if a==r and load[t,a]>0)+wave
        require(load[onset,r]>0,'shock outside active wave')
        loss,d,h = SPEC['profiles'][p]
        v = list(caps[r])
        for age in range(d+h):
            t = onset+age
            u = F(max(0,age-d+1),h+1)
            v[t] = int(v[t]*(1-F(loss,4)*(1-u)))
        changed = {**caps, r:tuple(v)}
        key = f'W{j:03}'
        scenes[key] = Scenario(key,fingerprint(changed),(key,),changed)
        events.append([key,r,onset,p])
    require(len({s.rhs_sha256 for s in scenes.values()})==len(scenes)==128,'duplicate or short panel')
    return scenes,events


def compile_panel(b,scenes,n):
    require(n in SPEC['panels'],'panel')
    chosen = dict(list(scenes.items())[:n])
    require(len(chosen)==n and 'NR' in chosen,'missing scenarios')
    digest = fingerprint([b.input_sha256,[(w,s.rhs_sha256) for w,s in chosen.items()]])
    i = replace(b,experiment_id=b.experiment_id+f'-R{n}',experiment_sha256=digest,scenarios=chosen)
    return Input(i,START,frozenset(r for r in b.pre_caps if r.startswith('S')),{},{})


def load(name,n):
    saved = json.loads((DATA/(name+'.json')).read_text())
    row = saved['draw']
    require(row['id']==name and row==draw(name.split('-')[1],int(name[-2:])),'draw drift')
    b,x,_,ref,loads = network(row)
    for key,plan in [('normal',x),('prep',ref)]:
        require(saved[key]==[[t,k,q] for (t,k),q in sorted(plan.items())],'witness drift')
    scenes,events = shocks(row,b,loads)
    require(events==saved['events'],'risk drift')
    data = compile_panel(b,scenes,n)
    require(data.identity()==saved['identities'][str(n)],'identity drift')
    return data


def sizes(i):
    """Direct L1 pre-presolve dimensions for this single-output family."""
    def block(pre):
        days = len(i.pre_days)+1 if pre else len(i.post_days)
        slots, arrivals, nodes = set(), set(), set()
        x = zero_rows = 0
        for a in i.activities.values():
            for t in i.start_days(a.id,'PRE' if pre else 'POST'):
                x += 1
                slots.update((t,r) for r,q in a.uses)
                if a.lead:
                    for s,q in a.outputs:
                        arrivals.add((t+a.lead,s))
                        nodes.add((t+a.lead,s[0]))
                else:
                    zero_rows += len(a.inputs)+2
        orders = 0 if pre else sum(days-o.release for o in i.orders.values())
        flow = days*len(i.states)
        receipt = len(arrivals)+len(nodes)+(0 if pre else len(i.states)+len(i.nodes))
        return x+2*orders+flow, len(slots)+receipt+zero_rows+orders+flow+(1 if pre else 2)
    v,m = block(True)
    w,k = block(False)
    return v+2+w*len(i.scenarios), m+k*len(i.scenarios)


def build():
    table, risks = [], []
    for size in SPEC['classes']:
        for rep in range(1,SPEC['replicates']+1):
            row = draw(size,rep)
            b,x,y,ref,loads = network(row)
            scenes,events = shocks(row,b,loads)
            identity = {}
            template = compile_panel(b,scenes,128).inst
            base = replay(template,'POST',x,y,scenario='NR',protection={})
            prep = replay(template,'PRE',ref,{})
            require(base.on_time==sum(y.values()) and not base.terminal and
                    not base.backlog_vehicle_days and not base.terminal_unfilled,'normal witness')
            require(prep.prep_cost==b.budget and prep.terminal==dict(next(iter(b.orders.values())).required_inputs),
                    'PRE reference')
            # Changing capacities only: exact replay test for the same complete NR vector.
            loss = {}
            for w,r,t,p in events:
                v = scenes[w].post_caps[r]
                loss[w] = {d:q-v[d] for d,q in enumerate(b.post_nominal_caps[r]) if q>v[d]}
                violations = sum(loads[d,r]>v[d] for d in loss[w])
                risks.append((row['id'],w,r,t,p,violations,scenes[w].rhs_sha256))
            by_resource = dict((w,r) for w,r,t,p in events)
            materials = {s for _,s in b.terminal.allowed}
            for n in SPEC['panels']:
                data = compile_panel(b,scenes,n)
                identity[n] = data.identity()
                ids = list(data.inst.scenarios)[1:]
                frontier = sum(not any(w!=j and by_resource[j]==by_resource[w] and
                                    all(loss[j].get(d,0)>=q for d,q in loss[w].items())
                                    for j in ids) for w in ids)
                table.append((data.inst.experiment_id,row['seed'],len(b.nodes),len(materials),
                              len(row['codes']),len(b.orders),sum(y.values()),len(b.pre_days),
                              len(b.post_days),max(z['stages'] for z in row['branches'])+2,
                              len(row['branches']),len(b.pre_caps),str(b.budget),n,frontier,
                              *sizes(data.inst),identity[n]))
            record = dict(draw=row,events=events,identities=identity,
                          normal=[[t,k,q] for (t,k),q in sorted(x.items())],
                          prep=[[t,k,q] for (t,k),q in sorted(ref.items())])
            (DATA/(row['id']+'.json')).write_text(json.dumps(record,separators=(',',':'))+'\n',
                                                   encoding='utf8',newline='\n')
    for name,cols,rows in [
        ('instances','id seed nodes nonfinal_materials products orders vehicles W H depth dual_use_raw exposed_resources budget_exact scenarios frontier integer_L1 rows_L1 input_sha256',table),
        ('risks','network scenario resource onset profile normal_violations rhs_sha256',risks)]:
        with (OUT/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
            out = csv.writer(f,lineterminator='\n')
            out.writerow(cols.split())
            out.writerows(rows)


if __name__=='__main__':
    build()
