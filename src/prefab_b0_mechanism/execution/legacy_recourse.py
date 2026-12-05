"""Execute ONLY frozen construction ASTs against a pure symbolic recorder.

No old module imports: prefab_v25.model and direct_diagnostics import Gurobi.
Their two construction functions instead operate on this non-solving recorder.
The comparison is of coefficient multisets/domains, not model-size agreement.
"""
import ast
import hashlib
import inspect
import json
import math
from collections import defaultdict, Counter
from fractions import Fraction as F
from pathlib import Path
from types import SimpleNamespace

from prefab_v25.data import CELL,NOMINAL,OEM,PACK,PROD,T1,Scenario,receipts
from prefab_b0_parametric.linear import LinearModel,Expr
from prefab_b0_parametric.direct import build_direct


class Affine:
    def __init__(self,terms=None,constant=0):
        self.terms = {k:F(v) for k,v in (terms or {}).items() if v}
        self.constant = F(constant)

    def __add__(self,other):
        other = affine(other);terms = self.terms.copy()
        for k,v in other.terms.items():
            terms[k] = terms.get(k,F(0))+v
        return Affine(terms,self.constant+other.constant)
    __radd__ = __add__

    def __mul__(self,other):
        return Affine({k:v*F(other) for k,v in self.terms.items()},self.constant*F(other))
    __rmul__ = __mul__
    def __sub__(self,other):
        return self+affine(other)*(-1)
    def __rsub__(self,other):
        return affine(other)+self*(-1)
    def __eq__(self,other):
        return self-affine(other),"="
    def __le__(self,other):
        return self-affine(other),"<="
    def __ge__(self,other):
        return affine(other)-self,"<="


def affine(value):
    return value if isinstance(value,Affine) else Affine(constant=F(str(value)))


class Column(Affine):
    def __init__(self,name,lb=0,ub=None):
        super().__init__({name:1});self.name=name;self.LB=lb;self.UB=ub


class Recorder:
    def __init__(self,names):
        self.names=names;self.columns={};self.rows=[];self.Params=SimpleNamespace()

    def addVar(self,vtype=None,name=None,lb=0,ub=None):
        column=Column(name,lb,ub);self.columns[name]=column;return column

    def addVars(self,keys,vtype=None,name=None):
        prefix,kind = name.split("_",1)
        scenario=self.names[int(prefix[1:])]
        kind={"K_release":"K","I":"I","in":"in","q":"q","y":"y"}[kind]
        return {key:self.addVar(vtype=vtype,name="post|"+scenario+"|"+kind+"|"+
            "|".join(map(str,key if isinstance(key,tuple) else (key,)))) for key in keys}

    def addConstr(self,relation,name=None):
        frame=inspect.currentframe().f_back
        self.rows.append(dict(expression=relation[0],sense=relation[1],name=name or "anon_"+str(len(self.rows)),
            source=frame.f_code.co_filename+":"+str(frame.f_lineno)))
        return self.rows[-1]

    def setObjective(self,*args):
        pass
    def update(self):
        pass


def function_only(path,name,namespace):
    tree=ast.parse(Path(path).read_text(encoding="utf-8"))
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name == name)
    if any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr == "optimize" for n in ast.walk(node)):
        raise ValueError("construction AST unexpectedly contains optimization")
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),"exec"),namespace)
    return namespace[name]


