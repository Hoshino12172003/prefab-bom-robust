"""Freeze this audit's local evidence index and hashes; never grant execution."""
from audit_static import OUT,ROOT,B,P0,read,rows,table,dump,sha
from pathlib import Path

def main():
    cache=Path('C:/Users/Hu Jiaxin/Documents/Codex/2026-11-21/di/joint_audit_source_cache')
    pa=read(OUT/'evidence/public_paper_access.json')
    pa.pop('local_file',None);pa['local_cache_file']=str(cache/'GUO23_author.pdf');pa['redistributed_in_repository']=False
    assert sha(Path(pa['local_cache_file']))==pa['sha256'];dump('evidence/public_paper_access.json',pa)
    laws=read(OUT/'evidence/public_law_followup.json')
    for r in laws:
        if r['id']=='PUB_RELIEF_FUNDS2026':
            r.pop('local_file',None);r['local_cache_file']=str(cache/'PUBLIC_RELIEF_FUNDS2026.pdf')
            r['reading_method']='All 8 scanned PDF pages visually read; printed pp3-10; text extraction blank'
            r['redistributed_in_repository']=False;assert sha(Path(r['local_cache_file']))==r['sha256']
    dump('evidence/public_law_followup.json',laws)
    q=Path('E:/文献阅读/文献引用/EJOR/Optimisation model for multi-item multi-echelon supply chain.pdf')
    expected=next(r for r in rows(B/'literature_parameter_extraction.csv') if r['id']=='Q21')['sha'];assert sha(q)==expected
    table('evidence/external_source_sha256.csv',[dict(source_id=i,path=str(p),sha256=sha(p),scope=s) for i,p,s in [
      ('Q21',q,'User-provided full paper; pp147-149,154-155 re-read'),
      ('GUO23',cache/'GUO23_author.pdf','Author-posted full PDF acquired; sections3.1-3.5 read; not redistributed'),
      ('PUBLIC_RELIEF_FUNDS2026',cache/'PUBLIC_RELIEF_FUNDS2026.pdf','Official 8-page scanned attachment visually read; not reproduced in Git'),
    ]])
    gate=read(OUT/'joint_admission_gate.json');checks=read(OUT/'evidence/audit_static_checks.json')
    assert all(s in {'GO','CONDITIONAL_GO','BLOCK'} for s in gate['decisions'].values())
    assert gate['decisions']['FORMAL_EXPERIMENT_READINESS']=='BLOCK' and gate['EXECUTION_AUTHORIZED'] is False
    assert checks['PR24_FILES_UNCHANGED'] and checks['P0_FILES_UNCHANGED']
    files=[p for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='sha256_manifest.csv' and '__pycache__' not in p.parts]
    table('sha256_manifest.csv',[dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),bytes=p.stat().st_size) for p in files])
    print('Finalised',len(files),'SHA256 entries; all gates scope-limited; formal execution false')
if __name__=='__main__':main()
