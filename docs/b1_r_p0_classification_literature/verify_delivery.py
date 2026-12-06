"""Read-only consistency checks; no reruns, no solver imports."""
import csv,hashlib,json
from pathlib import Path
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
required=['corrected_inventory_classification.md','corrected_mixed_vs_single_results.csv','classification_tests_report.md',
 't12_revalidation_report.md','competitor_fulltext_review.csv','competitor_theorem_comparison.csv','literature_access_evidence.md',
 'revised_novelty_audit.csv','revised_contribution_boundary.csv','p0_acceptance_report.md','p0_readiness_gate.json','delivery_index.md','sha256_manifest.csv']
assert all((OUT/n).is_file() for n in required)
manifest=rows(OUT/'sha256_manifest.csv');assert len({r['path'] for r in manifest})==len(manifest)
for r in manifest:
    p=ROOT/r['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'],r['path']
    assert p.stat().st_size==int(r['bytes']),r['path']
gate=json.loads((OUT/'p0_readiness_gate.json').read_text(encoding='utf-8'))
results=rows(OUT/'corrected_mixed_vs_single_results.csv')
review=rows(OUT/'competitor_fulltext_review.csv')
assert len(results)==25 and len(review)==7
assert gate['CORRECTED_MIXED_ADVANTAGE_COUNT']==sum(r['strict_gain']=='True' for r in results)
assert gate['EQUAL_SERVICE_COST_ADVANTAGE_COUNT']==sum(r['strict_cost_advantage_at_equal_service']=='True' for r in results)
assert gate['FULLTEXT_REVIEW_COUNT']==sum(r['fulltext_status']=='FULLTEXT_REVIEWED' for r in review)
assert len(rows(OUT/'competitor_theorem_comparison.csv'))==42
assert len(rows(OUT/'revised_novelty_audit.csv'))==6
assert not gate['EXECUTION_AUTHORIZED'] and not gate['DUAL_CASE_CONFIGS_MODIFIED']
assert gate['HISTORICAL_FILES_UNCHANGED'] and gate['FROZEN_BTO_CORE_UNCHANGED']
assert gate['NEW_GUROBI_INITIALIZATIONS']==gate['NEW_OPTIMIZE_CALLS']==gate['ML_FITS']==0
print('PASS: 13 required deliverables, '+str(len(manifest))+' SHA256 entries, 25 parameter pairs, 7 literature rows, 42 comparisons, fail-closed gate')
