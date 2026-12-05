"""Read-only hash review; no imports from optimization packages or solver SDKs."""
import csv, hashlib, json, subprocess, time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parents[1]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def dump(name,data):(OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':
    start=time.monotonic()
    git={k:subprocess.check_output(['git',*args],cwd=ROOT,text=True,encoding='utf-8').strip() for k,args in {
        'branch':['branch','--show-current'],'HEAD':['rev-parse','HEAD'],'status':['status','--porcelain=v1','--untracked-files=normal']}.items()}
    dump('verification/git_before.json',git)
    reports=[]
    for rel in ['docs/b1_r_integrated_research_audit/sha256_manifest.csv','docs/b1_p1_execution_extension/sha256_manifest.csv','docs/b1_p1_prototype/history_before_sha256.csv']:
        rr=rows(ROOT/rel);bad=[]
        for i,r in enumerate(rr,1):
            p=Path(r['path']);p=p if p.is_absolute() else ROOT/p
            if not p.is_file() or sha(p)!=r['sha256']:bad.append(str(p))
            if i%2000==0:print(f'{rel}: {i}/{len(rr)} mismatch={len(bad)}',flush=True)
        reports.append(dict(manifest=rel,manifest_sha256=sha(ROOT/rel),files=len(rr),mismatches=bad))
        print(f'checked {len(rr)} files; mismatches={len(bad)}',flush=True)
    core=[dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p)) for p in sorted((ROOT/'src/prefab_b1_p1').glob('*.py'))]
    digest=hashlib.sha256(json.dumps({r['path']:r['sha256'] for r in core},sort_keys=True).encode()).hexdigest()
    dump('verification/history_integrity.json',dict(reports=reports,physical_core_files=core,core_map_digest=digest,
         passed=not any(r['mismatches'] for r in reports),elapsed_seconds=time.monotonic()-start,
         GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0))
    assert not any(r['mismatches'] for r in reports)
