"""Read-only guards for frozen/history files and isolated task scope."""
import csv,hashlib,json,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
BASE='396e45a94188b3a10954333ec7ae895b4e121810'
ORIGINAL=Path('D:/chatgpt/供给侧BOM/prefab-bom-robust')
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def read_csv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def main():
    history=read_csv(ORIGINAL/'docs/b1_p1_prototype/history_before_sha256.csv')
    bad=[r['path'] for r in history if not Path(r['path']).is_file() or sha(Path(r['path']))!=r['sha256']]
    core=json.loads((ROOT/'docs/b1_r_integrated_research_audit/frozen_physical_core_identity.json').read_text(encoding='utf-8'))
    corebad=[r['path'] for r in core['core_files'] if sha(ROOT/r['path'])!=r['sha256']]
    math_ok=sha(ROOT/'docs/b1_architecture_refinement/02_refined_complete_model.md')==core['math_spec_sha256']
    allowed={
      '.gitattributes',  # Only the two P0/structural folders get byte-preserving attributes.
      'docs/b1_r_structural_theory_development/research.py',
      'docs/b1_r_structural_theory_development/evidence/mixed_vs_single_complete_boundary.csv',
      'docs/b1_r_structural_theory_development/theorem_counterexample_register.csv',
      'docs/b1_r_structural_theory_development/t1_flexibility_commitment_theory.md',
      'docs/b1_r_structural_theory_development/sha256_manifest.csv',
    }
    changed=subprocess.check_output(['git','diff','--name-only',BASE],cwd=ROOT,text=True).splitlines()
    untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=ROOT,text=True).splitlines()
    outside=[p for p in changed+untracked if p not in allowed and not p.startswith('docs/b1_r_p0_classification_literature/')]
    # Historical 221/35/213 records are covered by the full prior manifest and by
    # no tracked diff outside this explicit allow-list; no historical runner is invoked.
    result=dict(base_HEAD=BASE,current_branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),
      historical_manifest=str(ORIGINAL/'docs/b1_p1_prototype/history_before_sha256.csv'),historical_files=len(history),
      historical_mismatches=bad,HISTORICAL_FILES_UNCHANGED=not bad,
      core_code_identity=core['core_code_identity'],core_files=len(core['core_files']),core_mismatches=corebad,
      math_spec_unchanged=math_ok,FROZEN_BTO_CORE_UNCHANGED=not corebad and math_ok,
      tracked_changed_paths=changed,scope_violations=outside,DUAL_CASE_DIRECTORIES_UNCHANGED=not outside,
      PR22_BASE_OBJECT_UNCHANGED=subprocess.check_output(['git','rev-parse',BASE],cwd=ROOT,text=True).strip()==BASE)
    result['passed']=len(history)==20884 and not bad and not corebad and math_ok and not outside
    (OUT/'evidence/protection.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2));assert result['passed']
if __name__=='__main__':main()
