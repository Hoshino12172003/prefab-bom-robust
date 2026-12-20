import sys,json,csv,collections,statistics
sys.path.insert(0,'docs/v301_phase7b7e')
import second as s
from fractions import Fraction
def num(x):return Fraction(*x['rational']) if isinstance(x,dict) else x
root=s.OUT
cfg=s.config()
assert cfg==json.loads((root/'manifest.json').read_text())
rows=list(csv.DictReader(open(root/'summary.csv')))
assert [(r['panel'],r['method']) for r in rows]==[(r['name'],a) for r in cfg['rows'] for a in r['order']]
stats=collections.Counter()
mat={}
for j,row in enumerate(cfg['rows'][:10]):
 d=s.load(j,row)
 ref=None
 for r in rows:
  if r['panel']!=row['name']:continue
  a=r['method']
  p=root/row['name']/a
  cap=cfg['rows'][j+10 if a in s.OFF else j]['caps'][a]
  v=s.review(d,p,cap,ref)
  ref=v['levels']
  assert all(str(x)==r[k] for k,x in v.items())
  assert json.loads((p/'verified.json').read_text())['events_sha256']==v['events_sha256']
  m=[]
  for l in open(p/'events.jsonl'):
   e=json.loads(l).get('event',{})
   if e.get('event')=='request':m.append(e['matrix']);fixed=e['task']['fixed']
   if e.get('event')=='response':
    stats[e['status']]+=1
    if e['status']==3:assert fixed is not None
    else:assert abs(num(e['objective'])-num(e['bound']))<1e-8 and max(map(num,e['residuals']))<=1e-8
   if e.get('event')=='lock':stats['locks']+=1
   if e.get('event')=='profile':stats['P<K<V']+=int(e['P']<e['K']<e['V'])
   if e.get('event')=='input' and a in s.OFF:assert e['method']==a
  assert len(m)==v['calls']
  mat[j,a]=m
 print(j,ref,mat[j,'BJ']==mat[j,'BM']==mat[j,'BS'],mat[j,'DJ']==mat[j,'DM'],flush=True)
print(stats)

