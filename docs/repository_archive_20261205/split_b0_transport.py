"""Split only unpublished public ZIP transport, retaining exact ZIP bytes and local originals."""
import csv,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
d=json.loads((OUT/'b0_preparation.json').read_text(encoding='utf-8'));wt=Path(d['worktree']);arc=wt/'archives/20261205/b0'
assert wt.resolve()==(ROOT.parent/'_archive_review_worktrees/b0').resolve()
rr=[]
for p in sorted(arc.glob('payload_*.zip')):
    full=hashlib.sha256(p.read_bytes()).hexdigest();pieces=[]
    with p.open('rb') as f:
        i=0
        for body in iter(lambda:f.read(8*1024*1024),b''):
            i+=1;q=p.with_name(p.name+f'.part{i:03d}');q.write_bytes(body)
            rr.append(dict(virtual_zip=p.relative_to(wt).as_posix(),zip_sha256=full,part=i,path=q.relative_to(wt).as_posix(),bytes=len(body),sha256=hashlib.sha256(body).hexdigest()));pieces.append(q)
    h=hashlib.sha256()
    for q in pieces:
        with q.open('rb') as f:
            for b in iter(lambda:f.read(1048576),b''):h.update(b)
    assert h.hexdigest()==full
    subprocess.run(['git','rm','--cached','--quiet','--',p.relative_to(wt).as_posix()],cwd=wt,check=True)
with (arc/'transport_parts.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
(arc/'.gitignore').write_text('payload_*.zip\n',encoding='utf-8')
with (arc/'README.md').open('a',encoding='utf-8') as f:f.write('\nB0 transport uses 8 MiB ZIP parts to avoid unstable large API uploads. `transport_parts.csv` records ordered pieces and both part/full-ZIP SHA-256. Concatenate pieces in numeric order and verify the full ZIP SHA before opening entries. Full ZIPs remain local and are not duplicated in the public tree.\n')
for target in [arc/'summary.json',OUT/'b0_preparation.json']:
    v=json.loads(target.read_text(encoding='utf-8'));v.update(transport_parts=len(rr),transport_part_bytes=8*1024*1024,parts_reassembly_sha_verified=True);target.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
subprocess.run(['git','add','--all'],cwd=wt,check=True)
subprocess.run(['git','-c','user.name=Hoshino12172003','-c','user.email=255831816+Hoshino12172003@users.noreply.github.com','commit','--quiet','-m','Use verified 8 MiB transport parts for bulky B0 archive'],cwd=wt,check=True)
print(json.dumps(dict(zip_count=len({r['virtual_zip'] for r in rr}),parts=len(rr),reassembly_sha_verified=True,formal_model_modifications=0)))
