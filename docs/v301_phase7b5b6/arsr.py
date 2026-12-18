"""Exact screening for the frozen C-v1 family. No solver calls."""
from collections import Counter
from dataclasses import replace
from pathlib import Path
import csv,json,sys
from prefab_v301.adapter import require,InputError
from prefab_v301.benchmark_c import DATA,load
from prefab_v301.verification import replay

OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parents[0]/'v301_phase7b5b5'))
from general import screen,margins


def facts(name,i):
    b=json.loads((DATA/(name+'.json')).read_text())['draw']['branches']
    depth=len(i.pre_days)
    first=sum(o.quantity for o in i.orders.values() if o.due==depth)
    anchors={}
    delays={}
    for w,s in i.scenarios.items():
        for j,v in enumerate(b):
            if v['upstream']+v['stages']+v['downstream']!=depth:
                continue
            units=v['common']+1  # only the first stage needs day-zero inputs
            for r in ('S'+str(j),'I'+str(j)):
                cap=s.post_caps[r][0]
                loss=first-(cap+int(i.budget))//units
                if loss>0:
                    anchors[w]=(loss,r,cap,units)
                delays[w]=max(delays.get(w,0),first-cap//units)
            for h in range(v['stages']):
                cap=s.post_caps[f'P{j}.{h}'][v['upstream']+h]
                delays[w]=max(delays[w],first-cap)
            delays[w]=max(delays[w],first-s.post_caps[f'T{j}'][depth-v['downstream']])
    return anchors,delays


def delayed(i,n):
    prod={s:a for a in i.activities.values() for s,_ in a.outputs}
    x,y=Counter(),Counter()
    def emit(s,t,q):
        a=prod[s]
        t-=a.lead
        x[t,a.id]+=q
        for part,c in a.inputs:
            emit(part,t,q*c)
    for o in sorted(i.orders.values(),key=lambda o:o.id):
        late=min(n,o.quantity) if o.due==len(i.pre_days) else 0
        n-=late
        for d,q in [(o.due,o.quantity-late),(o.due+1,late)]:
            if q:
                emit(o.shipment,d,q)
                y[d,o.id]=q
    return x,y


def classify(name,i,full,cache):
    anchors,delays=facts(name,i)
    anchor=max(anchors,key=lambda w:anchors[w][0],default=None)
    h=anchors[anchor][0] if anchor else 0
    total=sum(o.quantity for o in i.orders.values())
    safe={w:p for w,p in full.items() if w in i.scenarios}
    require(anchor not in safe,'anchor contradiction')
    partial={}
    for w,d in delays.items():
        if w in safe or w==anchor or not 0<d<=h:
            continue
        if w not in cache:
            pair=delayed(i,d)
            try:
                tr=replay(i,'POST',*pair,scenario=w,protection={})
            except InputError:
                cache[w]=None
                continue
            require((tr.on_time,tr.backlog_vehicle_days)==(total-d,d),'target')
            cap=max(v[-1] for v in margins(i,*pair))
            require(cap<=min(*i.node_caps.values(),*i.state_caps.values()),'capacity')
            cache[w]=pair,cap
        if cache[w]:
            safe[w],cap=cache[w]
            partial[w]=(total-d,d,cap)
    if len(safe)==len(i.scenarios):
        safe.pop(next(iter(i.scenarios)))
    return safe,partial,anchor,anchors.get(anchor,(0,None,None,None))


def prepare(name,i):
    plans=screen(i)
    slots=min(*i.state_caps.values(),*i.node_caps.values())
    require(all(sum(x.values())+int(i.budget)<=slots for x,y in plans.values()),'slots')
    return plans


def reduce_panel(data):
    name=data.inst.experiment_id.split('-R')[0]
    i=data.inst
    require(__debug__ and data==load(name,len(i.scenarios)),'C-v1 only')
    safe,partial,anchor,info=classify(name,i,prepare(name,i),{})
    return replace(data,inst=replace(i,scenarios={w:s for w,s in i.scenarios.items() if w not in safe})),safe,dict(anchor=anchor,bound=info,partial=partial)


def audit():
    with (OUT/'panels.csv').open('w',newline='') as f,(OUT/'partial.csv').open('w',newline='') as g:
        a,b=csv.writer(f),csv.writer(g)
        a.writerow('panel full_removed partial_removed keep anchor loss resource cap units'.split())
        b.writerow('panel scenario OTD BD sufficient_slots'.split())
        for file in sorted(DATA.glob('C-*.json'),reverse=True):
            name=file.stem
            base=load(name,128).inst
            full=prepare(name,base)
            cache={}
            for n in (16,32,64,128):
                i=load(name,n).inst
                require(all(base.scenarios[w]==s for w,s in i.scenarios.items()),'prefix')
                safe,p,w,info=classify(name,i,full,cache)
                a.writerow([i.experiment_id,len(safe)-len(p),len(p),n-len(safe),w,*info])
                for k,t in p.items():
                    b.writerow([i.experiment_id,k,*t])
            f.flush()
            print(name,len(p))


if __name__=='__main__':
    require(__debug__,'assertions required')
    audit()
