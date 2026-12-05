"""Verify public SHA, syntax preservation and exclusion boundaries; never import archived code."""
import csv,hashlib,io,json,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
module=sys.argv[1];d=json.loads((OUT/(module+'_preparation.json')).read_text(encoding='utf-8'));wt=Path(d['worktree'])
rr=list(csv.DictReader((wt/'archives/20261205'/module/'file_manifest.csv').open(encoding='utf-8-sig')))
cache={};py_count=0;json_count=0;modified=0
def parseable_json(body):
    try:json.loads(body.decode('utf-8-sig'));return True
    except (ValueError,UnicodeError):return False
for r in rr:
    if r['zip_entry']:
        if r['storage_path'] not in cache:cache[r['storage_path']]=zipfile.ZipFile(wt/r['storage_path'])
        public=cache[r['storage_path']].read(r['zip_entry'])
    else:public=(wt/r['storage_path']).read_bytes()
    assert hashlib.sha256(public).hexdigest()==r['public_sha256'],r['source_path']
    original=(ROOT/r['source_path']).read_bytes()
    assert hashlib.sha256(original).hexdigest()==r['original_sha256'],r['source_path']
    if r['source_path'].endswith('.py'):
        compile(original,r['source_path'],'exec');compile(public,r['source_path'],'exec');py_count+=1
    if r['source_path'].endswith('.json') and parseable_json(original):
        assert parseable_json(public),r['source_path'];json_count+=1
    assert not r['source_path'].lower().endswith(('.pdf','.lic','.pem','.key'))
    modified+=r['public_copy_modified']=='True'
for z in cache.values():z.close()
result=dict(module=module,files_checked=len(rr),public_and_original_hashes_match=True,python_syntax_preserved=py_count,JSON_validity_preserved=json_count,public_copies_modified=modified,passed=True,GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0)
(OUT/(module+'_verification.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result))
