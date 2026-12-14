"""One process per panel and mode. No solve path."""
import json
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter
import gurobipy as gp
import psutil
from prefab_v301.direct_milp import Direct
from .model import Compact, panel

OUT = Path('docs/v301_phase6a2')


class Measured(Compact):
    def __init__(self,data,env,mode):
        self.mode=mode
        self.seconds=Counter()
        self.sampled_rss=Counter()
        self.process=psutil.Process()
        self.sizes=Counter()
        self.counts=Counter()
        self.removed=Counter()
        self.saved=Counter()
        self.variable_count=Counter()
        super().__init__(data,env)

    def profile(self,name,start,count):
        self.seconds[name]+=perf_counter()-start
        if count==1 or count%4096==0:
            self.sampled_rss[name]=max(self.sampled_rss[name],self.process.memory_info().rss)

    def _var(self,key,ub):
        start=perf_counter()
        self.variable_count[key[0]]+=1
        x=super()._var(key,ub)
        self.profile('var_'+key[0],start,self.variable_count[key[0]])
        return x

    def _row(self,key,expr):
        start=perf_counter()
        family=key[0]
        # Diagnostic only, gurobipy 13 TempConstr before coefficient consolidation.
        n=sum(e.size() if isinstance(e,gp.LinExpr) else int(isinstance(e,gp.Var))
              for e in (expr._lhs,expr._rhs))
        self.sizes[family]+=n
        self.counts[family]+=1
        if self.omitted(key):
            self.removed[family]+=1
            self.saved[family]+=n
        if self.mode=="raw":
            Direct._row(self,key,expr)
        elif self.mode=="compact":
            super()._row(key,expr)
        self.profile(family,start,self.counts[family])
        if sum(self.counts.values())%10000==0 and psutil.virtual_memory().available<5*2**30:
            raise MemoryError("system reserve")


def run(size,mode):
    assert mode in ("stream","compact","raw") and (mode!="raw" or size=="Small")
    assert psutil.virtual_memory().available>8*2**30
    data=panel(size)
    with gp.Env(empty=True) as env:
        env.setParam("OutputFlag",0)
        env.setParam("MemLimit",5)
        env.start()
        start=perf_counter()
        m=Measured(data,env,mode)
        elapsed=perf_counter()-start
        model=m.model
        actual=Counter()
        if mode!="stream":
            for key,row in m.rows.items():
                actual[key[0]]+=model.getRow(row).size()
            assert sum(actual.values())==model.NumNZs
            assert model.NumConstrs==len(m.rows)
        assert model.NumIntVars==model.NumVars==sum(m.variable_count.values())
        rec=dict(size=size,mode=mode,identity=m.identity,seconds=round(elapsed,3),
                 peak_process_MiB=round(psutil.Process().memory_info().peak_wset/2**20,2),
                 handler_seconds=m.seconds,sampled_process_rss_bytes=m.sampled_rss,
                 peak_solver_GB=model.MaxMemUsed,version=gp.gurobi.version(),
                 vehicles=sum(o.quantity for o in data.inst.orders.values()), groups=len(data.inst.orders),
                 variables=m.variable_count,continuous=0,raw_terms=m.sizes,raw_rows=m.counts,
                 removed_rows=m.removed,removed_terms=m.saved,native_nnz=actual,
                 native_rows=model.NumConstrs,native_vars=model.NumVars,execution_authorized=False)
        print(size,mode,elapsed,rec['peak_process_MiB'],model.NumNZs)
        (OUT/f'{size}_{mode}.json').write_text(json.dumps(rec,sort_keys=True,indent=2)+'\n')
        model.dispose()


if __name__=="__main__":
    run(*sys.argv[1:])
