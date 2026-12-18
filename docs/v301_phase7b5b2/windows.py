"""Strengthen latest-start cuts with physical earliest starts under zero PRE."""
from collections import Counter
import csv
from screen import OUT, load
from panels import deadlines


def windows(i):
    deadlines(i)
    producer={s:a for a in i.activities.values() for s,_ in a.outputs}
    need=Counter()
    def visit(s,d,q):
        a=producer[s]
        t=d-a.lead
        earliest=max([0]+[visit(part,t,c*q) for part,c in a.inputs])
        for r,v in a.uses:
            need[r,earliest,t]+=q*v
        return earliest+a.lead
    for o in i.orders.values():
        visit(o.shipment,o.due,o.quantity)
    for r in sorted(i.post_nominal_caps):
        jobs=[(a,b,q) for (k,a,b),q in need.items() if k==r]
        for l in sorted({a for a,b,q in jobs}):
            for h in sorted({b for a,b,q in jobs if b>=l}):
                yield r,l,h,sum(q for a,b,q in jobs if a>=l and b<=h)


def strengthen(rows):
    prev=None
    for row in rows:
        name,w,status,*_=row
        if name!=prev:
            i=load(name.split('-R')[0],128).inst
            cuts=list(windows(i))
            prev=name
        caps=i.scenarios[w].post_caps
        cut=next(((r,l,h,q,sum(caps[r][l:h+1])) for r,l,h,q in cuts if q>sum(caps[r][l:h+1])),None)
        assert not cut or status not in ('UNIVERSAL','ZERO_ONLY')
        yield name,w,'ZERO_REJECT' if cut else status,*(cut or ('',)*5)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    with (OUT/'panels.csv').open() as f:
        rows=list(strengthen(list(csv.reader(f))[1:]))
    assert len(rows)==3840
    with (OUT/'windows.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('id scenario status resource earliest latest need available'.split())
        writer.writerows(rows)
    print(Counter((r[0][2],r[2]) for r in rows))
