"""Read-only disk check, never dispatch. Print ledger CSV to stdout."""
import csv
import json
import re
import sys
from .technical_run import RUN, PROTOCOL, ROOT, digest, cases, periodic, gp, V2, fixed_model, semantic_hash
from .certify import recover


def read(name):
    return json.loads((RUN/name).read_bytes())


def review():
    grant=read('grant.json')
    assert all(digest(ROOT/f)==h for f,h in grant['files'].items())
    assert digest(PROTOCOL)==grant['protocol'] and digest(RUN/'tests.txt')==grant['tests']
    assert not read('closed.json')['execution_authorized']
    items=json.loads(PROTOCOL.read_text())['items']
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('id case step status expected actual ticks bound gap seconds peak_MiB solver_peak_GB int_vio row_vio bound_vio activity holding spend kits model_sha result_sha'.split())
    j=0
    prev=None
    with gp.Env(params={'OutputFlag':0}) as env:
        for item,(name,data,_) in zip(items,cases(periodic.build()[1])):
            joint=V2(data,env)
            parent=None
            prep=None
            for step in [*(f'L{t+1}' for t in range(item['stages'])),*item['fixed']]:
                j+=1
                key=f'{j:02}'
                x=read(key+'.ok')
                t,r,m=x['token'],x['record'],x['metrics']
                assert t==read(key+'.slot') and t['grant']==semantic_hash(grant)
                assert t['index']==j and t['previous']==prev and t['parent']==r['parent']==parent
                assert t['task']==r['task']==grant['order'][j-1]==[name,step]
                assert semantic_hash(r)==x['sha']
                log=RUN/(key+'.log')
                assert digest(log)==m['log_sha256']
                fp=re.findall(r'Model fingerprint: 0x([0-9a-f]+)',log.read_text())
                assert len(fp)==1 and int(fp[0],16)==t['matrix']%2**32
                fixed=step in item['fixed']
                d=fixed_model(data,env,prep,step) if fixed else joint
                assert d.model.Fingerprint==t['matrix']==r['matrix']
                assert d.identity==t['model']==r['model'] and t['input']==d.data.identity()
                if name=='strict_zero':
                    assert m['status']==3 and 'Model is infeasible' in log.read_text()
                    actual=expected='INFEASIBLE'
                else:
                    assert m['status']==2 and r['gap']==0
                    result=recover(d,m['raw'])
                    assert all(semantic_hash(v)==semantic_hash(r[k]) for k,v in result.items())
                    assert all(abs(r[k]-r['ticks'])<=1e-7 for k in ('bound','raw_bound','objective'))
                    actual=r['value']
                    if fixed:
                        expected='1' if step=='STOP' and name in ('zero','scarce','raw','module') else '2'
                        d.model.dispose()
                    else:
                        expected=item['target'][len(d.locks)]
                        parent=x['sha']
                        if step=='L3':
                            prep=dict(result['prep'])
                        else:
                            joint._advance(result['ticks'])
                    assert actual==expected
                out.writerow([j,name,step,m['status'],expected,actual,*(r.get(k) for k in ('ticks','bound','gap')),
                              *(m.get(k) for k in 'seconds peak_MiB solver_peak_GB int_vio row_vio bound_vio activity holding spend kits'.split()),
                              d.identity,x['sha']])
                prev=digest(RUN/(key+'.ok'))
            joint.model.dispose()
    assert j==45==read('closed.json')['accepted']==read('closed.json')['charged']


if __name__=='__main__':
    review()
