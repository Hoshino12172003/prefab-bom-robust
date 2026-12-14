"""Offline cumulative-flow checks. Run with python -B; no solver imports required."""
import csv
import hashlib
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'v301_phase6b3'
sys.path[:0] = [str(HERE.parents[1] / 'src'), str(HERE.parent / 'v301_phase6a5')]
import periodic

if not __debug__:
    raise RuntimeError('Assertions required')


def save(name, header, rows):
    with (HERE / name).open('w', newline='', encoding='utf8') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(rows)


def calendars():
    b = periodic.build()[1]
    due, lots = Counter(), Counter()
    for o in b.orders.values():
        if ('zp7', 'BEV') in dict(o.required_inputs):
            due[o.due] += o.quantity
    for l in b.opening_lots + b.history:
        lots[l.day, l.state] += l.quantity
    assert sum(due.values()) == 9009 and max(due) == 41
    raw = 'battery-supplier_prod'
    mid = 'battery-supplier_inv'
    result, rows = {}, []
    for w, scenario in b.scenarios.items():
        c = scenario.post_caps
        u = 'battery-supplier_trans'
        buy, ship = c['BUY@'+u], c[u+'->'+raw]
        make, send = c[raw+'->'+mid], c[mid+'->zp7']
        ar = ai = af = demand = 0
        cal = []
        for t in range(65):
            parts = [Fraction(lots[t, (raw, 'componment_battery'+str(j))], a)
                     for j, a in enumerate((10, 6, 4), 1)]
            assert len(set(parts)) == 1 and parts[0].denominator == 1
            ar += int(parts[0]) + (min(buy[t-20], ship[t-20])//20 if t >= 20 else 0)
            ai += lots[t, (mid, 'BEV')]
            af += lots[t, ('zp7', 'BEV')]
            demand += due[t]
            assert c['zp7->zp8'][t] == 2000
            slots = due[t] if t < 42 else 2000
            cal.append((ar, ai, af, make[t], send[t], demand, slots))
            rows.append((w, t, *cal[-1]))
        assert cal[0][1] + 51 <= cal[0][4] and cal[0][2] >= cal[0][5]
        result[w] = cal
    save('calendar.csv', 'risk day cum_R cum_I cum_F make ship cum_due slots', rows)
    return result


def frontier(x, cal):
    r, i, f = x
    made = sent = done = miss = bd = 0
    for t, (a, b, c, p, h, d, slots) in enumerate(cal):
        supply = c + f + sent
        done = min(d, supply, done + slots)
        if t < 42:
            miss = max(miss, d - supply)
        bd += d - done
        if t < 64:
            sent = min(i + b + made, sent + h)
            made = min(r + a, made + p)
    return 84000 - miss, bd, d - done


def automotive():
    file = OLD / 'vectors.csv'
    assert hashlib.sha256(file.read_bytes()).hexdigest() == '90c485f2f113dc6a9aa10a4b1e7f646438b745098305c793be7710a9e5949967'
    cal = calendars()
    values, cost = {}, {}
    with file.open() as inp:
        for row in csv.DictReader(inp):
            x = tuple(int(row[j]) for j in 'RIF')
            assert x not in values and min(x) >= 0 and sum(x) <= 51
            cost[x] = int(row['ticks'])
            values[x] = {w: frontier(x, days) for w, days in cal.items()}
            for w, y in values[x].items():
                assert y == tuple(int(row[w+'_'+j]) for j in ('OTD','BD','end')), (x,w,y)
    assert len(values) == 24804 and len(cal) == 7
    cr, ci, cf = (cost[t] for t in ((1,0,0),(0,1,0),(0,0,1)))
    assert 0 < cr < ci < cf
    for (r,i,f),v in values.items():
        assert cost[r,i,f] == cr*r+ci*i+cf*f
        assert min(y[0] for w,y in v.items() if not w.startswith('T')) == 82993+r+i+f
        assert max(y[1] for w,y in v.items() if not w.startswith('T')) == 19815-34*(i+f)
    swaps = Counter()
    for (r,i,f), v in values.items():
        for label, ok, y in [('IF',i,(r,i-1,f+1)), ('RI',r,(r-1,i+1,f))]:
            if ok:
                for w, (o,d,_) in v.items():
                    a,b,_ = values[y][w]
                    swaps[label,w,a-o,b-d] += 1
                    assert (a-o,b-d) == ((1,-34) if label=='RI' and w=='P_HIGH' else (0,0))
    save('moves.csv','move risk OTD_change BD_change pairs', [(*k,v) for k,v in sorted(swaps.items())])
    with (OLD/'domains.csv').open() as inp:
        ref = {(r['panel'].split('-')[0],r['budget_id'],r['domain']):r for r in csv.DictReader(inp)}
    budgets = {r['budget_id']:Fraction(r['budget'])*25798200000 for r in ref.values()}
    assert len(budgets)==12
    reports, edges = [], []
    for panel in ('S','P','T','SP','ST','PT','ALL'):
        ws = sorted(w for w in cal if panel=='ALL' or w=='NR' or w[0] in panel)
        scores, masks = {}, {}
        for x,v in values.items():
            o = min(v[w][0] for w in ws)
            d = max(v[w][1] for w in ws)
            scores[x] = (-o,d,cost[x])
            masks[x] = tuple('+'.join(w for w in ws if v[w][j]==z) for j,z in enumerate((o,d)))
        for j in (0,1):
            for k in range(3):
                counts = Counter()
                for x, pair in masks.items():
                    if sum(x)<51:
                        y = tuple(n+int(h==k) for h,n in enumerate(x))
                        old,new = pair[j],masks[y][j]
                        counts['same' if old==new else 'tie_change' if set(old.split('+')) & set(new.split('+')) else 'switch'] += 1
                edges.append((panel,('OTD','BD')[j],'RIF'[k],*(counts[key] for key in ('same','tie_change','switch'))))
        for bid,budget in budgets.items():
            for j,dom in enumerate(('Raw','Intermediate','Finished','Open','Strict')):
                pool = [x for x in scores if cost[x]<=budget and
                        (sum(x)==x[j] if j<3 else j==3 or sum(z>0 for z in x)>=2)]
                key = panel,bid,dom
                if key in ref:
                    assert len(pool)==int(ref[key]['feasible'])
                if not pool:
                    reports.append((*key,'INFEASIBLE','','','','','',''))
                for level in (1,2,3):
                    if not pool:
                        break
                    z = min(scores[x][:level] for x in pool)
                    pool = [x for x in pool if scores[x][:level]==z]
                    if panel=='SP' and dom=='Open' and level==3:
                        n = min(51,int(budget//cr))
                        m = min(n,int((budget-n*cr)//(ci-cr)))
                        assert pool==[(n-m,m,0)]
                    if key in ref:
                        t = ref[key]
                        assert len(pool)==int(t[f'L{level}_count'])
                        assert z==(-int(t['OTD']),int(t['BD']),Fraction(t['spend'])*25798200000)[:level]
                    reports.append((*key,level,len(pool),str(min(pool)),str(z),
                                    '|'.join(sorted(set(masks[x][0] for x in pool))),
                                    '|'.join(sorted(set(masks[x][1] for x in pool))),str(budget)))
    save('panels.csv','panel budget domain level count example minusOTD_BD_ticks_prefix OTD_sets BD_sets budget_ticks',reports)
    save('edges.csv','panel objective added same tie_change switch',edges)
    print('vectors',len(values),'day0',cal['NR'][0],'edges changed',sum(a[-2]+a[-1] for a in edges))


if __name__=='__main__':
    automotive()
