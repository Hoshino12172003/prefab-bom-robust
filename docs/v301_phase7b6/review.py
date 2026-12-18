import sys,json,hashlib
from pathlib import Path
from collections import Counter
from arsr import load,reduce_panel
from prefab_v301.verification import joint_objectives
from prefab_v301.direct_preflight import semantic_hash,normalized
from prefab_v301.adapter import require

def decode(rows):
    return {tuple(k):v for k,v in rows}

def num(x):
    return x if isinstance(x,int) else x['rational'][0]/x['rational'][1]

def verify(n):
    name,r=n.rsplit('-R',1)
    data=load(name,int(r))
    reduced,safe,_=reduce_panel(data)
    root=Path('../v301-7b6-local')/data.inst.experiment_id
    config=json.loads((root/'manifest.json').read_text())
    require(config['instance']['input_sha256']==data.identity() and config['reduced']==reduced.identity(),'input')
    ref=None
    result={}
    for method in config['order']:
        dest=root/('no_bounds_part2' if n=='C-S-02-R128' and method=='no_bounds' else method)
        summary=json.loads((dest/'result.json').read_text())
        if summary['status']!='CERTIFIED':
            require(summary['status'] in ('MEM_LIMIT','TIME_LIMIT','METHOD_LIMIT'),'unknown')
            result[method]=summary
            continue
        keys=Counter()
        prev=None
        state='idle'
        locks=[]
        for line in (dest/'events.jsonl').read_text().splitlines():
            row=json.loads(line)
            if 'debit' in row:
                keys['calls']+=1
                require(state=='requested' and row['debit']==keys['calls'] and row['request']==prev,'debit')
                state='called'
            elif 'status' in row and 'closed' not in row:
                require(state=='called','status')
                status=row['status']
                fp=row['fingerprint']
                state='returned'
            elif 'event' in row:
                e=row['event']
                h=e.pop('digest')
                require(e['parent']==prev and semantic_hash(e)==h,'chain')
                prev=h
                kind=e['event']
                if kind=='input':
                    mapping=e['representatives']
                if kind=='request':
                    require(state=='idle' and e['task']['locks']==locks,'task')
                    oracle=e['task']['fixed'] is not None
                    keys['oracle']+=int(oracle)
                    state='requested'
                if kind=='reuse':
                    keys['reuse']+=1
                if kind=='response':
                    log=(dest/f"{keys['calls']:04}.log").read_text()
                    require(state=='returned' and status==e['status'] and fp==e['fingerprint']
                            and f'0x{fp&0xffffffff:08x}' in log,'native')
                    if status==2:
                        require(e['gap']==0 and abs(num(e['objective'])-num(e['bound']))<=1e-8
                                and 'Optimal solution found' in log,'bound')
                        keys['optimal']+=1
                    else:
                        require(status==3 and oracle and 'Model is infeasible' in log,'status')
                        keys['infeasible']+=1
                    state='idle'
                if kind=='lock':
                    plans={w:tuple(map(decode,e['responses'][j])) for w,j in mapping.items()}
                    plans.update(safe)
                    scores,tr=joint_objectives(data.inst,decode(e['prep']),plans)
                    require(e['locks']==normalized(scores[:len(locks)+1]) and e['locks'][:-1]==locks,'objectives')
                    require(e['traces']=={w:[v.on_time,v.backlog_vehicle_days] for w,v in tr.items()},'trace')
                    locks=e['locks']
        require(state=='idle' and len(locks)==3 and row['closed'] and row['status']=='CERTIFIED'
                and row['calls']==keys['calls']<=config['limits'][method] and row['levels']==locks,'end')
        require(ref is None or ref==locks,'arm mismatch')
        ref=locks
        result[method]=dict(keys,levels=locks,end_hash=prev)
    print(result)
    with (root/'verified.json').open('x') as f:
        json.dump(result,f,indent=2)

if __name__=='__main__':
    verify(sys.argv[1])
