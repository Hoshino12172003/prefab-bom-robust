"""Read the debited first master once. No repeated optimization."""
import json
from pathlib import Path
from hashlib import sha256
from prefab_v301.adapter import require
from prefab_v301.direct_check import matrix
from prefab_v301.direct_preflight import normalized,semantic_hash
from prefab_v301.lccg import verify_vector
from review import num


def first(pool,q,root):
    folder=Path('../v301-7b6-local/C-S-02-R128/no_bounds')
    raw=(folder/'events.jsonl').read_bytes()
    require(sha256(raw).hexdigest()=='fa1462fcf19ccac3488805fecfa10138b6096af238f376f15d154fee51660ba5','source')
    screen,inp,req,debit,status,resp,stop,end=map(json.loads,raw.splitlines())
    parent=None
    for row in (screen,inp,req,resp,stop):
        e=row['event']
        digest=e.pop('digest')
        require(e['parent']==parent and semantic_hash(e)==digest,'chain')
        parent=digest
        e['digest']=digest
    r=req['event']
    e=resp['event']
    d=pool.get(q)
    ref=matrix(d)
    require(screen['event']['root']==root and inp['event']['identity']==pool.root and
            r['task']==normalized(q) and r['matrix']==ref[3] and r['input']==d.identity,'request')
    require(end['calls']==debit['debit']==1 and debit['request']==r['digest'] and
            status['status']==e['status']==2 and e['gap']==0,'debit/status')
    log=(folder/'0001.log').read_text()
    require(status['fingerprint']==e['fingerprint']==d.model.Fingerprint and
            f"0x{e['fingerprint']&0xffffffff:08x}" in log and 'Optimal solution found' in log,'log')
    return verify_vector(d,ref,q,e['values'],num(e['objective']),num(e['bound'])),e['digest']
