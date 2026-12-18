"""Control path only. No native solution or trial output."""
from unittest.mock import patch
import run
from prefab_v301.lccg import Plan
from pool import Pool
import arms

data=run.load('C-S-03',32)
with run.gp.Env(empty=True) as env:
    env.setParam('LogToConsole',0)
    env.start()
    for arm in ('adaptive','no_bounds','no_rank','no_reuse'):
        reduced,_,_=run.reduce_panel(data)
        pool=Pool(reduced,env)
        events=[]
        gen=arms.adaptive(reduced,events.append,arm)
        first=next(gen)
        answer=Plan({},{w:({},{}) for w in first.tracks},0,0)
        second=gen.send((answer,'test'))
        assert second!=first
        gen.close()
        pool.close()
    events=[]
    gen=arms.requests(run.load('C-S-02',128),'no_bounds',env,events.append)
    assert next(gen).Status==1
    assert [e['event'] for e in events]==['screen','input','resume','request']
    gen.close()
