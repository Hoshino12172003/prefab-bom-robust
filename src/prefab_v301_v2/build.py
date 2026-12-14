import json,time,threading,os
import psutil
from .model import periodic,inputs,V2,ROOT,gp


def monitor():
    while True:
        if psutil.virtual_memory().available<4*2**30 or psutil.Process().memory_info().rss>10*2**30:
            os._exit(90)
        time.sleep(.25)


if __name__=='__main__':
    assert psutil.virtual_memory().available>12*2**30
    threading.Thread(target=monitor,daemon=True).start()
    u,b,cycle,starts,delivery,loads=periodic.build()
    data=inputs(b)
    assert len(b.orders)==3858 and len(b.scenarios)==7 and len(b.post_days)==65
    assert sum(o.quantity for o in b.orders.values())==84000
    assert sum(p!=q for p,q in zip(u.plan,b.plan))==170
    assert len(b.opening_lots)==8 and len(b.history)==116
    with gp.Env(empty=True) as env:
        env.setParam('OutputFlag',0)
        env.setParam('MemLimit',6)
        env.start()
        start=time.perf_counter()
        m=V2(data,env)
        model=m.model
        assert model.NumVars==model.NumIntVars==7241480 and model.SolCount==0
        rec=dict(vars=model.NumVars,integer=model.NumIntVars,rows=model.NumConstrs,nnz=model.NumNZs,
                 seconds=time.perf_counter()-start,peak_MiB=psutil.Process().memory_info().peak_wset/2**20,
                 internal_GB=model.MaxMemUsed,version=gp.gurobi.version(),identity=m.identity,
                 fingerprint=model.Fingerprint,scale=m.scale,execution_authorized=False)
        print(rec,flush=True)
        (ROOT/'docs/v301_phase6b0/build.json').write_text(json.dumps(rec,indent=2)+'\n',newline='\n')
        model.dispose()
