"""Read-only delivery validation; no source extraction or optimization reruns."""
import csv,gzip,hashlib,json
from pathlib import Path
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
required=['dual_case_research_design.md','automotive_data_inventory.csv','automotive_parameter_evidence.csv',
 'automotive_unresolved_parameters.csv','parameterized_bom_evidence.csv','parameterized_bom_derivation.csv',
 'literature_parameter_extraction.csv','economic_parameter_design.md','risk_parameter_design.md',
 'parameterized_case_dual_product.json','parameterized_case_multilevel.json','parameterized_case_three_product.json',
 'automotive_candidate_manifest.json','parameter_validation_report.md','case_readiness_gate.json','delivery_index.md','sha256_manifest.csv']
assert all((OUT/p).is_file() for p in required)
manifest=rows(OUT/'sha256_manifest.csv');assert len({r['path'] for r in manifest})==len(manifest)
for r in manifest:
    p=ROOT/r['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'] and p.stat().st_size==int(r['bytes']),r['path']
gate=json.loads((OUT/'case_readiness_gate.json').read_text(encoding='utf-8'))
assert not gate['EXECUTION_AUTHORIZED'] and not gate['FORMAL_PARAMETER_SCHEME_FROZEN']
assert gate['P0_FILES_UNCHANGED'] and not gate['P0_ORIGINALITY_REASSESSMENT_PERFORMED']
assert gate['AUTOMOTIVE_BLOCK_COUNT']==37 and gate['AUTOMOTIVE_REAL_PARAMETER_COVERAGE'] is None
ev=rows(OUT/'parameterized_bom_evidence.csv')
assert len(ev)==gate['PARAMETERIZED_PARAMETER_TRACEABILITY']['total']
assert sum(r['validation_status']=='DESIGN' for r in ev)==gate['DESIGN_PARAMETER_COUNT']
assert sum(r['validation_status']=='PASS_DERIVATION' for r in ev)==gate['DERIVED_PARAMETER_COUNT']
assert len(rows(OUT/'automotive_data_inventory.csv'))==12
assert len(rows(OUT/'evidence/inherited_114_parameter_families.csv'))==114
a=json.loads((OUT/'automotive_candidate_manifest.json').read_text(encoding='utf-8'))
assert all(v is None for v in a['unresolved_BTO_parameter_assignments'].values())
snap=OUT/a['snapshot'];assert hashlib.sha256(snap.read_bytes()).hexdigest()==a['snapshot_sha256']
with gzip.open(snap,'rt',encoding='utf-8') as f:raw=json.load(f)
assert len(raw['tables']['demands'])==28000 and len(raw['tables']['BOM'])==87059
assert gate['NEW_GUROBI_INITIALIZATIONS']==gate['NEW_OPTIMIZE_CALLS']==gate['ML_FITS']==0
print(f'PASS: 17 required deliverables, {len(manifest)} SHA256 entries, 3 static cases, {len(ev)} numeric provenance records, P0 retained and fail-closed gate')
