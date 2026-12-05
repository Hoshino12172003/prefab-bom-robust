"""Finite hand-sized physical-BOM arithmetic, not an optimization-model implementation."""
import hashlib,json
from itertools import product
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]

def write(name,data):(OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')

# Common component C -> one A or B assembly. Risk1 disables A conversion;
# risk2 disables B conversion. PRE quotas2, purchase budget3, demand2 each.
rows=[]
for a,b,x in product(range(3),range(3),range(4)):
    if a+b>2 or a+b+x>3:continue
    q=(a+b+min(x,1,2-b),a+b+min(x,1,2-a))
    rows.append(dict(policy=[a,b,x],cost=a+b+x,Q=list(q),V=min(q)))
c=[max(r['Q'][w] for r in rows) for w in range(2)]
for r in rows:r['R']=max(c[w]-r['Q'][w] for w in range(2))
v=max(r['V'] for r in rows);cost=min(r['cost'] for r in rows if r['V']==v)
face=[r for r in rows if r['V']==v and r['cost']==cost]
assert c==[3,3] and v==3 and cost==3 and face==[dict(policy=[1,1,1],cost=3,Q=[3,3],V=3,R=0)]
write('verification/flip_without_regret_value.json',dict(scope='SYNTHETIC_VERIFICATION_ONLY_COMMON_PARENT_NOT_FROZEN_CASE_EDIT',
    domain='0<=a,b<=2; x>=0 integer; a+b<=2; a+b+x<=3',rows=rows,Q_star=c,M0_face=face,
    frozen_left=[0,2,1],frozen_right=[2,0,1],Gurobi_initializations=0,optimize_calls=0))

# Scenario1 only A final assembly; scenario2 only B; PRE prepare one component
# per product at unitcost1, demand A3/B1, totalbudget3. This is not risk-demand.
rows=[]
for a,b in product(range(4),range(2)):
    if a+b>3:continue
    q=[a,b];rows.append(dict(policy=[a,b],cost=a+b,Q=q,V=min(q),R=max(3-a,1-b)))
v=max(r['V'] for r in rows);cost=min(r['cost'] for r in rows if r['V']==v)
m0=[r for r in rows if r['V']==v and r['cost']==cost];rr=min(r['R'] for r in rows)
m2=[r for r in rows if r['R']==rr]
assert [r['policy'] for r in m0]==[[1,1]] and all(r not in m0 for r in m2)
write('verification/criterion_separation.json',dict(scope='SYNTHETIC_VERIFICATION_ONLY',rows=rows,Q_star=[3,1],M0=m0,M2=m2,
    M3_exact=m0,M3_epsilon1=[r for r in rows if r['V']>=v and r['cost']<=cost+1 and r['R']==1]))

# One PRE kit, choose conversion recipe C->2A OR C->A+B, both cost1,
# capacity1. R1 cannot assemble B, allows2A; R2 shared finalcapacity1.
policies=[]
for name,a,b in [('2A',2,0),('A+B',1,1)]:
    q=[min(a,2),min(a+b,1)]
    policies.append(dict(policy=name,Q=q,V=min(q),cost=1,R=max(2-q[0],1-q[1])))
assert [(p['V'],p['cost'],p['R']) for p in policies]==[(1,1,0),(1,1,1)]
write('verification/exact_M3_face_screening.json',dict(scope='SYNTHETIC_VERIFICATION_ONLY_MULTI_OUTPUT_PRE_RECIPE',
    input='one kit C',recipes={'r1':{'A':2},'r2':{'A':1,'B':1}},Q_star=[2,1],M0_face=policies,M3=[policies[0]],
    caution='co-production witness, not empirical automotive recipe'))

traces=[]
for name in ['T3_flip_left','T3_flip_right','T3_shared_mask','T3_third_cap']:
    path=ROOT/'docs/b1_p1_prototype/synthetic_instances'/(name+'.json');d=json.loads(path.read_text(encoding='utf-8'))['instance']
    traces.append(dict(instance=name,source=path.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        W=d['W'],H=d['H'],budget=d['budget'],fixed_terminal=d['fixed_terminal'],initial={s['id']:s['initial'] for s in d['states']},
        orders=d['orders'],activities=d['activities'],resources=d['resources'],scenarios=d['scenarios'],NR_reference='ABSENT_FROM_FROZEN_SCENARIO_CATALOG'))
write('verification/T3_frozen_comparison_conditions.json',traces)
fixed=[(a,b) for a,b in product(range(2),repeat=2) if a+b<=1]
assert max(min(a,b) for a,b in fixed)==0
assert min(max(a for a,b in fixed),max(b for a,b in fixed))==1
write('verification/decision_enumeration_checks.json',dict(passed=True,finite_physical_witnesses=3,
    fixed_use_one_unit_allocations=[[1,0],[0,1]],fixed_use_worst_service=0,adaptive_worst_service=1,
    fixed_use_example_conditions='one shared prepared unit; risk1 only A route usable; risk2 only B; demand1 each; can idle',
    executed_solver_calls=0,Gurobi_initializations=0,ML_fits=0,not_a_regret_solver=True))
print('three finite physical witness checks PASS; no solver imports')
