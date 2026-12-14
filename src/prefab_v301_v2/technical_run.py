"""Single-use Phase 6B-1 runner. No user-selectable output, inputs or solver settings."""
import json
import subprocess
import sys
import time
from hashlib import sha256
from pathlib import Path

import psutil
from gurobipy import GRB
from .model import ROOT, gp, levels, mixed, replay, require, semantic_hash, V2
from .design import OUT, periodic, cases
from .certify import persist, certify, certify_fixed, fixed_model

BASE='63a8040b3517cab736413d9a8642ab03ae57ec57'
SESSION='6b1-38-63a8040b-01'
DOC=ROOT/'docs/v301_phase6b1'
RUN=DOC/SESSION
PROTOCOL=OUT/'technical.json'
TESTS=['tests/test_v301_phase6a2.py','tests/test_v301_phase6b0.py','tests/test_v301_phase6b1.py']


def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT).decode().strip()


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def freeze():
    require(Path.cwd()==ROOT and git('rev-parse','HEAD^')==BASE and
            git('branch','--show-current')=='codex/v301-phase6b1-technical','baseline')
    require(not git('status','--porcelain'),'dirty checkout')
    for line in (OUT/'SHA256SUMS.txt').read_text().splitlines():
        require(digest(ROOT/line[66:])==line[:64],'baseline file')
    files=git('ls-files','src/prefab_v301*','docs/v301_phase6a4/generate.py',
              'docs/v301_phase6a5/periodic.py',*TESTS).splitlines()
    hashes={f:digest(ROOT/f) for f in files}
    spec=json.loads(PROTOCOL.read_text())
    fixtures=list(cases(periodic.build()[1]))
    require(len(fixtures)==len(spec['items'])==10 and spec['execution_authorized'] is False,'scope')
    for item,(label,data,target) in zip(spec['items'],fixtures):
        require(item==dict(id=label,input=data.identity(),stages=3 if target else 1,
                           target=list(map(str,target)) if target else 'INFEASIBLE',
                           fixed=list(data.inst.scenarios) if target else []),'fixture')
    order=[[i['id'],s] for i in spec['items'] for s in
           [*(f'L{j+1}' for j in range(i['stages'])),*i['fixed']]]
    require(len(order)==len(set(map(tuple,order)))==spec['max_calls']==45,'quota')
    return dict(base=BASE,commit=git('rev-parse','HEAD'),files=hashes,protocol=digest(PROTOCOL),
                session=SESSION,directory=RUN.relative_to(ROOT).as_posix(),
                checkout=semantic_hash(str(ROOT)),order=order,solver=gp.gurobi.version(),
                execution_authorized=True,scope='technical only, one use'),spec,fixtures


def check_parent(step,parent,expected):
    require((parent is None)==(step=='L1'),'missing predecessor')
    if parent is not None:
        require(parent['sha']==expected==semantic_hash(parent['record']),'parent digest')
        prev={'L2':'L1','L3':'L2'}.get(step,'L3')
        require(parent['record']['task'][1]==prev,'parent level')


def charge(folder,order,j,task,token):
    require(1<=j<=45 and order[j-1]==task,'quota/order')
    if j>1:
        require(digest(folder/f'{j-1:02}.ok')==token['previous'],'incomplete predecessor')
    persist(folder/f'{j:02}.slot',token)


def expected_fixed(item,step,value):
    require(step in item['fixed'] and value==('2' if step in ('NR','MILD') else item['target'][0]),
            'fixed answer')


def finish(d,item,step,parent,data,token,log):
    """No certificate parameter. Read results exclusively from native model."""
    require(type(d) is V2 and type(d.model) is gp.Model,'native only')
    m=d.model
    check_parent(step,parent,token['parent'])
    require(token['task']==[item['id'],step] and token['input']==d.data.identity() and
            token['matrix']==m.Fingerprint and token['model']==d.identity,'identity')
    status=m.Status
    text=log.read_text(errors='replace')
    require('Optimize a model' in text and ('Optimal solution found' if status==GRB.OPTIMAL
            else 'Model is infeasible') in text,'solver log')
    metrics=dict(status=status,seconds=m.Runtime,solver_peak_GB=m.MaxMemUsed,
                 peak_MiB=psutil.Process().memory_info().peak_wset/2**20,
                 input_hash=token['input'],log_sha256=digest(log),variables=m.NumVars,rows=m.NumConstrs)
    if status==GRB.OPTIMAL:
        vals=m.getAttr('X',m.getVars())
        require(m.IntVio<=1e-9 and m.ConstrVio<=1e-8 and m.BoundVio<=1e-8,'quality')
        metrics.update(raw=vals,int_vio=m.IntVio,row_vio=m.ConstrVio,bound_vio=m.BoundVio)
    if step in item['fixed']:
        result=certify_fixed(d,parent,step,data)
        expected_fixed(item,step,result['record']['value'])
    else:
        require(step==f'L{len(d.locks)+1}','level')
        result=certify(d,item,parent)
    r=result['record']
    require(r['task']==token['task'] and r['parent']==token['parent'],'chain')
    if status==GRB.OPTIMAL:
        prep=dict(r['prep'])
        i=d.data.inst
        p=replay(i,'PRE',prep,{})
        fee=sum(i.activities[a].pre_cost*n for (_,a),n in prep.items())
        metrics.update(kits=levels(p.terminal),activity=str(fee),holding=str(p.prep_cost-fee),
                       spend=str(p.prep_cost),scale=d.scale)
        if i.terminal.id=='Strict Mixed':
            require(mixed(p.terminal),'strict')
    return dict(token=token,metrics=metrics,**result)


