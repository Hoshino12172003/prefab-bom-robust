"""Optional read-only matrix check of three representatives. No dispatch."""
import csv
import time
import gurobipy as gp
from prefab_v301.benchmark_c import OUT, load, sizes
from prefab_v301.direct_milp import Direct


def check():
    rows = []
    with gp.Env(empty=True) as env:
        env.setParam('OutputFlag',0)
        env.setParam('MemLimit',2)
        env.start()
        for size in 'SML':
            data = load(f'C-{size}-01',16)
            start = time.perf_counter()
            d = Direct(data,env)
            m = d.model
            assert (m.NumVars,m.NumConstrs)==sizes(data.inst)
            assert m.NumIntVars==m.NumVars and m.SolCount==0
            rows.append([data.inst.experiment_id,m.NumVars,m.NumConstrs,m.NumNZs,
                         m.Fingerprint,time.perf_counter()-start,d.identity,gp.gurobi.version()])
            m.dispose()
    with (OUT/'native.csv').open('w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow('id integer rows nnz fingerprint build_seconds input_sha256 version'.split())
        writer.writerows(rows)


if __name__=='__main__':
    check()
