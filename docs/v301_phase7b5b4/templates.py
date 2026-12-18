"""Counterfactual simple calendar templates. No solver."""
from collections import Counter
from pathlib import Path
import csv,json
from prefab_v301.benchmark_c import DATA, load, network
from prefab_v301.adapter import InputError
from prefab_v301.verification import replay

out=Path(__file__).resolve().parent
with (out.parent/'v301_phase7b5b2/windows.csv').open() as f:
    universal={(r['id'],r['scenario']) for r in csv.DictReader(f) if r['status']=='UNIVERSAL'}
rows=[]
for path in sorted(DATA.glob('C-*.json')):
    i=load(path.stem,128).inst
    row=json.loads(path.read_text())['draw']
    _,starts,sends,_,_=network(row)
    first={k:min(t for t,a in starts if a==k) for _,k in starts}
    seen=set()
    for mode in ('normal','later','slack'):
        schedule=Counter()
        for (t,k),q in starts.items():
            a=i.activities[k]
            shift=False
            if not a.order_id:
                j=int(a.uses[0][0][1:].split('.')[0])
                branch=row['branches'][j]
                slack=sum(branch.values())-branch['common']<len(i.pre_days)
                shift=(mode=='later' and t>first[k]) or (mode=='slack' and slack)
            schedule[t-int(shift),k]+=q
        try:
            tr=replay(i,'POST',schedule,sends,scenario='NR',protection={})
        except InputError:
            assert mode!='normal'
            rows.append([path.stem,mode,0,len(seen),sum(name==i.experiment_id for name,w in universal)])
            continue
        assert not tr.backlog_vehicle_days and not tr.terminal_unfilled
        assert sum(schedule.values())+int(i.budget/min(a.pre_cost for a in i.activities.values() if a.pre_cost))<=min(*i.state_caps.values(),*i.node_caps.values())
        use=Counter()
        for (t,k),q in schedule.items():
            for r,v in i.activities[k].uses:
                use[t,r]+=q*v
        ok={w for w,s in i.scenarios.items() if all(q<=s.post_caps[r][t] for (t,r),q in use.items())}
        seen.update(ok)
        rows.append([path.stem,mode,len(ok),len(seen),sum(name==i.experiment_id for name,w in universal)])
    assert all((i.experiment_id,w) in universal for w in seen)
with (out/'templates.csv').open('w',newline='') as f:
    csv.writer(f).writerows([['network','template','alone','union','U'],*rows])
for mode in ('normal','later','slack'):
    print(mode,[sum(r[j] for r in rows if r[1]==mode) for j in (2,3,4)])
