import sys,time
from arsr import OUT,reduce_panel
from prefab_v301 import lccg
from prefab_v301.adapter import require
from prefab_v301.direct_preflight import normalized,semantic_hash
sys.path.insert(0,str(OUT.parent/'v301_phase7b5b3'))
from online import expand


def requests(data,method,env,emit):
    require(method in ('D+ARSR','G+ARSR','G+D+R+J+ARSR'),'method')
    start = time.perf_counter()
    reduced,safe,proof = reduce_panel(data)
    parent = inner = None
    mapping = {}
    def send(payload):
        nonlocal parent
        entry = normalized(dict(payload,parent=parent))
        parent = semantic_hash(entry)
        emit(dict(entry,digest=parent))
    send(dict(event='screen',proof=proof,identity=data.identity(),reduced=reduced.identity(),
              seconds=time.perf_counter()-start,
              witnesses={w:[sorted(x.items()),sorted(y.items())] for w,(x,y) in safe.items()}))
    def relay(e):
        nonlocal inner
        body = {k:v for k,v in e.items() if k!='digest'}
        require(body['parent']==inner and semantic_hash(body)==e['digest'],'inner chain')
        inner = e['digest']
        body['inner_digest'] = inner
        if e['event']=='input':
            mapping.update(e['representatives'])
        if e['event']=='lock':
            body['traces'] = expand(data.inst,e,mapping,safe)
        send(body)
    return (yield from lccg.requests(reduced,method.removesuffix('+ARSR'),env,relay))
