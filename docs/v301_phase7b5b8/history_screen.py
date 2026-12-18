"""History-aware screen for the pinned U14 panels. No solver entry point."""
import csv
from dataclasses import replace
import json
from collections import Counter
from pathlib import Path

from audit import PACK, T1, SIZES, panel, replay, require, representatives
from small import small_trace

HERE = Path(__file__).resolve().parent
FROZEN = json.loads((HERE.parent/'v301_phase7b5b7/subsets.json').read_text())['BASE']
P = 'P_HIGH'


def inputs(size):
    data = panel(size)
    require(data.identity() == FROZEN[size]['identity'], 'unexpected U14 input')
    i = data.inst
    require(i.plan_mode == 'UPPER' and not i.post_totals and max(i.post_days) == 36, 'domain')
    require(all(not any('battery' in k for k in r.activities) for r in i.plan), 'battery plan')
    require(all(i.activities[o.assembly].lead == 0 and o.release == 0 for o in i.orders.values()), 'BTO')
    require(int(i.budget*20)==29 and min(i.holding.values())>=0, 'PRE credit')
    require(all(a.pre_cost is None or a.pre_cost >= 0 for a in i.activities.values()), 'fees')
    require(all(a.pre_cost*20 >= 1 for a in i.activities.values() if a.kind=='purchase'), 'buy')
    # Gross supply before any consumption bounds every within-day peak.
    gross = Counter()
    for lot in i.opening_lots + i.history:
        gross[lot.state] += lot.quantity
    for s in i.terminal.allowed:
        gross[s] += 29
    arcs = set()
    for a in i.activities.values():
        if a.kind == 'assembly':
            continue
        require(len(a.uses) == 1 and a.uses[0][1] == 1 and a.outputs[0][1] == 1, 'unit flow')
        s = a.outputs[0][0]
        r = a.uses[0][0]
        gross[s] += sum(i.post_nominal_caps[r])
        arcs.add((s[0],r))
    for s,q in gross.items():
        require(q <= i.state_caps[s], 'state storage')
    for n in i.nodes - {'zp8'}:
        base = sum(l.quantity for l in i.opening_lots+i.history if l.state[0] == n)
        require(base+29+sum(sum(i.post_nominal_caps[r]) for m,r in arcs if n == m)
                <= i.node_caps[n], 'node storage')
    for w,sc in i.scenarios.items():
        for r,c in sc.post_caps.items():
            require(all(x<=y for x,y in zip(c,i.post_nominal_caps[r],strict=True)), 'capacity')
            require('battery' in r or c == i.post_nominal_caps[r], 'foreign risk')
    return i


def producer(i,state):
    a, = [a for a in i.activities.values() if a.outputs == ((state,1),)]
    return a


def pack_path(i,w,pre):
    """Exact cumulative Pack ceiling up to day 19. Constructive only thereafter."""
    make, ship = producer(i,T1), producer(i,PACK)
    require(make.lead == ship.lead == 1 and ship.inputs == ((T1,1),), 'lags')
    links = []
    for s,u in make.inputs:
        line = producer(i,s)
        buy = producer(i,line.inputs[0][0])
        require(line.lead == 20 and buy.lead == 0 and not buy.inputs, 'upstream')
        links.append((line,buy,u))
    caps = i.scenarios[w].post_caps
    stock = Counter(pre)
    starts, totals = {}, []
    for l in i.opening_lots:
        stock[l.state] += l.quantity
    made = sent = 0
    for t in i.post_days:
        for l in i.history:
            if l.day == t:
                stock[l.state] += l.quantity
        stock[T1] += made
        stock[PACK] += sent
        totals.append(stock[PACK])
        if t == i.post_days[-1]:
            break
        if t+22 <= i.post_days[-1]:
            kits = min(caps[a.uses[0][0]][t] for pair in links for a in pair[:2])//20
            if kits:
                for line,buy,u in links:
                    starts[t,buy.id] = starts[t,line.id] = kits*u
        for line,_,u in links:
            stock[line.outputs[0][0]] += starts.get((t-20,line.id),0)
        made = min(caps[make.uses[0][0]][t],*(stock[s]//u for s,u in make.inputs))
        sent = min(caps[ship.uses[0][0]][t],stock[T1])
        for s,u in make.inputs:
            stock[s] -= made*u
        stock[T1] -= sent
        if made:
            starts[t,make.id] = made
        if sent:
            starts[t,ship.id] = sent
    return totals,starts


def classes(i):
    make = producer(i,T1)
    require(sorted(u for _,u in make.inputs)==[4,6,10], 'BOM')
    return {'none':{}, 'kit':dict(make.inputs), 'T1':{T1:1}, 'OEM':{PACK:1}}


def covers(parent,child,last):
    require(0 <= last < 20, 'tail outside exact prefix')
    return all(child[t]>=parent[t] for t in range(last+1))


def transfer(i,w,pre_starts,x,y,*,joint):
    """Replay a P_HIGH solution. Failure is inconclusive, never an infeasibility cut."""
    pre = replay(i,'PRE',pre_starts,{}).terminal
    src = replay(i,'POST',x,y,scenario=P,protection=pre)
    last = max(o.due for o in i.orders.values())
    _,path = pack_path(i,w,pre)
    for (t,k),q in x.items():
        if 'battery' not in k and (joint or t<=last):
            path[t,k] = q
    deliveries = {(t,k):q for (t,k),q in y.items() if joint or t<=last}
    dst = replay(i,'POST',path,deliveries,scenario=w,protection=pre)
    require(src.on_time==dst.on_time and (not joint or src.backlog_vehicle_days==dst.backlog_vehicle_days),
            'service mismatch')
    return path,deliveries,dst


def screened_input(size,level):
    """Separate level-specific inputs. No carryover of solver certificates."""
    require(level in (1,2,3), 'level')
    i = inputs(size)
    keep = set(representatives(i).values())
    if level == 1 or size == 'Small':
        last = max(o.due for o in i.orders.values())
        for pre in classes(i).values():
            ref,_ = pack_path(i,P,pre)
            for w in i.scenarios:
                require(covers(ref,pack_path(i,w,pre)[0],last), 'OTD')
        if size == 'Small':
            x,y = small_trace(i)
            for w in i.scenarios:
                tr = replay(i,'POST',x,y,scenario=w,protection={})
                require((tr.on_time,tr.backlog_vehicle_days)==(2000,0),'full service')
        keep = {P}
    return replace(panel(size),inst=replace(i,scenarios={w:s for w,s in i.scenarios.items() if w in keep}))


def main():
    rows = []
    x,y = small_trace(inputs('Small'))
    for size,last in SIZES.items():
        i = inputs(size)
        for tag,pre in classes(i).items():
            ref,_ = pack_path(i,P,pre)
            for w in i.scenarios:
                curve,z = pack_path(i,w,pre)
                require(covers(ref,curve,last), 'OTD dominance failed')
                require(replay(i,'POST',z,{},scenario=w,protection=pre).terminal[PACK]==curve[-1], 'tail')
                for t,v in enumerate(curve):
                    rows.append([size,tag,w,t,v,ref[t],int(t<=last),int(t<20)])
        for w in i.scenarios:
            _,_,tr = transfer(i,w,{},x,y,joint=True)
            require(tr.on_time==2000,'day zero replay')
        print(size,sorted(set(representatives(i).values())),last,tr.on_time,tr.backlog_vehicle_days)
    with (HERE/'paths.csv').open('w',newline='') as f:
        csv.writer(f).writerows([['panel','class','track','day','packs','P_HIGH','due_window','exact_prefix'],*rows])


if __name__ == '__main__':
    main()
