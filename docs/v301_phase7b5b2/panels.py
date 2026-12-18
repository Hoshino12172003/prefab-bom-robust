"""Independent deadline cuts and policy-uniform storage certificate."""
import csv
from collections import Counter
from screen import DATA, OUT, load, screen


def deadlines(i):
    producer = {s:a for a in i.activities.values() for s,q in a.outputs}
    assert len(producer)==len(i.activities) and not i.opening_lots and not i.history
    need = Counter()
    def expand(s,d,q):
        a=producer[s]
        assert a.outputs==((s,1),)
        t=d-a.lead
        assert t>=0
        for r,v in a.uses:
            need[r,t]+=v*q
        for part,c in a.inputs:
            expand(part,t,c*q)
    for o in i.orders.values():
        expand(o.shipment,o.due,o.quantity)
    return [(r,t,sum(v for (k,u),v in need.items() if k==r and u<=t))
            for r,t in sorted(need)]


def audit(i):
    cuts=deadlines(i)
    plans=screen(i)
    bound=int(i.budget/min(a.pre_cost for a in i.activities.values() if a.pre_cost))
    slots=min(*i.state_caps.values(),*i.node_caps.values())
    assert i.plan_mode=='NONE' and all(v>=0 for v in i.holding.values())
    for w,s in i.scenarios.items():
        cut=next(((r,t,q,sum(s.post_caps[r][:t+1])) for r,t,q in cuts
                  if q>sum(s.post_caps[r][:t+1])),None)
        if w in plans:
            assert cut is None
            slack=slots-bound-sum(plans[w][0].values())
            label='UNIVERSAL' if slack>=0 else 'ZERO_ONLY'
        else:
            slack=''
            label='ZERO_REJECT' if cut else 'UNKNOWN'
        yield i.experiment_id,w,label,slack,*(cut or ('',)*4)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    with (OUT/'panels.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('id scenario status storage_margin resource day need available'.split())
        for path in sorted(DATA.glob('C-*.json'),reverse=True):
            rows=list(audit(load(path.stem,128).inst))
            writer.writerows(rows)
            f.flush()
            print(path.stem,Counter(r[2] for r in rows))
