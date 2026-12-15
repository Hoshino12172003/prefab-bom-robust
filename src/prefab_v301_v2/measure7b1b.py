"""Build two actual POST blocks, measure row families before presolve. No dispatch."""
import json
import threading
import time
from collections import Counter
from dataclasses import replace

import psutil
from .build import monitor
from .model import V2, inputs, gp
from .risk7b1 import ROOT, periodic, instance


def measure():
    if psutil.virtual_memory().available < 8*2**30:
        raise MemoryError('8 GiB headroom required')
    threading.Thread(target=monitor,daemon=True).start()
    b = periodic.build()[1]
    i = instance(b,'XL')
    ids = ['NR','R14_0_STOP']
    base = inputs(b)
    data = replace(base,inst=replace(base.inst,experiment_id='7B1B-pair',
                                      scenarios={w:i.scenarios[w] for w in ids}))
    with gp.Env(empty=True) as env:
        env.setParam('OutputFlag',0)
        env.setParam('MemLimit',6)
        env.start()
        start = time.perf_counter()
        d = V2(data,env)
        m = d.model
        seconds = time.perf_counter()-start
        assert m.SolCount == 0 and m.NumVars == m.NumIntVars
        width = m.getA().indptr
        cols,rows,nnz,zeros = (Counter() for _ in range(4))
        for k,v in d.v.items():
            key = (k[1] if len(k)>1 else 'PRE')+'/'+k[0]
            cols[key] += 1
            if v.UB == 0:
                zeros[key] += 1
        for k,v in d.rows.items():
            key = (k[1] if len(k)>1 else 'PRE')+'/'+k[0]
            rows[key] += 1
            nnz[key] += int(width[v.index+1]-width[v.index])
        rec = dict(budget=str(data.inst.budget),terminal=data.inst.terminal.id,cols=cols,rows=rows,nnz=nnz,fixed_zero=zeros,seconds=seconds,
                   peak_MiB=psutil.Process().memory_info().peak_wset/2**20,
                   identity=d.identity,version=gp.gurobi.version(),fingerprint=m.Fingerprint,
                   totals=[m.NumVars,m.NumConstrs,m.NumNZs],execution_authorized=False)
        assert rec['totals']==[sum(c.values()) for c in (cols,rows,nnz)]
        (ROOT/'docs/v301_phase7b1b/native.json').write_text(json.dumps(rec,indent=2)+'\n')
        print(rec['totals'])
        m.dispose()


if __name__=='__main__':
    measure()
