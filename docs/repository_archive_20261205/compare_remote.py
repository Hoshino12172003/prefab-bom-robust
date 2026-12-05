"""Compare exact local bytes with all fetched remote branches; never modify source files."""
import collections,csv,hashlib,json,os,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
def git(*args,**kw):return subprocess.check_output(['git',*args],cwd=ROOT,**kw)
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def module(p):
    if 'scenario' in p or 'oracle_pilot' in p or 'intervention_aligned' in p or 'phase32p' in p or 'policy_risk' in p:return 'scenario_agent'
    if 'b1_' in p or p.startswith('B1_'):return 'b1'
    if 'b0_' in p or 'phase22_model' in p:return 'b0'
    return 'legacy_and_shared'
if __name__=='__main__':
    refs=git('for-each-ref','--format=%(refname:short)','refs/remotes/origin').decode().splitlines()
    known=collections.defaultdict(list);default={}
    for ref in refs:
        for part in git('ls-tree','-r','-z',ref).split(b'\0'):
            if not part:continue
            head,path=part.split(b'\t',1);oid=head.split()[2].decode();name=path.decode('utf-8')
            known[(name,oid)].append(ref)
            if ref=='origin/codex/model-and-audit-history':default[name]=oid
    names=[];excluded=[]
    for base,dirs,files in os.walk(ROOT):
        dirs[:]=[d for d in dirs if d not in ['.git','.venv','__pycache__','.pytest_cache','.mypy_cache','.ruff_cache']]
        for f in files:
            p=Path(base)/f;name=p.relative_to(ROOT).as_posix()
            if name.startswith('docs/repository_archive_20261205/') or name.startswith('docs/b1_r_second_round_closure/'):continue
            if f.endswith(('.tmp','.pyc','.pyo')) or f.lower() in ['gurobi.lic','.env']:
                excluded.append(name);continue
            names.append(name)
    # hash-object --no-filters compares original bytes, including CRLF, no normalization.
    input_paths=''.join(json.dumps(str(ROOT/n),ensure_ascii=False)+'\n' for n in names)
    oids=git('hash-object','--no-filters','--stdin-paths',input=input_paths.encode('utf-8')).decode().splitlines()
    assert len(oids)==len(names)
    rr=[]
    for i,(name,oid) in enumerate(zip(names,oids),1):
        p=ROOT/name;matches=known.get((name,oid),[])
        state='DEFAULT_BRANCH_IDENTICAL' if default.get(name)==oid else 'OTHER_REMOTE_BRANCH_IDENTICAL' if matches else 'REMOTE_PATH_DIFFERS' if name in default else 'NOT_ON_REMOTE'
        rr.append(dict(path=name,bytes=p.stat().st_size,sha256=digest(p),git_blob_oid=oid,remote_status=state,matching_remote_refs=';'.join(matches),archive_module=module(name)))
        if i%4000==0:print(f'local byte scan {i}/{len(names)}',flush=True)
    with (OUT/'local_remote_inventory.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
    summary=dict(remote_refs=refs,default_ref='origin/codex/model-and-audit-history',default_sha=git('rev-parse','origin/codex/model-and-audit-history').decode().strip(),source_HEAD=git('rev-parse','HEAD').decode().strip(),source_branch=git('branch','--show-current').decode().strip(),files=len(rr),bytes=sum(r['bytes'] for r in rr),statuses=dict(collections.Counter(r['remote_status'] for r in rr)),missing_by_module=dict(collections.Counter(r['archive_module'] for r in rr if r['remote_status'] in ['NOT_ON_REMOTE','REMOTE_PATH_DIFFERS'])),excluded_runtime_files=excluded)
    (OUT/'inventory_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k not in ['remote_refs','excluded_runtime_files']},ensure_ascii=False))
