"""Separate line-ending/public-redaction/LFS variants from unexplained local changes."""
import csv,hashlib,io,json,subprocess
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
def git(*a):return subprocess.check_output(['git',*a],cwd=ROOT)
ref='origin/codex/model-and-audit-history'
known={}
for part in git('ls-tree','-r','-z',ref).split(b'\0'):
    if part:
        a,p=part.split(b'\t',1);known[p.decode()]=a.split()[2].decode()
red={r['path']:r for r in csv.DictReader(io.StringIO(git('show',ref+':docs/public_redaction_sha256.csv').decode('utf-8-sig')))}
rr=[]
for r in csv.DictReader((OUT/'local_remote_inventory.csv').open(encoding='utf-8-sig')):
    if r['remote_status']!='REMOTE_PATH_DIFFERS':continue
    name=r['path'];status=None
    if name in red and red[name]['original_sha256']==r['sha256']:status='VERIFIED_EXISTING_PUBLIC_REDACTION'
    if status is None and int(r['bytes'])<10*1024*1024:
        data=(ROOT/name).read_bytes()
        if b'\0' not in data:
            normalized=data.replace(b'\r\n',b'\n');oid=hashlib.sha1(b'blob '+str(len(normalized)).encode()+b'\0'+normalized).hexdigest()
            if oid==known[name]:status='VERIFIED_LINE_ENDINGS_ONLY'
    if status is None:
        size=int(git('cat-file','-s',known[name]))
        if size<1000:
            pointer=git('show',ref+':'+name).decode('utf-8',errors='replace')
            if 'version https://git-lfs.github.com/spec/v1' in pointer and 'oid sha256:'+r['sha256'] in pointer:status='VERIFIED_LFS_CONTENT_IDENTITY'
    rr.append(dict(path=name,original_sha256=r['sha256'],status=status or 'UNEXPLAINED_LOCAL_VARIANT_REQUIRES_SNAPSHOT'))
with (OUT/'existing_variant_audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
summary=dict(counts=dict(Counter(r['status'] for r in rr)),unexplained=[r['path'] for r in rr if r['status'].startswith('UNEXPLAINED')])
(OUT/'existing_variant_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(summary,ensure_ascii=False))