def legacy_specification(root,network,profiles):
    """Original post model, with original economic budget row excluded for B0."""
    root=Path(root);names=[p.name for p in profiles];record=Recorder(names)
    def linexpr(coeff=None,columns=None):
        return Affine() if coeff is None else sum((q*c for q,c in zip(coeff,columns)),Affine())
    gp=SimpleNamespace(Model=lambda *a,**kw:record,LinExpr=linexpr,quicksum=lambda x:sum(x,Affine()))
    grb=SimpleNamespace(INTEGER="I",MAXIMIZE=-1)
    block=function_only(root / "src/prefab_v25/model.py","_block",dict(defaultdict=defaultdict,gp=gp,GRB=grb))
    def prices(r,premium):
        values=(F(1),r,r*(1+premium));scale=math.lcm(*(v.denominator for v in values))
        return scale,[int(v*scale) for v in values]
    namespace=dict(gp=gp,GRB=grb,TIME_LIMIT=30,SOFT_MEM_GB=1,prices=prices,
        T1=T1,OEM=OEM,PACK=PACK,CELL=CELL,PROD=PROD,receipts=receipts,NOMINAL=NOMINAL,Scenario=Scenario,
        prior=SimpleNamespace(prior=SimpleNamespace(_block=block)))
    build=function_only(root / "artifacts/v25_phase22_20261110_222857/direct_diagnostics.py","build",namespace)
    build(network,[SimpleNamespace(name=p.name,factors=(p.release,p.production,p.transport)) for p in profiles],1,F(1),F(0))
    model=LinearModel(metadata=dict(formulation="LEGACY_PHASE22_POST_SYMBOLIC",source_sha256=network.source_sha256))
    for name,column in record.columns.items():
        model.var(name,lb=column.LB,ub=column.UB,stage="POST:"+name.split("|")[1] if name.startswith("post|") else "PRE")
    sources={}
    for i,row in enumerate(record.rows):
        if row["name"] == "budget":
            continue  # New first-stage cost model is intentionally outside this proof.
        name="legacy_row_"+str(i)
        expr=row["expression"]
        model.row(name,Expr(expr.terms,expr.constant),row["sense"])
        sources[name]=row["source"]
    model.objectives=[("max",Expr({"Z":F(1)})),("min",Expr())]
    return model,sources


def canonical_row(expression,sense):
    values=[expression.constant,*expression.terms.values()]
    scale=math.lcm(*(v.denominator for v in values))
    coef={k:int(v*scale) for k,v in expression.terms.items() if v}
    constant=int(expression.constant*scale)
    divisor=math.gcd(*[abs(v) for v in (*coef.values(),constant)]) or 1
    coef={k:v//divisor for k,v in coef.items()};constant//=divisor
    if sense == "=" and next(iter(sorted(coef.items())),("",constant))[1] < 0:
        coef={k:-v for k,v in coef.items()};constant=-constant
    return json.dumps(dict(sense=sense,terms=sorted(coef.items()),constant=constant),sort_keys=True,separators=(",",":"))


def compare_recourse(root,network,profiles,preparation,costs):
    legacy,sources=legacy_specification(root,network,profiles)
    new=build_direct(network,profiles,preparation,costs,"P1").model
    old_rows=Counter(canonical_row(expr,sense) for _,expr,sense in legacy.rows)
    new_rows=Counter(canonical_row(expr,sense) for name,expr,sense in new.rows if name.startswith("post|"))
    old_variables={k:v for k,v in legacy.variables.items() if k.startswith("post|")}
    new_variables={k:v for k,v in new.variables.items() if k.startswith("post|")}
    if old_variables != new_variables or old_rows != new_rows:
        raise ValueError(dict(variable_domains_equal=old_variables == new_variables,
                             missing=list((old_rows-new_rows).items())[:2],extra=list((new_rows-old_rows).items())[:2]))
    digest=lambda value:hashlib.sha256(json.dumps(value,sort_keys=True,default=str).encode()).hexdigest()
    return dict(profiles=[p.name for p in profiles],variables=len(old_variables),rows=sum(old_rows.values()),
        canonical_rows_sha256=digest(sorted(old_rows.items())),variable_domains_sha256=digest(old_variables),
        exact_row_multiset_equal=True,exact_column_domains_equal=True,
        proof="IDENTITY_AFTER_CANONICAL_ALIASES;SAME_X_STATE_AND_PROFILES;NEW_PREPARATION_OUTSIDE_POST_PROJECTION",
        original_solver_crosscheck_pending=True),legacy,sources
