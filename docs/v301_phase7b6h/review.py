"""Post-run audit with no solver dispatch."""
import csv
from fractions import Fraction
from ablate import (OUT, LIMIT, fair, sha256, json, require, semantic_hash,
                    full, replay_lock, derive, normalized)

def audit():
    data=full()
    meta=json.loads((OUT/'manifest.json').read_text())
    require(meta['input']==data.identity() and meta['rows']==normalized(derive(data)[0]),'input')
    results={}
    records=[]
    for root in (fair.OUT,OUT):
        for line in (root/'summary.jsonl').read_text().splitlines():
            r=json.loads(line)
            arm=r['method']
            if root==fair.OUT and arm not in ('BOM','D3'):
                continue
            folder=root/arm
            raw=(folder/'events.jsonl').read_bytes()
            require(sha256(raw).hexdigest()==r['events_sha256'],'ledger')
            parent=None
            calls=0
            locks=[]
            timing=[0.,0.,0.]
            for line in raw.splitlines():
                item=json.loads(line)
                if 'debit' in item:
                    calls+=1
                    require(item['debit']==calls and item['request']==parent,'call')
                if 'seconds' in item:
                    timing[len(task['locks'])]+=item['seconds']
                    log=(folder/f'{calls:04}.log').read_text(encoding='utf8')
                    require(f"0x{item['fingerprint']&0xffffffff:08x}" in log,'fingerprint')
                if 'event' not in item:
                    continue
                e=item['event']
                h=e.pop('digest')
                require(e['parent']==parent and semantic_hash(e)==h,'chain')
                parent=h
                if e['event']=='request':
                    task=e['task']
                    require(task['locks']==locks,'locks')
                    if arm in LIMIT:
                        n=int(arm[1])
                        require(task['cuts'][:n]==meta['rows'][:n] if task['fixed'] is None else not task['cuts'],'rows')
                if e['event']=='response':
                    require((e['status']==2 and e['gap']==0 and e['objective']==e['bound'])
                            or (e['status']==3 and task['fixed'] is not None),'native result')
                if e['event']=='lock':
                    scores=e['locks']
                    require(scores==meta['references']['BOM']['levels'][:len(locks)+1],'reference')
                    locks=scores
                    e['locks']=tuple(locks[:2]) if len(locks)<3 else (locks[0],locks[1],Fraction(*locks[2]['rational']))
                    replay_lock(data.inst,e,e['full_mapping'])
            require(item['closed'] and r['calls']==calls and r['locks']==locks and item['status']==r['status'],'end')
            if r['status']=='CERTIFIED':
                require(len(locks)==3,'incomplete')
            results[arm]=r
            records.append([arm,r['status'],calls,r['masters'],r['cuts'],*timing,r['wall_s'],r['peak_MiB']])
    require(set(results)==set(LIMIT)|{'BOM','D3'},'incomplete batch')
    with (OUT/'comparison.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('arm status calls masters dynamic_cuts L1_solver_s L2_solver_s L3_solver_s wall_s peak_MiB'.split())
        writer.writerows(records)
    for a,b in [('BOM','B1'),('B1','B2'),('B2','B3'),('B3','B4'),('BOM','B4'),('D3','D4'),('D4','B4')]:
        x,y=results[a],results[b]
        print(a,'->',b,format(1-y['wall_s']/x['wall_s'],'.2%') if x['status']==y['status']=='CERTIFIED' else 'censored')

if __name__=='__main__':
    audit()
