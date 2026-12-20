"""Generate only identities. Frozen panels are never used to choose cuts or seeds."""
import json
from unittest.mock import patch
from candidate import HERE,ARMS,lccg,require
from prefab_v301 import benchmark_c as c


def panel(size,rep,multi):
    classes = {k:dict(v,seed_base=v['seed_base']+40000) for k,v in c.SPEC['classes'].items()}
    with patch.dict(c.SPEC,classes=classes,dataset='C-holdout-7D'):
        row = c.draw(size,rep)
        row['id'] = f'H7D-{size}-{rep:02}'
        base,_,_,_,load = c.network(row)
        scenes,_ = c.shocks(row,base,load)
        if multi:
            chosen = {'NR':scenes['NR']}
            for j in range(1,16):
                keys = tuple(f'W{j+h:03}' for h in (0,15,30))
                caps = {r:tuple(map(min,zip(*(scenes[w].post_caps[r] for w in keys))))
                        for r in base.post_nominal_caps}
                k = f'M{j:03}'
                chosen[k] = c.Scenario(k,c.fingerprint(caps),keys,caps)
            scenes = chosen
        base = c.replace(base,experiment_id=row['id']+('-multi' if multi else '-ordinary'))
        return c.compile_panel(base,scenes,16)


def manifest():
    rows = []
    def add(name,identity,tracks,r):
        h = len(rows)%len(ARMS)
        order = ARMS[h:]+ARMS[:h]
        caps = {a:3 if a.startswith('D') else 3*r*r+(3*r if a in ('BJ','BM') else 0)
                for a in order}
        rows.append(dict(name=name,input=identity,tracks=tracks,representatives=r,
                         order=list(order),caps=caps))
    for size in 'SML':
        for rep in (1,2,3):
            for multi in (False,True):
                data = panel(size,rep,multi)
                add(data.inst.experiment_id,data.identity(),16,len(set(lccg.representatives(data.inst).values())))
    frozen = json.loads((HERE.parent/'v301_phase7b5b7/subsets.json').read_text())['BASE']['Full']
    add('U14',frozen['identity'],len(frozen['mapping']),len(set(frozen['mapping'].values())))
    require(len({r['input'] for r in rows})==19,'duplicate')
    return dict(execution_authorized=False,panels=rows,methods=len(rows)*len(ARMS),
                call_ceiling=sum(sum(r['caps'].values()) for r in rows))


if __name__=='__main__':
    path = HERE/'panels.json'
    payload = manifest()
    if path.exists():
        require(json.loads(path.read_text())==payload,'manifest drift')
    else:
        with path.open('x',newline='\n') as f:
            json.dump(payload,f,indent=2)
    print(payload['methods'],payload['call_ceiling'])
