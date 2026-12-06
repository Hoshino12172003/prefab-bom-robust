"""Read-only acceptance assertions over the complete audit and its immutable inputs."""
import ast,csv,hashlib,json,subprocess,sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode=True
O=Path(__file__).resolve().parent;R=O.parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
required=['joint_admission_report.md','independent_parameter_family_audit.csv','automotive_parameter_admission.csv','shared_bom_mechanism_coverage.csv','literature_fulltext_originality_review.csv','public_budget_applicability.md','final_theory_contribution_boundary.csv','formal_experiment_admission_matrix.csv','sha256_manifest.csv','delivery_index.md','joint_admission_gate.json','t12_conditions_revalidation.md']
assert all((O/p).is_file() for p in required)
manifest=rows(O/'sha256_manifest.csv')
assert len(manifest)==len({r['path'] for r in manifest})
assert all(sha(R/r['path'])==r['sha256'] and (R/r['path']).stat().st_size==int(r['bytes']) for r in manifest)
actual={p.relative_to(R).as_posix() for p in O.rglob('*') if p.is_file() and p.name!='sha256_manifest.csv' and '__pycache__' not in p.parts}
assert actual=={r['path'] for r in manifest}
m=rows(O/'parameter_leaf_family_mapping.csv');f=rows(O/'independent_parameter_family_audit.csv')
assert len(m)==7813 and len({r['parameter_id'] for r in m})==7813
assert len(f)==39 and set(r['family_id'] for r in m)==set(r['family_id'] for r in f)
assert set(r['source_class'] for r in m+f)=={'D'}
assert sum(int(r['numeric_leaf_count']) for r in f)==7813
assert all(sum(r['family_id']==z['family_id'] for r in m)==int(z['numeric_leaf_count']) for z in f)
assert all(r['numerical_DOI']==r['numerical_page_table_equation']=='NULL' for r in f)
assert len(rows(O/'shared_bom_mechanism_coverage.csv'))==24
cut=rows(O/'static_baseline_cut_certificates.csv')
assert sorted(int(r['primary_service_value_proved']) for r in cut)==[2,2,3]
assert all(r['mixed_strict_service_advantage_possible']=='False' and r['warehouse_scarcity_tested']=='False' and r['KIT_scarcity_tested']=='False' for r in cut)
assert all(r['fulltext_status']=='BLOCK' and r['technical_review_complete']=='False' for r in rows(O/'literature_fulltext_originality_review.csv'))
prior=rows(R/'docs/b1_r_p0_classification_literature/revised_contribution_boundary.csv');new=rows(O/'final_theory_contribution_boundary.csv')
assert len(prior)==len(new) and all(all(a[k]==b[k] for k in a) for a,b in zip(prior,new))
gate=read(O/'joint_admission_gate.json');matrix=rows(O/'formal_experiment_admission_matrix.csv')
assert len(matrix)==6 and gate['decisions']=={r['admission_item']:r['status'] for r in matrix}
assert set(gate['decisions'].values())<={'GO','CONDITIONAL_GO','BLOCK'}
assert gate['decisions']['FORMAL_EXPERIMENT_READINESS']=='BLOCK' and gate['EXECUTION_AUTHORIZED'] is False
assert all(gate[k]==0 for k in ['NEW_GUROBI_INITIALIZATIONS','NEW_OPTIMIZE_CALLS','ML_FITS','FORMAL_EXPERIMENTS_RUN'])
assert not gate['originality_upgrade'] and not gate['FINAL_SCHEME_FROZEN'] and not gate['merge_authorized']
for dirname in ['b1_r_dual_case_parameterization','b1_r_p0_classification_literature']:
    assert all(sha(R/r['path'])==r['sha256'] for r in rows(R/'docs'/dirname/'sha256_manifest.csv'))
for r in rows(O/'evidence/external_source_sha256.csv'):assert sha(Path(r['path']))==r['sha256']
# Ensure audit scripts contain no solver/ML imports or invocation, even inside inactive code.
for p in O.glob('*.py'):
    for n in ast.walk(ast.parse(p.read_text(encoding='utf-8'))):
        if isinstance(n,ast.Import):assert not any(a.name.split('.')[0] in {'gurobipy','sklearn','torch','scipy'} for a in n.names)
        if isinstance(n,ast.ImportFrom):assert (n.module or '').split('.')[0] not in {'gurobipy','sklearn','torch','scipy'}
        if isinstance(n,ast.Call):assert not (isinstance(n.func,ast.Attribute) and n.func.attr in {'optimize','fit','partial_fit','fit_transform'})
base=gate['base_PR24_HEAD']
changed=subprocess.check_output(['git','diff',base,'--name-only'],cwd=R,text=True).splitlines()
untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=R,text=True).splitlines()
assert all(p.startswith('docs/b1_r_joint_admission_audit/') for p in changed+untracked)
print(f'PASS: {len(manifest)} hashes; 7813 leaves / 39 families; 3 cut certificates; 6 bounded decisions; PR23/24 unchanged; execution false')
