"""Prepare reviewable public copies in isolated Git worktrees; original files stay untouched.

Follows the repository's existing docs/public_release.md exclusion/redaction policy.
Never executes archived scripts or optimization.
"""
import argparse,csv,gzip,hashlib,io,json,os,re,subprocess,zipfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
BASES={
 'legacy_and_shared':('codex/archive-legacy-20261205','origin/codex/model-and-audit-history'),
 'scenario_agent':('codex/archive-scenario-pilot-20261205','origin/codex/scenario-v1-formal-results'),
 'b0':('codex/archive-b0-research-20261205','codex/archive-legacy-20261205'),
 'b1':('codex/archive-b1-research-20261205','codex/archive-b0-research-20261205'),
 'second_round':('codex/b1-r-second-round-20261205','codex/archive-b1-research-20261205')}
CAP=75*1024*1024
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*args,cwd=ROOT):return subprocess.check_output(['git',*args],cwd=cwd)
def table(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def excluded(name):
    parts=Path(name).parts
    if any('_tmp' in p or p.startswith('pr_clean_export') for p in parts):return 'EPHEMERAL_TEST_OR_CLEAN_EXPORT_COPY'
    low=name.lower()
    if low.endswith('.pdf'):return 'THIRD_PARTY_ORIGINAL_NOT_REDISTRIBUTED'
    if low.endswith(('.txt','.html')) and ('/sources/' in low or '/evidence/literature/' in low or '_reread.' in low):return 'THIRD_PARTY_FULLTEXT_OR_SOURCE_CACHE_NOT_REDISTRIBUTED'
    if '/evidence/literature/' in low and Path(name).name.startswith('search'):return 'THIRD_PARTY_SEARCH_EXCERPT_CACHE_NOT_REDISTRIBUTED'
    if low.endswith(('.lic','.pem','.key')) or Path(name).name in ['.env']:return 'CREDENTIAL_OR_LICENSE_NOT_PUBLISHED'
    return None
def scrub(data):
    try:text=data.decode('utf-8-sig');bom=data.startswith(b'\xef\xbb\xbf')
    except UnicodeDecodeError:return data,False
    old=text
    # Same public-copy principle as the already published archive; never rewrite originals.
    for s in [str(ROOT),str(ROOT).replace('\\','/'),str(ROOT).replace('\\','\\\\')]:text=text.replace(s,'<REPOSITORY_ROOT>')
    text=re.sub(r'C:(?:\\\\|\\|/)Users(?:\\\\|\\|/)Hu Jiaxin', '<USER_HOME>',text,flags=re.I)
    text=text.replace('Hu Jiaxin','LOCAL_USER')
    text=re.sub(r'(?im)(Set parameter (?:Username|LicenseID|WLSAccessID|WLSSecret|ComputeServer|ServerPassword|TokenServer)\s+to value)\s+.*',r'\1 <REDACTED>',text)
    text=re.sub(r'(?im)(\b(?:License ID|license id|licenseid)\s*[:=]\s*)\d+',r'\1<REDACTED>',text)
    text=re.sub(r'(?i)("(?:WLSAccessID|WLSSecret|ServerPassword)"\s*:\s*)"[^"]*"',r'\1"<REDACTED>"',text)
    text=re.sub(r'(?i)("LicenseID"\s*:\s*)\d+',r'\1"<REDACTED>"',text)
    text=re.sub(r'(?im)^(Registered to|Computer name|Host name)\s*:.*',r'\1: <REDACTED>',text)
    if text==old:return data,False
    return (b'\xef\xbb\xbf' if bom else b'')+text.encode('utf-8'),True
def public_bytes(name,body):
    if name.lower().endswith('.zip'):
        incoming=zipfile.ZipFile(io.BytesIO(body));out=io.BytesIO();changed=False
        with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for item in incoming.infolist():
                if item.is_dir():continue
                if excluded(item.filename):changed=True;continue
                raw=incoming.read(item);new,ch=public_bytes(item.filename,raw);changed|=ch
                info=zipfile.ZipInfo(item.filename,(2026,12,5,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,new)
        return (out.getvalue(),True) if changed else (body,False)
    if name.lower().endswith('.gz'):
        try:
            raw=gzip.decompress(body);new,ch=scrub(raw)
            return (gzip.compress(new,mtime=0),True) if ch else (body,False)
        except (OSError,EOFError):return body,False
    return scrub(body)

def main(module):
    branch,base=BASES[module];wt=ROOT.parent/'_archive_review_worktrees'/module
    if wt.exists():raise RuntimeError('Refuse to overwrite an existing review worktree: '+str(wt))
    wt.parent.mkdir(exist_ok=True)
    subprocess.run(['git','-c','core.longpaths=true','worktree','add','--quiet','-b',branch,str(wt),base],cwd=ROOT,check=True,stdout=subprocess.DEVNULL,env=dict(os.environ,GIT_LFS_SKIP_SMUDGE='1'))
    inventory=list(csv.DictReader((OUT/'local_remote_inventory.csv').open(encoding='utf-8-sig')))
    if module=='second_round':
        inventory=[dict(path=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,sha256=sha(p.read_bytes()),remote_status='NOT_ON_REMOTE',archive_module=module) for p in (ROOT/'docs/b1_r_second_round_closure').rglob('*') if p.is_file()]
    chosen=[r for r in inventory if r['archive_module']==module and r['remote_status'] in ['NOT_ON_REMOTE','REMOTE_PATH_DIFFERS']]
    archive=wt/'archives/20261205'/module;archive.mkdir(parents=True)
    records=[];omit=[];attributes=[];pack=None;packpath=None;size=0;part=0
    # Preexisting tracked local changes are evidence snapshots, never active replacements of remote code.
    existing=set(x.decode('utf-8') for x in git('ls-tree','-r','--name-only','-z',base).split(b'\0') if x)
    for idx,r in enumerate(chosen,1):
        name=r['path'];reason=excluded(name)
        if reason:omit.append(dict(path=name,original_sha256=r['sha256'],reason=reason));continue
        if r['remote_status']=='REMOTE_PATH_DIFFERS' and not name.startswith(('src/','tests/','examples/')):
            # These paths already have an intentional public version (including CRLF/redaction/LFS differences).
            omit.append(dict(path=name,original_sha256=r['sha256'],reason='ALREADY_PRESENT_PUBLIC_VARIANT_NOT_OVERWRITTEN'));continue
        source=ROOT/name;body=source.read_bytes()
        if sha(body)!=r['sha256']:raise RuntimeError('Source changed during archival preparation: '+name)
        new,changed=public_bytes(name,body)
        direct=name not in existing and (name.startswith(('src/','tests/','scripts/')) or name.startswith('docs/') and source.suffix.lower() in ['.md','.csv','.json','.py','.ps1','.txt'] and len(new)<2*1024*1024 or name.endswith('requirements_oracle_pilot.txt'))
        if module=='second_round':direct=True
        if direct:
            target=wt/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(new)
            location=name;entry='';attributes.append('/'+name+' -text')
        else:
            if len(new)>CAP:raise RuntimeError('Needs explicit large-file packaging, not implicit LFS: '+name)
            if pack is None or size+len(new)>CAP:
                if pack:pack.close()
                part+=1;packpath=archive/f'payload_{part:03d}.zip';pack=zipfile.ZipFile(packpath,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6);size=0
            # Keep repository-relative paths; preexisting changes have explicit snapshot prefixes.
            entry=('preexisting_local_snapshot/'+name) if name in existing else name
            pack.writestr(entry,new);size+=len(new);location=packpath.relative_to(wt).as_posix()
        records.append(dict(source_path=name,original_bytes=len(body),original_sha256=r['sha256'],public_bytes=len(new),public_sha256=sha(new),public_copy_modified=changed,storage_path=location,zip_entry=entry,remote_status=r['remote_status'],source_role='PREEXISTING_WORKTREE_SNAPSHOT' if name in existing else 'NEW_ARCHIVAL_DELIVERY'))
        if idx%1000==0:print(module,idx,'/',len(chosen),flush=True)
    if pack:pack.close()
    table(archive/'file_manifest.csv',records)
    if omit:table(archive/'excluded_or_existing.csv',omit)
    for p in archive.glob('*.zip'):assert p.stat().st_size<95*1024*1024
    attributes+=['/archives/20261205/'+module+'/** -text']
    with (wt/'.gitattributes').open('a',encoding='utf-8',newline='') as f:f.write('\n# Byte-preserving public research archive, 2026-12-05\n'+'\n'.join(attributes)+'\n')
    summary=dict(module=module,source_branch='v2.5-phase1-numerical-certification',source_HEAD='02143f46cab6e6a173a0f495e21b20d21311096f',base=base,branch=branch,files_archived=len(records),source_bytes=sum(r['original_bytes'] for r in records),public_bytes=sum(r['public_bytes'] for r in records),redacted_or_filtered_copies=sum(r['public_copy_modified'] for r in records),omitted_or_already_public=len(omit),payload_zip_count=part,GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0,execution_authorized=False)
    (archive/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    (archive/'README.md').write_text('''# Public research archive — '''+module+'''

This PR archives previously completed local work. It does not rerun, recertify, merge, or authorize any optimization. Failures, conditional conclusions and negative findings are retained.

`file_manifest.csv` records original and public SHA-256, original repository path, public storage path and ZIP entry. Small source/report files are reviewable at their paths; bulky solver evidence is stored in bounded ZIPs with original relative entry names. Read every ZIP and hash-check entries before extraction. Never extract into an existing certified workspace. `preexisting_local_snapshot/` entries are older uncommitted local variants, not replacements of remote production code.

The existing `docs/public_release.md` policy is preserved: third-party papers, fulltext extracts/caches, private attachments, licenses, temporary test trees and redundant clean exports remain local or are separately linked. Public copies redact machine paths and license identifiers. A public copy may not pass the original byte-identity gate; original files and frozen hashes remain untouched locally. Do not rewrite original manifests to make redacted copies pass.

Items identical on another existing remote PR are not uploaded a second time. The Scenario Agent archive starts from the existing formal-results branch (#16, with #14/#15 dependencies); other archives use a separate explicit stack. No historical PR is auto-merged.
''',encoding='utf-8')
    # Validate every archived public copy, not just ZIP CRCs.
    zips={};bad=[]
    for r in records:
        if r['zip_entry']:
            z=zips.setdefault(r['storage_path'],zipfile.ZipFile(wt/r['storage_path']));payload=z.read(r['zip_entry'])
        else:payload=(wt/r['storage_path']).read_bytes()
        if sha(payload)!=r['public_sha256']:bad.append(r['source_path'])
    for z in zips.values():z.close()
    assert not bad,bad
    summary['public_hash_verification']='PASS';summary['archive_storage_bytes']=sum(q.stat().st_size for q in archive.glob('*.zip'))
    (archive/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/(module+'_preparation.json')).write_text(json.dumps(dict(worktree=str(wt),**summary),ensure_ascii=False,indent=2),encoding='utf-8')
    subprocess.run(['git','add','--all'],cwd=wt,check=True)
    status=git('diff','--cached','--name-status',cwd=wt).decode('utf-8');assert not any(x.startswith('D\t') for x in status.splitlines())
    # No commit/push in this preparer: inspect staged scope before publication.
    print(json.dumps(summary,ensure_ascii=False))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('module',choices=list(BASES));main(parser.parse_args().module)