def execute(env,grant,spec,fixtures):
    j=0
    previous=None
    for item,(_,data,_) in zip(spec['items'],fixtures):
        joint=V2(data,env)
        parent=parent_sha=None
        for step in [*(f'L{n+1}' for n in range(item['stages'])),*item['fixed']]:
            j+=1
            task=[item['id'],step]
            fixed=step in item['fixed']
            check_parent(step,parent,parent_sha)
            d=fixed_model(data,env,dict(parent['record']['prep']),step) if fixed else joint
            m=d.model
            require(m.NumVars<10000 and m.Status==GRB.LOADED,'technical scope')
            require(all(m.getParamInfo(k)[2]==v for k,v in spec['params'].items()),'parameters')
            token=dict(index=j,task=task,grant=semantic_hash(grant),matrix=m.Fingerprint,
                       input=d.data.identity(),model=d.identity,parent=parent_sha,previous=previous)
            log=(RUN/f'{j:02}.log').relative_to(ROOT)
            require(not log.exists(),'log collision')
            m.Params.LogFile=log.as_posix()
            require(digest(RUN/'grant.json')==json.loads(anchor_path().read_text())['grant']
                    and not (RUN/'closed.json').exists() and digest(PROTOCOL)==grant['protocol'],'grant')
            charge(RUN,grant['order'],j,task,token)
            m.optimize()
            m.Params.LogFile=''
            result=finish(d,item,step,parent,data,token,log)
            out=RUN/f'{j:02}.ok'
            persist(out,result)
            previous=digest(out)
            if not fixed:
                parent=dict(record=result['record'],sha=result['sha'])
                parent_sha=result['sha']
            else:
                m.dispose()
            print(j,task,result['record'].get('value','INFEASIBLE'),flush=True)
        joint.model.dispose()
    require(j==45,'incomplete')


def anchor_path():
    return Path(git('rev-parse','--git-common-dir'))/SESSION


def main():
    grant,spec,fixtures=freeze()
    require(gp.gurobi.version()==(13,0,1) and psutil.virtual_memory().available>4*2**30,'environment')
    anchor=anchor_path()
    require(not RUN.exists() and not anchor.exists(),'session consumed')
    tests=subprocess.run([sys.executable,'-B','-m','pytest',*TESTS,'-q','-p','no:cacheprovider'],
                         capture_output=True)
    print(tests.stdout.decode(errors='replace'),flush=True)
    require(tests.returncode==0 and b'34 passed' in tests.stdout and b'skipped' not in tests.stdout,'tests')
    require(freeze()[0]==grant,'preflight drift')
    with gp.Env(empty=True) as env:
        env.setParam('LogToConsole',0)
        for k,v in spec['params'].items():
            env.setParam(k,v)
        env.start()
        RUN.mkdir(parents=True,exist_ok=False)
        (RUN/'tests.txt').write_bytes(tests.stdout+tests.stderr)
        grant['tests']=digest(RUN/'tests.txt')
        persist(RUN/'grant.json',grant)
        persist(anchor,dict(grant=digest(RUN/'grant.json'),directory=str(RUN)))
        start=time.time()
        try:
            execute(env,grant,spec,fixtures)
        except BaseException as e:
            persist(RUN/'failure.json',dict(error=repr(e)))
            raise
        finally:
            persist(RUN/'closed.json',dict(execution_authorized=False,started=start,ended=time.time(),
                    charged=len(list(RUN.glob('*.slot'))),accepted=len(list(RUN.glob('*.ok')))))


if __name__=='__main__':
    main()
