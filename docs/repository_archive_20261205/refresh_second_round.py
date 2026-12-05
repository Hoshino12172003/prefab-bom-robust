"""Refresh only the not-yet-published review copies after audit wording/count clarification."""
import csv,hashlib,json
from pathlib import Path
from prepare_public_archive import public_bytes
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
info=json.loads((OUT/'second_round_preparation.json').read_text(encoding='utf-8'));wt=Path(info['worktree']);arc=wt/'archives/20261205/second_round';p=arc/'file_manifest.csv'
rr=list(csv.DictReader(p.open(encoding='utf-8-sig')));changed=[]
for r in rr:
    original=(ROOT/r['source_path']).read_bytes();public,modified=public_bytes(r['source_path'],original)
    assert not r['zip_entry']
    if hashlib.sha256(original).hexdigest()!=r['original_sha256']:changed.append(r['source_path'])
    (wt/r['storage_path']).write_bytes(public)
    r.update(original_bytes=len(original),original_sha256=hashlib.sha256(original).hexdigest(),public_bytes=len(public),public_sha256=hashlib.sha256(public).hexdigest(),public_copy_modified=modified)
with p.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
for target in [arc/'summary.json',OUT/'second_round_preparation.json']:
    d=json.loads(target.read_text(encoding='utf-8'));d.update(source_bytes=sum(int(r['original_bytes']) for r in rr),public_bytes=sum(int(r['public_bytes']) for r in rr),redacted_or_filtered_copies=sum(r['public_copy_modified'] for r in rr));target.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(dict(refreshed_files=changed,model_changes=0),ensure_ascii=False))
