"""Publish an audited local commit using Git data API when smart-HTTP is unavailable.

GitHub CLI supplies its existing authentication; no token is read or printed.
Verifies the remote tree equals the local committed tree before creating a branch.
"""
import base64,concurrent.futures,hashlib,json,subprocess,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
REPO='Hoshino12172003/prefab-bom-robust'
def git(wt,*args):return subprocess.check_output(['git',*args],cwd=wt)
def api(endpoint,payload=None):
    if payload is None:return json.loads(subprocess.check_output(['gh','api','repos/'+REPO+'/'+endpoint],cwd=ROOT))
    # Structured JSON input; no interpolated shell text, tokens, or private output.
    with tempfile.TemporaryDirectory(prefix='public-git-api-') as temp:
        p=Path(temp)/'body.json';p.write_text(json.dumps(payload,ensure_ascii=False),encoding='utf-8')
        for attempt in range(3):
            run=subprocess.run(['gh','api','--method','POST','repos/'+REPO+'/'+endpoint,'--input',str(p)],cwd=ROOT,capture_output=True)
            if run.returncode==0:return json.loads(run.stdout)
            err=run.stderr.decode('utf-8',errors='replace')
            if attempt==2 or not any(s in err for s in ['HTTP 502','HTTP 503','HTTP 504','connection','timeout','EOF']):raise RuntimeError(err)
            time.sleep(2**attempt)
def publish(module):
    info=json.loads((OUT/(module+'_preparation.json')).read_text(encoding='utf-8'));wt=Path(info['worktree']);branch=info['branch'];base=info['base']
    local_head=git(wt,'rev-parse','HEAD').decode().strip();tree=git(wt,'rev-parse','HEAD^{tree}').decode().strip();base_sha=git(wt,'rev-parse',base).decode().strip()
    changes=[]
    for entry in git(wt,'diff-tree','--no-commit-id','-r','--name-status','-z',base_sha,local_head).split(b'\0'):
        if entry:changes.append(entry.decode('utf-8'))
    assert len(changes)%2==0
    rr=[];blobs=[]
    cat=subprocess.Popen(['git','cat-file','--batch'],cwd=wt,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    for kind,path in zip(changes[::2],changes[1::2]):
        assert kind in ['A','M'],(kind,path)
        cat.stdin.write((local_head+':'+path+'\n').encode('utf-8'));cat.stdin.flush()
        header=cat.stdout.readline().decode('ascii').split();assert header[1]=='blob',header
        oid=header[0];body=cat.stdout.read(int(header[2]));assert cat.stdout.read(1)==b'\n'
        assert hashlib.sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()==oid
        r=dict(path=path,mode='100644',type='blob')
        try:
            text=body.decode('utf-8')
            if len(body)>500000:raise UnicodeError()
            r['content']=text
        except UnicodeError:r['sha']=oid;blobs.append((oid,path))
        rr.append(r)
    cat.stdin.close();cat.stdout.close();assert cat.wait()==0
    print('prepared',len(rr),'tree entries and',len(blobs),'binary blobs',flush=True)
    def upload(item):
        oid,path=item
        cache=OUT/'upload_cache';cache.mkdir(exist_ok=True);mark=cache/(oid+'.json')
        if mark.exists():return
        # Avoid retransmitting successful blobs after a transient API error.
        head=subprocess.run(['gh','api','--method','HEAD','repos/'+REPO+'/git/blobs/'+oid],cwd=ROOT,capture_output=True)
        if head.returncode==0:
            mark.write_text(json.dumps(dict(sha=oid,remote_verified=True)),encoding='utf-8')
            print('reused uploaded blob',path,flush=True);return
        body=git(wt,'show',local_head+':'+path)
        r=api('git/blobs',dict(content=base64.b64encode(body).decode('ascii'),encoding='base64'))
        assert r['sha']==oid,path
        mark.write_text(json.dumps(dict(sha=oid,remote_verified=True)),encoding='utf-8')
        print('uploaded blob',path,len(body),flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(upload,blobs))
    current_tree=git(wt,'rev-parse',base+'^{tree}').decode().strip();chunks=[];chunk=[];size=0
    for r in rr:
        n=len(json.dumps(r,ensure_ascii=False).encode('utf-8'))
        if chunk and size+n>1500000:chunks.append(chunk);chunk=[];size=0
        chunk.append(r);size+=n
    if chunk:chunks.append(chunk)
    for i,chunk in enumerate(chunks,1):
        current_tree=api('git/trees',dict(base_tree=current_tree,tree=chunk))['sha'];print('created tree',i,'/',len(chunks),flush=True)
    assert current_tree==tree,('tree mismatch',current_tree,tree)
    parent=base_sha
    for p in OUT.glob('*_publication.json'):
        old=json.loads(p.read_text(encoding='utf-8'))
        if old['local_commit']==base_sha:parent=old['remote_commit']
    meta=git(wt,'show','-s','--format=%an%x00%ae%x00%aI%x00%cn%x00%ce%x00%cI%x00%B',local_head).decode('utf-8').split('\0')
    author=dict(name=meta[0],email=meta[1],date=meta[2]);committer=dict(name=meta[3],email=meta[4],date=meta[5])
    commit=api('git/commits',dict(message=meta[6].rstrip('\n'),tree=tree,parents=[parent],author=author,committer=committer))
    existing=subprocess.run(['gh','api','repos/'+REPO+'/git/ref/heads/'+branch],cwd=ROOT,capture_output=True)
    if existing.returncode==0:assert json.loads(existing.stdout)['object']['sha']==commit['sha'],'unexpected existing branch identity'
    else:
        result=api('git/refs',dict(ref='refs/heads/'+branch,sha=commit['sha']))
        assert result['object']['sha']==commit['sha']
    check=api('git/ref/heads/'+branch);assert check['object']['sha']==commit['sha']
    report=dict(module=module,branch=branch,base=base,local_commit=local_head,remote_commit=commit['sha'],tree=tree,tree_identity_verified=True,files=len(rr),binary_blobs_uploaded=len(blobs),method='GITHUB_GIT_DATA_API_VIA_AUTHENTICATED_GH',repository=REPO)
    (OUT/(module+'_publication.json')).write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
if __name__=='__main__':
    import sys;publish(sys.argv[1])
