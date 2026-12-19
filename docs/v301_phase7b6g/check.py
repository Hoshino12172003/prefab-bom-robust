"""Offline audit. Run from repository root."""
import csv,json
from hashlib import sha256
from fractions import Fraction
from bounds import derive,full,Path,ROOT
from run_full import decode,joint_objectives
from prefab_v301.verification import replay
from prefab_v301.direct_preflight import normalized
from prefab_v301.bom_cuts import Resources

if not __debug__:
    raise RuntimeError('assertions required')
data=full()
rows,grid,days,path=derive(data)
i=data.inst
old=Resources(i)
out=Path(__file__).parent
base=ROOT.parent/'v301-7b6f1-u14-full'
assert json.loads((base/'manifest.json').read_text())['input']==data.identity()
def write(name,header,records):
    with (out/name).open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(records)

write('grid.csv','R T1 OEM OTD_cap area joint_at_global_ceiling',grid)
write('prefix.csv','day due reachable_relaxed shortage uplift',
      [(t,*v,max(x[2] for x in path[:t+1])-v[2] if t in days else 0) for t,v in enumerate(path)])
assert len(grid)==50 and days==[7,10]
assert min(v[4] for v in grid)==33261
assert min(v[-1] for v in grid)==33280
assert min(v[0]+v[-1] for v in grid)==33304
assert rows[0].violation(26449,854000,{})==384
assert rows[2].violation(26065,33261,{})==19
assert rows[2].violation(26064,33278,{})==0
assert rows[3].violation(26065,33280,{k:q for k,q in rows[3].stock[:3]})==21
results=[]
for l in (base/'summary.jsonl').read_text().splitlines():
    r=json.loads(l)
    method=r['method']
    raw=(base/method/'events.jsonl').read_bytes()
    assert sha256(raw).hexdigest()==r['events_sha256']
    for line in raw.splitlines():
        e=json.loads(line).get('event',{})
        if e.get('event')=='request':
            q=e['task']
        if e.get('event')=='response' and q['fixed'] is not None:
            s=replay(i,'PRE',decode(q['fixed']),{}).terminal
            z,b=q['target']
            if e['status']==3:
                w,=q['tracks']
                assert w=='P_HIGH' and not any(old.first(w,z,b,s,joint=j) for j in (True,False))
                print('excluded',method,w,z,rows[0].violation(z,b,s))
                assert rows[0].violation(z,b,s)>0
        if e.get('event')!='lock':
            continue
        prep=decode(e['prep'])
        s=replay(i,'PRE',prep,{}).terminal
        scores,_=joint_objectives(i,prep,{w:tuple(map(decode,e['responses'][j])) for w,j in e['full_mapping'].items()})
        z,b,c=scores
        assert normalized(scores[:len(e['locks'])])==e['locks']
        margins=[-row.violation(z,b,s) for row in rows]
        assert min(margins)>=0
        if len(e['locks'])==3:
            assert c==24*(Fraction(11,200)+Fraction(2,73000)) and margins==[0,19,0,0]
        results.append([method,len(e['locks']),z,b,str(c),*margins])
        print(results[-1],flush=True)
assert len(results)==len({tuple(v[:2]) for v in results})==12
write('replay.csv','method layer OTD BD cost reach_slack area_slack joint_slack stock_slack',results)
