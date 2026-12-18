"""Report all predeclared arms, including censored tasks. No solver import."""
from pathlib import Path
import csv
import json
from hashlib import sha256
from prefab_v301.direct_preflight import semantic_hash

raw=Path('../v301-7b6-local')
out=Path('docs/v301_phase7b6')


def write(name,records):
    with (out/name).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)


def process():
    rows,ledger,pairs=[],[],[]
    for root in sorted(raw.glob('C-*-R*')):
        panel=root.name
        config=json.loads((root/'manifest.json').read_text())
        verified=json.loads((root/'verified.json').read_text())
        values={}
        source=list(csv.DictReader((root/'summary.csv').open()))
        if (root/'continuation_summary.csv').exists():
            source.extend(csv.DictReader((root/'continuation_summary.csv').open()))
        for row in source:
            m=row['method']
            evidence=verified[m]
            resumed=panel=='C-S-02-R128' and m=='no_bounds'
            folder=root/('no_bounds_part2' if resumed else m)
            levels=evidence.get('levels') or ['','',None]
            c=levels[2]
            if isinstance(c,dict):
                a,b=c['rational']
                c=a/b
            seen={}
            if resumed:
                old=(root/m/'events.jsonl').read_bytes()
                if sha256(old).hexdigest()!='fa1462fcf19ccac3488805fecfa10138b6096af238f376f15d154fee51660ba5':
                    raise ValueError('prefix')
                _,_,rq,debit,native,res,_,_=map(json.loads,old.splitlines())
                first=rq['event']['task']
                seen[res['event']['digest']]=native['status']
                ledger.append(dict(panel=panel,method=m,seq=1,level=1,role='master',
                    tracks='+'.join(first['tracks']),request=debit['request'],**{k:native[k] for k in ('status','fingerprint')}))
            previous=None
            count=0
            counts={2:0,3:0,17:0,9:0}
            tracks=[]
            for line in (folder/'events.jsonl').read_text().splitlines():
                item=json.loads(line)
                e=item.get('event',{})
                kind=e.get('event')
                if e:
                    h=e.pop('digest')
                    if e['parent']!=previous or semantic_hash(e)!=h:
                        raise ValueError('event chain')
                    previous=h
                if kind=='request':
                    task=e['task']
                    if task['fixed'] is None:
                        tracks=task['tracks']
                if kind=='response':
                    seen[previous]=e['status']
                if kind=='reuse':
                    if any(seen[h]!=2 for h in [e['master'],e['parent_response']]):
                        raise ValueError('missing evidence')
                if 'debit' in item:
                    count+=1
                    if item['request']!=previous or item['debit']!=count or count>config['limits'][m]:
                        raise ValueError('debit')
                    ledger.append(dict(panel=panel,method=m,seq=item['debit']+int(resumed),level=len(task['locks'])+1,
                        role='oracle' if task['fixed'] is not None else 'master',tracks='+'.join(task['tracks']),
                        request=item['request'],status='',fingerprint=''))
                if 'fingerprint' in item:
                    counts[item['status']]+=1
                    log=(folder/f'{count:04}.log').read_text()
                    phrase={2:'Optimal solution found',3:'Model is infeasible',17:'Memory limit reached',9:'Time limit reached'}[item['status']]
                    if phrase not in log or f"0x{item['fingerprint']&0xffffffff:08x}" not in log:
                        raise ValueError('native')
                    ledger[-1].update(status=item['status'],fingerprint=item['fingerprint'])
            if count!=sum(counts.values()) or not item['closed'] or item['status']!=row['status']:
                raise ValueError('terminal state')
            if len(list(folder.glob('*.log')))!=int(row['calls']):
                raise ValueError('log count')
            if resumed:
                counts[2]+=1
                for k in ('calls','masters'):
                    row[k]=int(row[k])+1
                for k in ('solver_s','wall_s','peak_MiB'):
                    row[k]=''
            if int(row['calls'])>config['limits'][m]:
                raise ValueError('joint cap')
            row.pop('levels')
            rows.append(dict(panel=panel,kept=len(config['tracks']),resumed=resumed,final_active=len(tracks),**row,
                OTD=levels[0],BD=levels[1],cost=c,optimal=counts[2],
                infeasible=counts[3],mem_stops=counts[17],time_stops=counts[9],reuse=evidence.get('reuse',0),
                end_hash=previous))
            values[m]=rows[-1]
        if list(values)!=config['order']:
            raise ValueError('missing arm')
        a=values['adaptive']
        for m,b in values.items():
            if m=='adaptive':
                continue
            matched=a['status']==b['status']=='CERTIFIED'
            pairs.append(dict(panel=panel,reference=m,matched=matched,
                **{k+'_saving_pct':round(100*(1-float(a[k])/float(b[k])),3) if matched and b[k]!='' else ''
                   for k in ('wall_s','peak_MiB','calls')}))
    if len(rows)!=32 or len(ledger)!=sum(int(r['calls']) for r in rows):
        raise ValueError('incomplete batch')
    write('results.csv',rows)
    write('ledger.csv',ledger)
    write('pairs.csv',pairs)
    with (out/'raw_sha256.txt').open('w',newline='') as f:
        for p in sorted(raw.glob('C-*/**/*')):
            if p.is_file():
                print(sha256(p.read_bytes()).hexdigest(),p.relative_to(raw).as_posix(),file=f)
    print(len(ledger),{k:sum(r[k] for r in rows) for k in ('optimal','infeasible','reuse')})


if __name__=='__main__':
    process()
