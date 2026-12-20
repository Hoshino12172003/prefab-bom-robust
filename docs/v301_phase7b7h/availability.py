"""7H local candidate. No solver dispatch here."""
import importlib.util
from dataclasses import replace
from math import lcm
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/('v301_phase7b7'+s)) for s in ('d','g','e')]
import candidate
from panels import panel, c
from pooled import compile_bound
from candidate import Cut, require, replay, lccg

ARMS = ('D','DA','B','BScreen','BA')


def holdout(size,multi):
    classes = {k:dict(v,seed_base=v['seed_base']+37001) for k,v in c.SPEC['classes'].items()}
    with patch.dict(c.SPEC,classes=classes):
        data = panel(size,1,multi)
    i = data.inst
    return replace(data,inst=replace(i,experiment_id=i.experiment_id.replace('H7D','H7H')))


def integer_row(w,line):
    typ,days,rhs,coeff = line
    scale = lcm(rhs.denominator,*(v.denominator for v in coeff.values()))
    return Cut((w,typ,tuple(days)),-scale if typ=='OTD' else 0,
               scale if typ=='BD' else 0,
               tuple((s,int(v*scale)) for s,v in coeff.items()),int(rhs*scale))


def progress(data,arm,log):
    i = data.inst
    require(__debug__ and arm in ARMS and i.case=='B' and i.experiment_id.startswith('H7H-'),'7H synthetic only')
    core = candidate.progress(data,arm[0],log)
    if arm in ('B','D'):
        return (yield from core)
    evaluate,linear = compile_bound(i)
    Q = sum(o.quantity for o in i.orders.values())
    extra = {}

    def add(w,x,z,b,origin):
        line = linear(w,x,z,b)
        if line:
            row = integer_row(w,line)
            require(row.violation(z,b,x)>0,'separation')
            key = row.z,row.b,row.stock,row.rhs
            if key not in extra:
                extra[key] = row
                log(dict(event='added',origin=origin,row=row))

    if arm in ('DA','BA'):
        for w,j in lccg.representatives(i).items():
            if w==j:
                add(w,{},Q,Q*len(i.post_days),'static')
                add(w,{},0,0,'static')
    task = next(core)
    while True:
        if task.fixed is None:
            result = yield replace(task,cuts=task.cuts+tuple(extra.values()))
        else:
            require(not task.cuts and len(task.tracks)==1,'oracle')
            w, = task.tracks
            x = replay(i,'PRE',dict(task.fixed),{}).terminal
            z,b = task.target
            upper,lower,*_ = evaluate(w,x)
            if upper<z or lower>b:
                log(dict(event='availability_reject',track=w,target=task.target,
                         fixed=task.fixed,upper=upper,lower=lower))
                if arm=='BA':
                    add(w,x,z,b,'dynamic')
                # Frozen adaptive controller adds this track, never a fake solver response.
                result = None,None
            else:
                result = yield task
        try:
            task = core.send(result)
        except StopIteration as end:
            return end.value


# Private copy of the frozen native adapter. Other methods keep their own controller.
spec = importlib.util.spec_from_file_location('native7h',candidate.__file__)
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)
native.progress = progress
requests = native.requests

