"""Publish the repository comparison and archive map without copying private/source caches."""
import csv,gzip,hashlib,io,json,subprocess,zipfile
from collections import Counter
from pathlib import Path
from prepare_public_archive import public_bytes
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
info=json.loads((OUT/'second_round_preparation.json').read_text(encoding='utf-8'));wt=Path(info['worktree']);dest=wt/'docs/repository_archive_20261205';dest.mkdir(parents=True,exist_ok=True)
def js(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def table(p,rr):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
inventory=list(csv.DictReader((OUT/'local_remote_inventory.csv').open(encoding='utf-8-sig')))
archived={};excluded={};summaries=[];publications=[]
for module in ['legacy_and_shared','scenario_agent','b0','b1','second_round']:
    prep=json.loads((OUT/(module+'_preparation.json')).read_text(encoding='utf-8'));public_prep={k:v for k,v in prep.items() if k!='worktree'};summaries.append(public_prep)
    folder=Path(prep['worktree'])/'archives/20261205'/module
    for r in csv.DictReader((folder/'file_manifest.csv').open(encoding='utf-8-sig')):archived[r['source_path']]=dict(module=module,**r)
    omit=folder/'excluded_or_existing.csv'
    if omit.exists():
        for r in csv.DictReader(omit.open(encoding='utf-8-sig')):excluded[r['path']]=r['reason']
    for suffix in ['preparation','publication','pr','verification']:
        p=OUT/(module+'_'+suffix+'.json')
        if p.exists():
            d=json.loads(p.read_text(encoding='utf-8'));d.pop('worktree',None);js(dest/p.name,d)
            if suffix=='publication':publications.append(d)
variants={r['path']:r['status'] for r in csv.DictReader((OUT/'existing_variant_audit.csv').open(encoding='utf-8-sig'))}
metadata={};zpath=dest/'preexisting_repository_metadata.zip'
with zipfile.ZipFile(zpath,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for name in ['.gitattributes','.gitignore','README.md']:
        b=(ROOT/name).read_bytes();v,changed=public_bytes(name,b);z.writestr(name,v)
        metadata[name]=dict(path=name,original_sha256=hashlib.sha256(b).hexdigest(),public_sha256=hashlib.sha256(v).hexdigest(),storage='preexisting_repository_metadata.zip::'+name)
table(dest/'metadata_snapshots.csv',list(metadata.values()))
coverage=[]
for r in inventory:
    name=r['path']
    if name in archived:state='ARCHIVED_PUBLIC_COPY';location=archived[name]['module']+':'+archived[name]['storage_path']
    elif r['remote_status'] in ['DEFAULT_BRANCH_IDENTICAL','OTHER_REMOTE_BRANCH_IDENTICAL']:state=r['remote_status'];location=r['matching_remote_refs']
    elif variants.get(name,'').startswith('VERIFIED_'):state=variants[name];location='existing_variant_audit.csv'
    elif name in metadata:state='PREEXISTING_METADATA_SNAPSHOT';location=metadata[name]['storage']
    elif name in excluded:state=excluded[name];location='module excluded_or_existing.csv; retained locally'
    else:raise AssertionError('Uncovered local artifact: '+name)
    coverage.append(dict(path=name,original_sha256=r['sha256'],bytes=r['bytes'],disposition=state,public_location=location))
data=io.StringIO(newline='');w=csv.DictWriter(data,fieldnames=list(coverage[0]));w.writeheader();w.writerows(coverage)
(dest/'complete_artifact_coverage.csv.gz').write_bytes(gzip.compress(data.getvalue().encode('utf-8-sig'),mtime=0))
for name in ['inventory_summary.json','existing_variant_summary.json','existing_variant_audit.csv','final_inventory_check.json']:
    (dest/name).write_bytes((OUT/name).read_bytes())
for p in OUT.glob('*.py'):(dest/p.name).write_bytes(p.read_bytes())
status=subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=no'],cwd=ROOT,text=True,encoding='utf-8').splitlines()
summary=dict(source_repository='Hoshino12172003/prefab-bom-robust',source_branch='v2.5-phase1-numerical-certification',source_HEAD='02143f46cab6e6a173a0f495e21b20d21311096f',preexisting_tracked_changes=status,
    original_inventory_files=len(coverage),coverage=dict(Counter(r['disposition'] for r in coverage)),uncovered_files=0,
    prior_artifacts_archived=sum(s['files_archived'] for s in summaries if s['module']!='second_round'),current_audit_archived=info['files_archived'],modules=summaries,published_branches=publications,
    historical_protection_files=20884,historical_files_unchanged=True,original_221_optimize_results_unchanged=True,new_Gurobi_initializations=0,new_optimize_calls=0,new_ML_fits=0,execution_authorized=False,
    LFS_verification_scope='one existing pointer matches local content SHA; remote LFS payload not redownloaded',auto_merge=False)
js(OUT/'archive_coverage_summary.json',summary);js(dest/'archive_coverage_summary.json',summary)
js(dest/'publication_transport_diagnostic.json',dict(smart_HTTP_push='FAILED_NETWORK_RESET_AND_CONNECTIVITY',GitHub_connector_PR_write='HTTP_403_INTEGRATION_PERMISSION',fallback='authenticated gh Git data API; verified final tree equals local committed tree',large_blob_attempts='transient HTTP502/401/connectivity errors retained in local session; exact root cause not established',B0_transport='25 exact ZIPs represented by 133 verified 8MiB pieces',research_design_changes=0))
links=[]
for p in sorted(OUT.glob('*_pr.json')):
    d=json.loads(p.read_text(encoding='utf-8'));links.append(f"- [{d['title']}]({d['html_url']})（Draft，未合并）")
text='''# 仓库已完成成果公开留档

先核查默认分支及全部已获取远端分支，再上传缺失的完成成果。没有把“尚未合并”当作“尚未上传”。既有#14→#15→#16保留，Scenario扩展另起PR；其余按Legacy→B0→B1→本轮审计建立审阅链。所有PR均不自动合并。

'''+ '\n'.join(links)+'''

当前PR还包含B1-R第二轮22项主交付及完整验证证据。参数、文献、理论三条准入分别报告；真实案例P0仍NO_GO，不因归档而升级。原工作区HEAD及7个既有跟踪修改不变。

源码和主要报告按原路径直接审阅。大型solver日志、MPS、checkpoint、证书及失败记录按原相对路径存入ZIP。B0因大对象网络失败使用8MiB传输片，25个ZIP共133片，分片与重组SHA全部验证。核验/重组命令（从本PR完整checkout执行）：

```powershell
python -B docs/repository_archive_20261205/assemble_b0_archive.py
python -B docs/repository_archive_20261205/assemble_b0_archive.py --output-directory D:/b0_public_archive_restored_20261205
```

第二个命令要求新目录，拒绝覆盖；先按transport_parts.csv顺序核对分片和完整ZIP，再按各模块file_manifest.csv核对条目。不会执行归档的研究脚本。

complete_artifact_coverage.csv.gz覆盖原快照30,498项：已在远端、已公开脱敏/换行/LFS变体、已新增归档或明确排除。没有未知漏项。3个旧根元数据文件另存快照，不覆盖远端更完整的README/配置。分支和本地/公开完整commit SHA分别登记；API发布commit与本地commit可能不同，但已核对树完全相同。不能将源工作区未提交成果冒称旧冻结提交。

沿用docs/public_release.md：原始XLSB及私有输入、第三方论文全文/提取缓存、许可证不公开；保留来源URL与哈希。临时测试树、重复clean-export、运行缓存留本地并明确排除。公开副本只做路径/许可证信息脱敏或第三方内容过滤，原始文件与冻结SHA均不变；原冻结字节门可能拒绝公开副本，需用公开清单而不是改原证书。论文缺口与UNKNOWN/CONDITIONAL判定完整保留。

本轮新增Gurobi初始化0、optimize0、ML fits0。归档不等于重新认证、求解授权、真实案例校准或原创性通过。
'''
(OUT/'archive_publication_report.md').write_text(text,encoding='utf-8');(dest/'README.md').write_text(text,encoding='utf-8')
rule='/docs/repository_archive_20261205/** -text'
if rule not in (wt/'.gitattributes').read_text(encoding='utf-8'):
    with (wt/'.gitattributes').open('a',encoding='utf-8') as f:f.write('\n'+rule+'\n')
hashes=[dict(path=p.relative_to(wt).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size) for p in sorted(dest.rglob('*')) if p.is_file() and p.name!='public_sha256_manifest.csv']
table(dest/'public_sha256_manifest.csv',hashes)
print(json.dumps(dict(coverage=len(coverage),uncovered=0,prior_artifacts_archived=summary['prior_artifacts_archived'],current_audit_archived=info['files_archived'],index_files=len(hashes)+1),ensure_ascii=False))
