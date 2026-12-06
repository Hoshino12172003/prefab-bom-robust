"""Source graph analysis, targeted evidence and hash guards. No solver imports."""
import csv,hashlib,json,subprocess,concurrent.futures,urllib.request
from pathlib import Path
from collections import defaultdict
from pyxlsb import open_workbook
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def js(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def table(n,rr):
    with (OUT/n).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
def run():
    core=json.loads((ROOT/'docs/b1_r_integrated_research_audit/frozen_physical_core_identity.json').read_text(encoding='utf-8'))
    assert all(sha(ROOT/r['path'])==r['sha256'] for r in core['core_files'])
    assert sha(ROOT/'docs/b1_architecture_refinement/02_refined_complete_model.md')==core['math_spec_sha256']
    bad=[];old=rows(ROOT/'docs/b1_p1_prototype/history_before_sha256.csv')
    for r in old:
        if sha(Path(r['path']))!=r['sha256']:bad.append(r['path'])
    assert len(old)==20884 and not bad
    for manifest in ['docs/b1_p1_execution_extension/sha256_manifest.csv','docs/b1_r_second_round_closure/sha256_manifest.csv']:
        assert all(sha(ROOT/r['path'])==r['sha256'] for r in rows(ROOT/manifest))
    js('evidence/protection.json',dict(history_files=len(old),mismatches=bad,core_files=13,core_identity=core['core_code_identity'],baseline_HEAD=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),status=subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=no'],cwd=ROOT,text=True),passed=True))
    def pr(i):
        r=json.loads(subprocess.check_output(['gh','api',f'repos/Hoshino12172003/prefab-bom-robust/pulls/{i}'],cwd=ROOT));return dict(PR=i,head=r['head']['sha'],draft=r['draft'],merged=r['merged'],url=r['html_url'])
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:prs=list(pool.map(pr,range(17,22)))
    assert all(r['draft'] and not r['merged'] for r in prs) and prs[-1]['head']=='d028b004fabf0d158be4101f8451803b2daa0ad3'
    js('evidence/remote_PR_identity.json',prs)
    source=ROOT.parent/'2020_dataset_OfAutomotiveProductionNetwork.xlsb';assert sha(source)=='1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e'
    raw={}
    with open_workbook(str(source)) as b:
        for sn in ['products','BOM','demands']:
            with b.get_sheet(sn) as s:raw[sn]=[tuple(c.v for c in r) for r in s.rows(sparse=True)][1:]
    mats={r[0] for r in raw['products'] if not str(r[0]).startswith('VIN')}
    # Identify VIN by demand identity, not a naming assumption.
    vins={r[1] for r in raw['demands']};mats={r[0] for r in raw['products']}-vins
    graph=defaultdict(list);parent=defaultdict(set);lineage=defaultdict(list)
    for i,(p,c,q) in enumerate(raw['BOM'],2):
        if p!=c:graph[p].append((c,q));parent[c].add(p);lineage[c].append(i)
    def descendants(p,stack=()):
        assert p not in stack
        return {c for c,q in graph[p]}|{x for c,q in graph[p] for x in descendants(c,stack+(p,))}
    coverage={m:0 for m in mats}
    for v in vins:
        for m in descendants(v):
            if m in coverage:coverage[m]+=1
    evidence=[]
    for m in sorted(mats):
        pv=parent[m]&vins;pa=parent[m]&mats
        evidence.append(dict(material=m,direct_VIN_parents=len(pv),nonVIN_assembly_parents=len(pa),nonVIN_parent_ids=';'.join(sorted(pa)),covered_unit_orders=coverage[m],A_sharing=len(pv)>1,B_shared_bottom_to_different_assemblies=len(pa)>1,source='BOM!rows'+','.join(map(str,lineage[m][:12])),source_sha256=sha(source)))
    table('evidence/automotive_sharing.csv',evidence)
    js('evidence/bom_summary.json',dict(materials=len(mats),orders=len(vins),A_shared=sum(r['A_sharing'] for r in evidence),B_shared=sum(r['B_shared_bottom_to_different_assemblies'] for r in evidence),direct_source_sha256=sha(source)))
    compiled=json.loads((ROOT/'docs/b1_p1_prototype/automotive_source_compilation.json').read_text(encoding='utf-8'))
    js('automotive_semi_empirical_candidate.json',dict(identity='AUTOMOTIVE_BTO_SEMI_EMPIRICAL_CANDIDATE_20261206',scope='RAW_SOURCE_PLUS_EXPLICIT_DESIGN_PATCH_NOT_CALIBRATED',source_sha256=sha(source),compiled_source=compiled,design_patches=dict(order_release_rule='max(1,source_due-60-1)',release_sensitivity=['all_at_1','due_minus_1','at_due'],plan_mode='UPPER_RESEARCH_CHOICE_NOT_OBSERVED_FIXED',W=22,pre_quota=None,shared_storage_volume=None,shared_storage_capacity=None,flow_cost_coefficients=None,B=None,future_supply_quantities=None,risk_resource_calibration=None),readiness='BLOCK',paper_illustration_version='70/490 separate from raw294/2058; no global rescaling'))
    table('evidence/targeted_block_family_resolution.csv',[dict(parameter_id=r['parameter_id'],prior_status=r['admission_status'],resolution='EXPLICIT_DESIGN_FOR_MECHANISM_ONLY_AUTOMOTIVE_STILL_BLOCK' if r['admission_status']=='BLOCK' else 'RETAIN_APPLICABILITY_QUALIFICATION') for r in rows(ROOT/'docs/b1_r_second_round_closure/p0_parameter_source_audit.csv') if r['priority']!='P1' and r['admission_status'] in ['BLOCK','CONDITIONAL']])
    print('Historical guards, five PR identities and original BOM sharing evidence PASS')
if __name__=='__main__':run()
