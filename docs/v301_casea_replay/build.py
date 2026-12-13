"""Phase 6A offline construction. No optimizer environment or execution path."""
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import csv
import hashlib
import json

from prefab_v301 import direct_milp
from prefab_v301.adapter import load_candidate, compile_instance
from prefab_v301.direct_input import Input
from prefab_v301.verification import replay, audit_case_a, audit_risk

out = Path(__file__).parent
candidate = load_candidate('A')
d = candidate.data
assert d['execution_authorized'] is False
assert len(d['unknown_to_override']) == 17
reg = {p['parameter_id']:p for p in d['parameter_registry']}
assert all(reg['A.U.'+k]['value'] is None for k in d['unknown_to_override'])
audit_case_a(candidate)
audit_risk(candidate)
i = compile_instance(candidate,'BASE','unrestricted')
assert len(i.orders)==1286 and sum(o.quantity for o in i.orders.values())==28000
resources = frozenset(r for a in i.activities.values() if a.kind=='purchase' for r,_ in a.uses)
data = Input(i,'START',resources,{}, {})
prep = {}
for leg in d['budget_ref']['trajectory']:
    for sku,n in leg['by_sku'].items():
        a, = [a for a in i.activities.values() if a.uses==((leg['activity'],1),) and a.outputs[0][0][1]==sku]
        prep[leg['day'],a.id]=n
p=replay(i,'PRE',prep,{})
assert p.terminal=={('zp7','BEV'):1} and p.prep_cost==i.budget==Fraction(59,40)
# Deterministic first-day complete cohort. No selection by outcome.
due={o.id:o.quantity for o in i.orders.values() if o.due==0}
assert sum(due.values())==2000
ship={(0,o):q for o,q in due.items()}
starts=Counter({(0,i.orders[o].assembly):q for o,q in due.items()})
seats=defaultdict(list)
for a in i.activities.values():
    if a.id.startswith(("seat-supplier_prod::","seat-supplier_inv::")):
        assert a.lead==0
        seats[a.outputs[0][0][1]].append(a.id)
for o,q in due.items():
    for (node,sku),units in i.activities[i.orders[o].assembly].inputs:
        for a in seats.get(sku,[]):
            starts[0,a]+=q*units
for s in i.scenarios:
    t=replay(i,'POST',starts,ship,scenario=s,protection=p.terminal)
    assert t.terminal_unfilled==26000 and t.on_time==2000
assert t.backlog_vehicle_days==sum((37-o.due)*o.quantity for o in i.orders.values() if o.due)

# Substitute a witness and count unmerged terms while traversing actual Direct rows.
# Immutable expressions retain the same copying semantics as fresh LinExpr(stock).
class Expr:
    __slots__=('val','terms')
    def __init__(self,x=0,terms=0):
        if isinstance(x,Expr):
            self.val,self.terms=x.val,x.terms
        else:
            self.val,self.terms=x,terms
    def __add__(self,y):
        if isinstance(y,Expr):
            return Expr(self.val+y.val,self.terms+y.terms)
        return Expr(self.val+y,self.terms)
    __radd__=__add__
    def __rmul__(self,n):
        return Expr(n*self.val,self.terms if n else 0)
    def __sub__(self,y): return self+(-1*y)
    def __rsub__(self,y): return (-1*self)+y
    def __le__(self,y): return self-y,'<='
    def __ge__(self,y): return self-y,'>='
    def __eq__(self,y): return self-y,'='

class Offline(direct_milp.Direct):
    def _var(self,key,ub):
        family = key[0]
        if len(key)>1: _,w,*rest=key
        val=0
        if family=='x' and w=='PRE':
            val=prep.get(tuple(rest),0)
        if family=='I':
            day,state=rest
            val=stock[w,day][state]
        if family=='x' and w!='PRE': val=starts[tuple(rest)]
        if family=='y': val=ship.get(tuple(rest),0)
        if family=='U': val=i.orders[rest[-1]].quantity-due.get(rest[-1],0)
        if family=='z': val=2000
        if family=='b': val=t.backlog_vehicle_days
        assert key not in self.v and 0<=val<=ub<2**53
        self.v[key]=Expr(val,1)
        variables[family]+=1
        return self.v[key]

    def _row(self,key,row):
        expr,sense=row
        assert {'<=':expr.val<=0,'>=':expr.val>=0,'=':expr.val==0}[sense],(key,expr.val)
        rows[key[0]]+=1
        terms[key[0]]+=expr.terms

