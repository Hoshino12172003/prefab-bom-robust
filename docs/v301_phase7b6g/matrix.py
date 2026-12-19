"""Rebuild the first restricted master with four globally valid rows. Never solve."""
import json
from bounds import full,derive,ROOT
from full import gp,lccg,build,snapshot
from prefab_v301.direct_check import residuals

def verify():
    data=full()
    cuts=derive(data)[0]
    src=ROOT.parent/'v301-7b6f1-u14-full/BOM/events.jsonl'
    with src.open() as f:
        events=(json.loads(line).get('event',{}) for line in f)
        req=next(e for e in events if e.get('event')=='request')
        ans=next(e for e in events if e.get('event')=='response')
    with gp.Env(empty=True) as env:
        env.setParam('OutputFlag',0)
        env.start()
        for rows in ((),tuple(cuts)):
            m=build(data,lccg.Request(tuple(req['task']['tracks']),(),rows),env)
            try:
                snap=snapshot(m)
                if not rows:
                    assert req['matrix']==snap[3]
                v=[0]*m.model.NumVars
                for j,n in ans['nonzero']:
                    v[j]=n
                failures=residuals(snap,v)
                assert m.model.Status==gp.GRB.LOADED
                assert all(k[0]=='joint_cut' for k in failures)
                assert (('joint_cut',0) in failures)==bool(rows)
                print(m.model.NumVars,m.model.NumConstrs,failures)
            finally:
                m.model.dispose()

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    verify()
