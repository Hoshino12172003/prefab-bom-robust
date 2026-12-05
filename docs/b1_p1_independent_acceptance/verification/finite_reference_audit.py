"""One-off bounded exhaustive audit of the 35 frozen micro instances.

This independently simulates physical events; it imports no prototype builder,
replay, reference generator or optimization SDK. Not a production solver.
Expected answers are read only AFTER exhaustive evaluation has finished.
"""
from fractions import Fraction as F
from pathlib import Path
from itertools import product
from collections import Counter
import json
import sys
import time

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
P1=ROOT/'docs/b1_p1_prototype'
LIMIT=2000000


def evaluate(data):
    ss={s['id']:s for s in data['states']};aa={a['id']:a for a in data['activities']}
    rr={r['id']:r for r in data['resources']};oo={o['id']:o for o in data['orders']}
    groups={}
    for s,item in ss.items():groups.setdefault((item['node'],item['material']),[]).append(s)
    counts=Counter();post_cache={};pre_plans=0;robust_candidates=[]

    def stock_ok(inv,phase,locked=None):
        locked=locked or {}
        if any(v<0 for v in inv.values()):return False
        for ids in groups.values():
            if sum(inv[s]+locked.get(s,0) for s in ids)>ss[ids[0]]['pre_capacity' if phase=='PRE' else 'capacity']:return False
        for n in data['nodes']:
            load=sum(F(s['volume'])*(inv[sid]+locked.get(sid,0)) for sid,s in ss.items() if s['node']==n['id'])
            if load>F(n['pre_capacity' if phase=='PRE' else 'capacity']):return False
        return True

    def events(phase):
        result=[]
        for day in range(-data['W'],1) if phase=='PRE' else range(1,data['H']+1):
            result.append((day,'arrival',None))
            for aid in data['zero_event_order'][phase]:result.extend(((day,'start',aid),(day,'finish',aid)))
            result.extend((day,'start',aid) for aid,a in sorted(aa.items()) if a['phase']==phase and a['lead']>0)
            if phase=='POST':result.extend((day,'delivery',o['id']) for o in data['orders'])
            result.append((day,'close',None))
        return result

    def simulate(phase,policy=None,omega=None):
        ev=events(phase);initial=dict.fromkeys(ss,0);base_load={};release={};initial_locked={}
        if phase=='POST':
            for s,item in ss.items():
                release[s]=[int(F(omega['release'][s][str(t)])*policy[s]) for t in range(data['H']+1)] if item['locked'] else [0]*(data['H']+1)
                initial[s]=item['initial']+(release[s][0] if item['locked'] else policy[s])
                initial_locked[s]=policy[s]-release[s][0] if item['locked'] else 0
            for h,r in rr.items():
                for key in r['post']:
                    t=int(key);used=F(r['past_occupation'][key])
                    used+=sum(F(l['occupation'].get(h,0))*l['quantity'] for l in data['history']
                              if l['dispatch']<=t<l['arrival']+omega['history_delay'][l['id']])
                    if used>F(omega['capacity'][h][key]):return []
                    base_load[h,t]=used
        if not stock_ok(initial,phase,initial_locked):return []
        answers=[]

        def visit(index,inv,pending,starts,load,total,delivered,assemblies,cost,service):
            counts[phase]+=1
            if counts[phase]>LIMIT:raise RuntimeError('finite audit branch cap reached; do not claim complete')
            if index==len(ev):
                if phase=='PRE':
                    if pending or any(inv[s] for s,item in ss.items() if not item['terminal']):return
                    if 'fixed_terminal' in data and inv!=data['fixed_terminal']:return
                    answers.append((inv.copy(),cost))
                else:answers.append(service)
                return
            day,kind,aid=ev[index]
            locked={s:(policy[s]-release[s][day] if ss[s]['locked'] else 0) for s in ss} if phase=='POST' else {}
            if kind=='arrival':
                new=inv.copy();waiting=[]
                for arrival,outputs,quantity in pending:
                    if arrival==day:
                        for s,coef in outputs.items():new[s]+=coef*quantity
                    else:waiting.append((arrival,outputs,quantity))
                if phase=='POST':
                    for s,item in ss.items():
                        if item['locked']:new[s]+=release[s][day]-release[s][day-1]
                    for lot in data['history']:
                        if lot['arrival']+omega['history_delay'][lot['id']]==day:new[lot['state']]+=lot['quantity']
                if stock_ok(new,phase,locked):visit(index+1,new,waiting,starts,load,total,delivered,assemblies,cost,service)
            elif kind=='finish':
                new=inv.copy();quantity=starts.get((aid,day),0)
                for s,coef in aa[aid]['outputs'].items():new[s]+=coef*quantity
                if stock_ok(new,phase,locked):visit(index+1,new,pending,starts,load,total,delivered,assemblies,cost,service)
            elif kind=='start':
                a=aa[aid];upper=a['max_batch']
                if phase=='PRE':
                    last=max([a['lead'],*(int(offset) for kernel in a['resources'].values() for offset in kernel)])
                    if day+last>0:upper=0
                elif a['order'] is not None:
                    o=oo[a['order']]
                    if day<o['release']:upper=0
                    upper=min(upper,o['demand']-assemblies.get(o['id'],0))
                for s,coef in a['inputs'].items():upper=min(upper,inv[s]//coef)
                for quantity in range(upper+1):
                    newcost=cost+(F(a['cost'])+F(a['pipeline_cost'])*a['lead'])*quantity if phase=='PRE' else cost
                    if phase=='PRE' and newcost>F(data['budget']):continue
                    nextload=load.copy();nexttotal=total.copy();ok=True
                    for h,kernel in a['resources'].items():
                        for offset,coef in kernel.items():
                            usage=F(coef)*quantity;t=day+int(offset)
                            nextload[h,t]=nextload.get((h,t),F(0))+usage
                            capacity=F(rr[h]['pre'][str(t)]) if phase=='PRE' and -data['W']<=t<=0 else F(0) if phase=='PRE' else F(omega['capacity'][h][str(t)])
                            if nextload[h,t]>capacity:ok=False
                        if phase=='PRE':
                            nexttotal[h]=nexttotal.get(h,F(0))+quantity*sum(F(v) for v in kernel.values())
                            if nexttotal[h]>F(rr[h]['total_pre']):ok=False
                    if not ok:continue
                    new=inv.copy()
                    for s,coef in a['inputs'].items():new[s]-=coef*quantity
                    if not stock_ok(new,phase,locked):continue
                    nextstarts=starts.copy();nextstarts[aid,day]=quantity
                    nextassemblies=assemblies.copy()
                    if a['order'] is not None:nextassemblies[a['order']]=nextassemblies.get(a['order'],0)+quantity
                    jobs=pending+([(day+a['lead'],a['outputs'],quantity)] if a['lead'] and quantity else [])
                    visit(index+1,new,jobs,nextstarts,nextload,nexttotal,delivered,nextassemblies,newcost,service)
            elif kind=='delivery':
                o=oo[aid];upper=min(inv[o['state']],o['demand']-delivered.get(aid,0)) if day>=o['release'] else 0
                for quantity in range(upper+1):
                    new=inv.copy();new[o['state']]-=quantity
                    nextdel=delivered.copy();nextdel[aid]=nextdel.get(aid,0)+quantity
                    added=o['weight']*quantity if day<=o['due'] else 0
                    if stock_ok(new,phase,locked):visit(index+1,new,pending,starts,load,total,nextdel,assemblies,cost,service+added)
            else:
                if phase=='POST':
                    for plan in data['plans']:
                        if plan['day']!=day:continue
                        used=sum(coef*starts.get((a,day),0) for a,coef in plan['activities'].items())
                        if used>plan['amount'] or data['plan_mode']=='FIXED' and used!=plan['amount']:return
                nextcost=cost
                if phase=='PRE' and day<0:nextcost+=sum(F(s['holding_cost'])*inv[sid] for sid,s in ss.items())
                if phase=='PRE' and nextcost>F(data['budget']):return
                visit(index+1,inv,pending,starts,load,total,delivered,assemblies,nextcost,service)
        visit(0,initial,[],{},base_load,{}, {},{},F(0),0)
        return answers

    plans=simulate('PRE');pre_plans=len(plans)
    for policy,cost in plans:
        key=tuple(policy[s] for s in ss)
        if key not in post_cache:
            values=[]
            for omega in data['scenarios']:
                services=simulate('POST',policy,omega);values.append(max(services) if services else None)
            post_cache[key]=values
        values=post_cache[key]
        if all(q is not None for q in values):robust_candidates.append((min(values),cost,policy,values))
    if not robust_candidates:
        return dict(feasible=False,service=None,cost=None,terminal_policies=None,terminal_ranges=None,
                    pre_traces=pre_plans,terminal_states=len(post_cache),branches=dict(counts),scenario_Q=None)
    value=max(v for v,c,p,q in robust_candidates);cost=min(c for v,c,p,q in robust_candidates if v==value)
    optimal=[r for r in robust_candidates if r[0]==value and r[1]==cost]
    terminal=sorted(s for s,item in ss.items() if item['terminal'])
    policies=sorted({tuple(p[s] for s in terminal) for v,c,p,q in optimal})
    return dict(feasible=True,service=value,cost=str(cost),terminal_policies=[dict(zip(terminal,p)) for p in policies],
                terminal_ranges={s:[min(p[i] for p in policies),max(p[i] for p in policies)] for i,s in enumerate(terminal)},
                pre_traces=pre_plans,terminal_states=len(post_cache),branches=dict(counts),
                scenario_Q=optimal[0][3] if 'fixed_terminal' in data else None)


if __name__=='__main__':
    manifest=json.loads((P1/'validation_task_manifest.json').read_text(encoding='utf-8'));rows=[]
    for task in manifest['tasks']:
        case=json.loads((P1/task['case_file']).read_text(encoding='utf-8'))
        start=time.perf_counter();actual=evaluate(case['instance']);e=case['expected']
        comparisons=dict(feasibility=actual['feasible']==e['feasible'],service=actual['service']==e['service'],
                         cost=(actual['cost'] is None and e['cost'] is None) or actual['cost'] is not None and F(actual['cost'])==F(e['cost']),
                         terminal_ranges=actual['terminal_ranges']==e['terminal_ranges'],
                         terminal_policies=actual['terminal_policies'] is None and e['terminal_policies'] is None or
                             actual['terminal_policies'] is not None and {json.dumps(p,sort_keys=True) for p in actual['terminal_policies']}=={json.dumps(p,sort_keys=True) for p in e['terminal_policies']})
        if 'scenario_Q' in e:comparisons['scenario_Q']=actual['scenario_Q']==e['scenario_Q']
        row=dict(instance_id=task['id'],computed=actual,comparison=comparisons,passed=all(comparisons.values()),seconds=round(time.perf_counter()-start,4))
        rows.append(row);print(task['id'],row['passed'],actual['branches'],flush=True)
    report=dict(scope='INDEPENDENT_FINITE_MICRO_AUDIT_NOT_FORMAL_EXPERIMENT',instances=rows,
                all_passed=all(r['passed'] for r in rows),uses_prototype_builder=False,uses_prototype_replay=False,
                uses_prototype_reference_generator=False,GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0)
    (OUT/'finite_reference_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    raise SystemExit(not report['all_passed'])
