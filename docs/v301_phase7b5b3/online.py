"""Opt-in certificate preprocessing for frozen C-S-01. No optimizer here."""
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
import sys
import time

from prefab_v301 import lccg
from prefab_v301.adapter import require
from prefab_v301.benchmark_c import load
from prefab_v301.direct_preflight import normalized, semantic_hash
from prefab_v301.verification import joint_objectives

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v301_phase7b5b2'))
from screen import screen

METHODS = ('D','D+U','G','G+U','G+D+R+J','G+D+R+J+U')


def reduce_panel(data):
    i = data.inst
    require(__debug__ and data == load('C-S-01',len(i.scenarios)), 'unsupported input')
    plans = screen(i)
    bound = int(i.budget/min(a.pre_cost for a in i.activities.values() if a.pre_cost))
    slots = min(*i.node_caps.values(),*i.state_caps.values())
    safe = {w:p for w,p in plans.items() if bound+sum(p[0].values())<=slots}
    if len(safe)==len(i.scenarios):
        safe.pop(next(iter(i.scenarios)))
    keep = {w:s for w,s in i.scenarios.items() if w not in safe}
    return replace(data,inst=replace(i,scenarios=keep)),safe


def decode(items):
    return {tuple(k):v for k,v in items}


def expand(i,event,mapping,safe):
    prep = decode(event['prep'])
    plans = {w:tuple(map(decode,event['responses'][j])) for w,j in mapping.items()}
    plans.update(safe)
    scores,traces = joint_objectives(i,prep,plans)
    locks = event['locks']
    require(normalized(scores[:len(locks)])==locks,'full-panel lock mismatch')
    return {w:[v.on_time,v.backlog_vehicle_days] for w,v in traces.items()}


def requests(data,method,env,emit):
    require(method in METHODS,'method')
    if not method.endswith('+U'):
        return (yield from lccg.requests(data,method,env,emit))
    start = time.perf_counter()
    reduced,safe = reduce_panel(data)
    parent = inner = None
    mapping = {}
    def send(payload):
        nonlocal parent
        entry = normalized(dict(payload,parent=parent))
        parent = semantic_hash(entry)
        emit(dict(entry,digest=parent))
    send(dict(event='screen',identity=data.identity(),reduced=reduced.identity(),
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
    return (yield from lccg.requests(reduced,method[:-2],env,relay))