stock=defaultdict(Counter)
for w in i.scenarios:
    for day in i.post_days:
        stock[w,day].update(p.terminal)
        for lot in i.opening_lots+i.history:
            if lot.day<=day: stock[w,day][lot.state]+=lot.quantity
        for (_,aid),q in starts.items():
            for state,u in i.activities[aid].inputs: stock[w,day][state]-=q*u
            for state,u in i.activities[aid].outputs: stock[w,day][state]+=q*u
        for o,q in due.items(): stock[w,day][i.orders[o].shipment]-=q
        assert min(stock[w,day].values())>=0
stock['PRE',0].update(p.terminal)
variables,rows,terms=Counter(),Counter(),Counter()
sink=SimpleNamespace(update=lambda:None,setObjective=lambda *_:None)
offline=SimpleNamespace(Model=lambda *a,**kw:sink,LinExpr=Expr,quicksum=lambda seq:sum(seq,Expr()))
with patch.object(direct_milp,'gp',offline):
    model=Offline(data,None)
assert model.cost.val==model.scale*i.budget
assert all(model.bd[w].val==t.backlog_vehicle_days and model.otd[w].val==2000 for w in i.scenarios)
assert variables['U']==variables['y']==1286*37*7
report=dict(execution_authorized=False,solver_calls=0,case='A1',setting='BASE',policy='unrestricted',
            clock=data.clock,identity=model.identity,configuration_sha=i.input_sha256,
            scenarios={w:s.rhs_sha256 for w,s in i.scenarios.items()},orders=28000,groups=len(i.orders),
            variables=variables,rows=rows,unmerged_terms=terms,totals=[sum(c.values()) for c in (variables,rows,terms)],
            witness='one additional OEM pack; deliver all 2000 day-zero orders and stop; feasibility only',
            witness_otd=t.on_time,witness_bd=t.backlog_vehicle_days,pre_cost=str(p.prep_cost),scale=model.scale,post_unfilled=t.terminal_unfilled,
            sources={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in Path('src/prefab_v301').glob('*.py')})
(out/'model.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(report['totals'])

with Path('data/V3.0.1_experiment_id_aliases.csv').open(encoding='utf-8-sig') as f:
    aliases={r['historical_id']:r for r in csv.DictReader(f) if r['case']=='A'}
factors={'W','beta','alpha_supply','alpha_processing','alpha_transport','risk_panel',
         'proc_scale','recovery_override','risk_duration_shift','release','plan_mode','eval_H'}
seen={}
with (out/'sensitivity.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['registered_id','difference_from_BASE','budget','risk_ids','canonical_config_id','compare_once_as','execution_authorized'])
    for e in d['experiments']:
        name=e['experiment_id']
        if name!='BASE' and not (name.startswith('OF.') and name.split('.')[1] in factors):
            continue
        a=aliases[name]
        assert a['source_config_sha256']==i.input_sha256
        key=a['canonical_config_id']
        diff={k:v for k,v in e['settings'].items() if i.settings[k]!=v}
        assert len(diff)<=1
        w.writerow([name,json.dumps(diff),e['budget'],'|'.join(e['effective_risk_scenarios']),key,seen.setdefault(key,name),False])
print('unique including BASE',len(seen))
with (out/'risk_inputs.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['stress','resource','day','source_day_equivalent','nominal','available','loss'])
    for name,s in i.scenarios.items():
        for r,v in s.post_caps.items():
            if v!=i.post_nominal_caps[r]:
                for day,q in enumerate(v):
                    n=i.post_nominal_caps[r][day]
                    w.writerow([name,r,day,61+day%14,n,q,n-q])
