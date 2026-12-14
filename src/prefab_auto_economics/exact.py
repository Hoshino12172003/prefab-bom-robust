"""Automotive-only integer budget construction. No solve or certification dispatch."""
from dataclasses import replace
from fractions import Fraction as F
from math import lcm

from prefab_v301_v2.model import V2, gp, require, semantic_hash
from .prices import automotive

RADIX=1000


def priced(data,name,scope,annual,budget):
    require(type(budget) is F and budget>=0,'exact budget required')
    # The original scalar guard remains active for all legacy callers.
    base=automotive(data,name,scope,annual,F(0))
    i=base.inst
    return replace(base,inst=replace(i,budget=budget,experiment_sha256=semantic_hash(
        [i.experiment_sha256,'radix',RADIX,budget])))


def columns(prices,upper,budget):
    """Return (scale, rows) with least significant coefficient digits first."""
    require(len(prices)==len(upper) and all(type(x) is int and x>=0 for x in upper),'bounds')
    require(all(type(p) is F and p>=0 for p in [budget,*prices]),'nonnegative fractions')
    scale=lcm(budget.denominator,*(p.denominator for p in prices))
    amounts=[int(p*scale) for p in prices]
    cap=int(budget*scale)
    rows=[]
    carry=0
    while cap or any(amounts) or not rows:
        digits=[v%RADIX for v in amounts]
        total=carry+RADIX-1+sum(a*b for a,b in zip(digits,upper))
        require(2*total+RADIX<2**53,'unsafe column')
        carry=total//RADIX
        rows.append((digits,cap%RADIX,carry))
        cap//=RADIX
        amounts=[v//RADIX for v in amounts]
    return scale,rows


def add_budget(d):
    i=d.data.inst
    terms=[]
    for k,v in d.v.items():
        if k[:2]==('x','PRE'):
            terms.append((i.activities[k[3]].pre_cost,v))
        elif k[:2]==('I','PRE') and k[2]<0 and k[3] in i.holding:
            terms.append((i.holding[k[3]],v))
    prices,variables=zip(*terms)
    scale,rows=columns(prices,[int(v.UB) for v in variables],i.budget)
    slack=[]
    prev=0
    for j,(digits,rhs,bound) in enumerate(rows):
        s=d._var(('slack',j),RADIX-1)
        nxt=d._var(('carry',j),bound) if j+1<len(rows) else 0
        d._row(('column',j),gp.LinExpr(digits,list(variables))+s+prev==rhs+RADIX*nxt)
        slack.append(s)
        prev=nxt
    return scale,tuple(reversed(slack))


class ExactV2(V2):
    """Build only. L3 must maximize slack digits high to low under certified locks."""
    def __init__(self,data,env):
        require(data.inst.experiment_id.startswith('A-BAL42-V2/'),'automotive only')
        super().__init__(data,env)
        self.model.remove(self.rows.pop(('budget',)))
        self.scale,self.priority=add_budget(self)
        self.cost=None
        self.identity=semantic_hash([self.identity,'exact-budget',RADIX,self.scale])
        self.model.update()

    def _block(self,w):
        if w!='PRE':
            return super()._block(w)
        # Build physical PRE using a temporary zero RHS; never expose the provisional row.
        actual=self.data
        self.data=replace(actual,inst=replace(actual.inst,budget=F(0)))
        try:
            super()._block(w)
        finally:
            self.data=actual

    def _advance(self,certified_value):
        raise RuntimeError('construction only: legacy scalar locks not applicable')
