"""Count original Gurobi nonzeros without retaining the entire dense matrix."""
import json
from collections import Counter
from time import perf_counter
import sys

import gurobipy as gp
import psutil
from prefab_v301.direct_milp import Direct
from .measure import OUT
from .model import panel


class BlockAudit(Direct):
    def flush(self):
        self.model.update()
        assert self.model.NumConstrs==len(self.buffer)
        assert self.model.NumNZs<=self.pending
        if self.model.NumNZs!=self.pending:
            for family,row in self.buffer:
                self.nnz[family]+=self.model.getRow(row).size()
        else:
            self.nnz.update(self.families)
        self.blocks+=1
        self.model.remove([row for _,row in self.buffer])
        self.model.update()
        self.pending=0
        self.buffer.clear()
        self.families.clear()
        if psutil.virtual_memory().available<5*2**30:
            raise MemoryError("system reserve")

    def _row(self,key,expr):
        n=sum(e.size() if isinstance(e,gp.LinExpr) else int(isinstance(e,gp.Var))
              for e in (expr._lhs,expr._rhs))
        self.families[key[0]]+=n
        self.pending+=n
        self.buffer.append((key[0],self.model.addConstr(expr)))
        self.count+=1
        if self.pending>=8_000_000:
            self.flush()

    def __init__(self,data,env):
        self.pending=self.blocks=self.count=0
        self.nnz=Counter()
        self.buffer=[]
        self.families=Counter()
        super().__init__(data,env)
        self.flush()


def run(size):
    assert psutil.virtual_memory().available>8*2**30
    data=panel(size)
    ref=json.loads((OUT/f'{size}_stream.json').read_text())
    with gp.Env(empty=True) as env:
        env.setParam('OutputFlag',0)
        env.setParam('MemLimit',5)
        env.start()
        start=perf_counter()
        m=BlockAudit(data,env)
        assert m.count==sum(ref['raw_rows'].values()) and m.identity==ref['identity']
        assert m.nnz==ref['raw_terms']
        rec=dict(identity=m.identity,blocks=m.blocks,rows=m.count,native_nnz=m.nnz,
                 integer=m.model.NumIntVars,seconds=round(perf_counter()-start,3),
                 peak_process_MiB=round(psutil.Process().memory_info().peak_wset/2**20,2),
                 execution_authorized=False)
        (OUT/f'{size}_blocks.json').write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n')
        print(size,m.blocks,sum(m.nnz.values()),rec['seconds'])
        m.model.dispose()


if __name__=='__main__':
    run(sys.argv[1])
