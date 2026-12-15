"""Exact pre-presolve counts and cumulative physical certificates, no solve."""
import csv
import json
from collections import Counter
from functools import lru_cache
from itertools import accumulate
from .risk7b1 import ROOT, OUT, periodic, catalog, reduce_panel, scenario
from prefab_v301.verification import replay

DEST = ROOT/'docs/v301_phase7b1b'


def read(name):
    with (OUT/name).open() as f:
        return list(csv.DictReader(f))


def write(name, fields, rows):
    with (DEST/name).open('w',newline='',encoding='utf8') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(fields.split())
        w.writerows(rows)


def blocks():
    native = json.loads((DEST/'native.json').read_text())
    def block(label):
        return [{k.split('/')[1]:v for k,v in native[field].items()
                 if k.startswith(label+'/')} for field in ('cols','rows','nnz')]
    assert block('NR') == block('R14_0_STOP')
    shared,post = ([sum(f.values()) for f in block(label)] for label in ('PRE','NR'))
    old = json.loads((ROOT/'docs/v301_phase6b0/build.json').read_text())
    for n,expected in [(2,native['totals']),(7,[old[k] for k in ('vars','rows','nnz')])]:
        assert [a+n*b for a,b in zip(shared,post)] == expected
    return shared,post


def cuts(b):
    # Unique source BOM. Credit all embedded upstream work, even if not yet usable.
    prod = {a.outputs[0][0]:a for a in b.activities.values()}
    assert len(prod)==len(b.activities) and all(a.outputs==((s,1),) for s,a in prod.items())
    @lru_cache(None)
    def recipe(s):
        a = prod[s]
        c = Counter(dict(a.uses))
        for part,q in a.inputs:
            for r,n in recipe(part).items():
                c[r] += n*q
        return c
    days = b.post_days
    lead = {x['resource']:int(x['min_to_car']) for x in read('sources.csv')}
    result = {}
    for r in b.post_nominal_caps:
        demand,initial = Counter(),Counter()
        units = set()
        for o in b.orders.values():
            v = recipe(o.shipment)[r]
            demand[o.due] += v*o.quantity
            units.add(v)
        for l in b.opening_lots+b.history:
            initial[l.day] += recipe(l.state)[r]*l.quantity
        assert max(units)>0
        protected = any(recipe(s)[r] for s in b.terminal.allowed)
        required = tuple(accumulate(demand[t]-initial[t] for t in days))
        result[r] = required,max(units),lead[r],protected
    return result


def bounds(certs,caps,allow_pre):
    shortages = [0]*65
    for r,(need,q,lead,protected) in certs.items():
        if allow_pre and protected:
            continue
        sent = 0
        for t,v in enumerate(need):
            if t>=lead:
                sent += caps[r][t-lead]
            shortages[t] = max(shortages[t],(v-sent+q-1)//q)
    return max(shortages),sum(shortages)


def main():
    _,b,_,starts,deliveries,loads = periodic.build()
    tr = replay(b,'POST',starts,deliveries,scenario='NR',protection={})
    assert tr.on_time==84000 and not tr.backlog_vehicle_days and b.plan_mode=='UPPER'
    shared,post = blocks()
    sources,events,panels,losses = catalog(b)
    panels['Network'] = [w for w in panels['XL'] if w=='NR' or 'zp7->zp8' not in sources[events[w][0]]]
    panels['System'] = panels['XL']
    old = {(x['panel'],x['id']):x for x in read('panels.csv')}
    certs = cuts(b)
    metrics = {}
    for w,loss in losses.items():
        s = scenario(b,w,loss)
        blocked = sum(loads[t,r]>s.post_caps[r][t] for r,t in loss)
        zero = bounds(certs,s.post_caps,False)
        any_pre = bounds(certs,s.post_caps,True)
        assert all(x>=y for x,y in zip(zero,any_pre))
        assert blocked or zero==(0,0)
        metrics[w] = (blocked,*zero,*any_pre,s.rhs_sha256)
    rows,detail,summary = [],[],[]
    for panel,ids in panels.items():
        alias,proof,keep = reduce_panel(ids,losses)
        for w in ids:
            p = proof.get(alias[w],alias[w])
            if (panel,w) in old:
                x = old[panel,w]
                assert (alias[w],p,metrics[w][-1])==(x['representative'],x['retained_harder'],x['rhs_sha256'])
            assert all(losses[p].get(key,0)>=q for key,q in losses[w].items())
            detail.append((panel,w,alias[w],p,*metrics[w]))
        for mode,ws in [('raw',ids),('unique',list(dict.fromkeys(alias.values()))),('frontier',keep)]:
            n = len(ws)
            v,m,z = [a+n*j for a,j in zip(shared,post)]
            rows.append((panel,mode,n,v,0,m,z,m+1,z+1,m+2,z+2))
            summary.append((panel,mode,n,sum(not metrics[w][0] for w in ws),
                            sum(metrics[w][1]>0 for w in ws),sum(metrics[w][3]>0 for w in ws),
                            max(metrics[w][1] for w in ws),max(metrics[w][3] for w in ws),
                            max(metrics[w][4] for w in ws)))
    write('exact.csv','panel mode scenarios integer continuous rows_L1 nnz_L1 rows_L2 nnz_L2 rows_L3 nnz_L3',rows)
    write('exposure.csv','panel mode n NR_witness_valid positive_short_lb_at_zero_PRE positive_short_lb_any_PRE max_short_zero_lb max_short_any_pre_lb max_BD_any_pre_lb',summary)
    write('audit.csv','panel id representative harder violated_slots zero_short_lb zero_BD_lb any_pre_short_lb any_pre_BD_lb rhs',detail)
    print(shared,post)


if __name__=='__main__':
    main()
