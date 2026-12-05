"""Independent shipment enumeration for every tiny policy; no generic optimization model."""
import json
from itertools import product
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]
checks=[]
for p in sorted((OUT/'verification').glob('[NP][1-4]_*.json')):
    d=json.loads(p.read_text(encoding='utf-8'))
    for row in d['all_feasible_policies']:
        q=[]
        for w in range(2):
            name=row['policy'];cid=d['id']
            if cid.startswith('N1'):
                a,b,x=name
                feasible=[u+v for ua,ub,u,v in product(range(x+1),range(x+1),range(3),range(3)) if ua+ub<=x and ua<=([0,1][w]) and ub<=([1,0][w]) and u<=a+ua and v<=b+ub]
            elif cid.startswith(('N3','P2')):
                a,b=name
                feasible=[u+v for u,v in product(range(4),range(2)) if u<=a and v<=b and (v==0 if w==0 else u==0)]
            else:
                stock={'idle':(0,0),'C-only':(0,0),'2A+B':(2,1),'A+2B':(1,2),'2A':(2,0),'A+B':(1,1),'identical_route_1':(1,0),'identical_route_2':(1,0)}[name]
                if cid.startswith('N4'):feasible=[u for u in range(2) if u<=stock[0]]
                elif cid.startswith('N2'):feasible=[u+v for u,v in product(range(3),repeat=2) if u<=stock[0] and v<=stock[1] and (v==0 if w==0 else u==0)]
                else:
                    h=int(cid[-1]) if cid.startswith('P3') else 4
                    feasible=[u+v for made_h,u,v in product(range(h+1),range(3),range(2)) if made_h<=2 and u+v<=made_h and u<=stock[0] and v<=stock[1] and (v==0 if w==0 else u+v<=1)]
                # For P1, made_h is an auxiliary unconstraining plentiful kit resource, cap2 is enough for demand.
            q.append(max(feasible))
        assert q==row['Q'],(cid,name,q,row['Q'])
        checks.append(dict(case_id=d['id'],policy=name,Q=q,match=True))
(OUT/'verification/independent_recourse_checks.json').write_text(json.dumps(dict(passed=True,policy_checks=len(checks),scenario_checks=2*len(checks),checks=checks,GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0),ensure_ascii=False,indent=2),encoding='utf-8')
print(f'{len(checks)} policy / {2*len(checks)} scenario values independently enumerated: PASS')
