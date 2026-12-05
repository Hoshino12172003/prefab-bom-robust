"""Complete enumeration of predeclared tiny physical examples, not a B1/M3 solver."""
import csv,json
from itertools import product
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]
def dump(name,data):(OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def table(name,rr):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
def evaluate(cid,raw,meaning):
    c=[max(r['Q'][j] for r in raw) for j in range(2)]
    for r in raw:r.update(V=min(r['Q']),R=max(c[j]-r['Q'][j] for j in range(2)))
    v=max(r['V'] for r in raw);cost=min(r['cost'] for r in raw if r['V']==v)
    face=[r for r in raw if r['V']==v and r['cost']==cost]
    r3=min(r['R'] for r in face);r2=min(r['R'] for r in raw)
    pareto=[r for r in raw if not any(s['V']>=r['V'] and s['cost']<=r['cost'] and s['R']<=r['R'] and (s['V']>r['V'] or s['cost']<r['cost'] or s['R']<r['R']) for s in raw)]
    grid=[]
    # All attainable integer slack breakpoints, not outcome-selected tolerance values.
    for delta in range(v+1):
        for epsilon in range(max(r['cost'] for r in raw)-cost+1):
            eligible=[r for r in raw if r['V']>=v-delta and r['cost']<=cost+epsilon]
            best=min(r['R'] for r in eligible)
            grid.append(dict(delta=delta,epsilon=epsilon,min_regret=best,policies=[r['policy'] for r in eligible if r['R']==best]))
    d=dict(id=cid,scope='SYNTHETIC_VERIFICATION_ONLY',physical_model=meaning,all_feasible_policies=raw,Q_star=c,
           V_star=v,C_star=cost,M0_face=face,exact_M3=[r for r in face if r['R']==r3],
           unconstrained_minimax_regret=[r for r in raw if r['R']==r2],pareto_front=pareto,relaxed_M3_grid=grid,
           hindsight_domain='rechoose PRE under the SAME budget, quota, demand and risk-specific feasible recourse; all examples complete recourse',
           Gurobi_initializations=0,optimize_calls=0)
    dump('verification/'+cid+'.json',d);return d

def coproduction(recipes,shared_h=None):
    # One source kit, no existing assemblies; at most one PRE recipe; no final vehicle before order release.
    raw=[dict(policy='idle',Q=[0,0],cost=0),dict(policy='C-only',Q=[0,0],cost=1)]
    for name,(a,b) in recipes.items():
        # Risk1 disables final B assembly; risk2 total final capacity one; demand A2/B2.
        # Optional shared G->H->vehicle chain caps ALL final output, no direct vehicle substitute.
        q=[min(a,2),min(a+b,1)]
        if shared_h is not None:q=[min(v,shared_h) for v in q]
        raw.append(dict(policy=name,Q=q,cost=1))
    return raw

if __name__=='__main__':
    cases=[]
    raw=[]
    for a,b,x in product(range(3),range(3),range(4)):
        if a+b<=2 and a+b+x<=3:
            raw.append(dict(policy=[a,b,x],cost=a+b+x,Q=[a+b+min(x,1,2-b),a+b+min(x,1,2-a)]))
    n1=evaluate('N1_flip_no_M3_change',raw,'PRE A=a,B=b and flexible C=x; each component converts 1:1 to final order. Demand2 each. PRE conversion quota2, acquisition budget3, unit acquisition cost1. POST risk1 disables A conversion, B capacity1; risk2 disables B conversion, A capacity1. PRE A/B need final zero-lead BTO assembly; all demands released after reveal.');cases.append(n1)
    assert n1['Q_star']==[3,3] and [r['policy'] for r in n1['M0_face']]==[[1,1,1]]
    by={tuple(r['policy']):r for r in n1['all_feasible_policies']}
    assert by[0,2,1]['Q']==[2,3] and by[2,0,1]['Q']==[3,2]
    # Two mutually exclusive equal-cost co-production recipes, demand2 each, risk1 only A/risk2 only B final assembly.
    raw=[dict(policy='idle',cost=0,Q=[0,0]),dict(policy='C-only',cost=1,Q=[0,0]),dict(policy='2A+B',cost=1,Q=[2,1]),dict(policy='A+2B',cost=1,Q=[1,2])]
    n2=evaluate('N2_multiple_same_regret',raw,'One source kit; PRE r1:C->2A+B or r2:C->A+2B, capacity1,budget1, cost1 per kit. POST risk1 only A/risk2 only B complete-order assembly. Demand2 each. No component waste improves service.');cases.append(n2)
    assert len(n2['M0_face'])==2 and {r['R'] for r in n2['M0_face']}=={1}
    raw=[dict(policy=[a,b],cost=a+b,Q=[a,min(b,1)]) for a,b in product(range(4),repeat=2) if a+b<=3]
    n3=evaluate('N3_unique_M0',raw,'PRE dedicated A/B components at unitcost1; budget3. BTO demand A3/B1; risk1 only A final assembly feasible, risk2 only B. POST no component procurement/conversion.');cases.append(n3)
    assert [r['policy'] for r in n3['M0_face']]==[[1,1]] and n3['exact_M3']==n3['M0_face']
    p1=evaluate('P1_strict_face_selection',coproduction({'2A':(2,0),'A+B':(1,1)}),'One acquired kit budget1, PRE conversion quota1. r1:C->2A or r2:C->A+B (designed yield, not empirical automotive BOM). Both cost1. Demand A2/B1; risk1 B route disabled and capacity2, risk2 shared final capacity1, both routes eligible. POST zero-lead final assembly follows order release.');cases.append(p1)
    assert len(p1['M0_face'])==2 and [r['policy'] for r in p1['exact_M3']]==['2A']
    p2=evaluate('P2_service_cost_concessions',[dict(policy=[a,b],cost=a+b,Q=[a,min(b,1)]) for a,b in product(range(4),repeat=2) if a+b<=3],n3['physical_model']);cases.append(p2)
    g={(r['delta'],r['epsilon']):r for r in p2['relaxed_M3_grid']}
    assert [g[k]['min_regret'] for k in [(0,0),(1,0),(0,1),(1,1)]]==[2,1,1,1]
    # Matched physical ablation. Both plants require the SAME G-derived H per vehicle.
    for h in [2,1]:
        p=evaluate('P3_nested_shared_H'+str(h),coproduction({'2A':(2,0),'A+B':(1,1)},h),
            'Same as P1; add common complement G->H (lead1), then A+H->vehicleA or B+H->vehicleB, unit coefficients. Normal G stock='+str(h)+'; normal H processing capacity2 day1, final assembly day2, all orders released1 due2. PRE components ready at reveal. Shared H is consumed once; no carry-in finished cars or other supplies.');cases.append(p)
    assert [r['R'] for r in cases[-2]['M0_face']]==[0,1] and [r['R'] for r in cases[-1]['M0_face']]==[0,0]
    # Symmetric variable labels (D) do not establish a distinct operational decision.
    sym=evaluate('N4_variable_symmetry',[dict(policy='idle',Q=[0,0],cost=0),dict(policy='C-only',Q=[0,0],cost=1),dict(policy='identical_route_1',Q=[1,1],cost=1),dict(policy='identical_route_2',Q=[1,1],cost=1)],'One source kit can be acquired for cost1 under budget1 and converted by either of two physically identical PRE routes (capacity1) to the same complete-order component. Unconverted C may remain but has no POST assembly route. No distinct timing, resource or outcome between the labelled converted routes. Synthetic symmetry diagnostic only.');cases.append(sym)
    assert len(sym['M0_face'])==2 and len({tuple(r['Q']) for r in sym['M0_face']})==1
    allrows=[];grids=[]
    for c in cases:
        for r in c['all_feasible_policies']:
            allrows.append(dict(case_id=c['id'],policy=json.dumps(r['policy']),Q1=r['Q'][0],Q2=r['Q'][1],Q_star1=c['Q_star'][0],Q_star2=c['Q_star'][1],V=r['V'],cost=r['cost'],R=r['R'],M0_member=r in c['M0_face'],exact_M3_member=r in c['exact_M3'],minimax_regret_member=r in c['unconstrained_minimax_regret'],pareto_member=r in c['pareto_front']))
        for r in c['relaxed_M3_grid']:grids.append(dict(case_id=c['id'],**{k:json.dumps(v) if isinstance(v,list) else v for k,v in r.items()}))
    table('verification/all_feasible_policies.csv',allrows);table('verification/all_tolerance_breakpoints.csv',grids)
    dump('verification/enumeration_summary.json',dict(passed=True,cases=len(cases),unique_physical_examples=7,reused_example_roles=['N3_unique_M0','P2_service_cost_concessions'],feasible_policy_rows=len(allrows),unique_physical_policy_records=46,tolerance_cells=len(grids),complete_enumeration=True,includes_unconverted_kits_and_overstock=True,not_a_general_M3_implementation=True,GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0))
    print(json.dumps(dict(cases=len(cases),policy_rows=len(allrows),all_checks_passed=True)))
