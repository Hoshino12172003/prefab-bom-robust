"""Case A periodic candidate. No dispatch."""
import sys
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path

import gurobipy as gp
from prefab_v301.adapter import require, load_candidate, compile_instance
from prefab_v301.direct_input import Input, START
from prefab_v301.direct_preflight import semantic_hash
from prefab_v301.verification import replay
from prefab_v301_casea.model import Compact

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'docs/v301_phase6a5'))
import periodic

MASK={'Raw-only':'upstream_components','Intermediate-only':'t1_pack','Finished-only':'oem_pack',
      'Unrestricted':'unrestricted','Strict Mixed':'unrestricted'}
PANELS={k+'-only':('NR',k+'_MED',k+'_HIGH') for k in 'SPT'}
PANELS['ALL']=('NR','S_MED','S_HIGH','P_MED','P_HIGH','T_MED','T_HIGH')
HIST=(1029,1029,147,147)
RES=('BUY@battery-supplier_trans','battery-supplier_trans->battery-supplier_prod',
     'battery-supplier_prod->battery-supplier_inv','battery-supplier_inv->zp7')
RAW=('battery-supplier_trans','battery-supplier_prod')
KIT=periodic.C.data['incremental_costs']['kit']


def inputs(b,policy='Unrestricted',panel='ALL',budget=F(3009,40),limits=HIST):
    require(len(limits)==4 and all(type(q)==int and q>=0 for q in limits),'quota')
    mask=compile_instance(periodic.C,'BASE',MASK[policy]).terminal
    caps=dict(b.pre_caps)
    for r,n in zip(RES,limits):
        caps[r]=tuple(n if x else 0 for x in caps[r])
    i=replace(b,terminal=replace(mask,id=policy),pre_caps=caps,budget=F(budget),
              scenarios={w:b.scenarios[w] for w in PANELS[panel]})
    return Input(i,START,frozenset(r for a in i.activities.values() if a.kind=='purchase' for r,_ in a.uses),{},{})


def levels(stock):
    return [min(stock.get((n,s),0)//q for s,q in KIT.items()) for n in RAW]+[
        stock.get((n,'BEV'),0) for n in ('battery-supplier_inv','zp7')]


def mixed(stock):
    a,b,c,d=levels(stock)
    return sum(x>0 for x in (a+b,c,d))>=2


class V2(Compact):
    def __init__(self,data,env,fixed=None):
        i=data.inst
        if fixed is not None:
            p=replay(i,'PRE',fixed,{})
            require(len(i.scenarios)==1 and (i.terminal.id!='Strict Mixed' or mixed(p.terminal)), 'fixed domain')
        super().__init__(data,env)
        self.fixed=fixed
        if i.terminal.id=='Strict Mixed':
            self._strict()
        if fixed is not None:
            for key,x in self.v.items():
                if key[:2]==('x','PRE'):
                    x.LB=x.UB=fixed.get(key[2:],0)
        self.model.update()
        self.identity=semantic_hash([self.identity,i.terminal.id,None if fixed is None else sorted(fixed.items())])

    def _strict(self):
        a,b,c,d=[self._var(('present',j),1) for j in range(4)]
        for node,x in zip(RAW,(a,b)):
            for sku,q in KIT.items():
                self._row(('kit',node,sku),self.v['I','PRE',0,(node,sku)]>=q*x)
        for node,x in zip(('battery-supplier_inv','zp7'),(c,d)):
            self._row(('pack',node),self.v['I','PRE',0,(node,'BEV')]>=x)
        self._row(('one_raw',),a+b<=1)
        self._row(('mixed',),a+b+c+d>=2)
