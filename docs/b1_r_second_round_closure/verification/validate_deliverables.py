"""Admission artifact checks, not a solver or repeat historical numerical certification."""
import csv,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
def rows(name):return list(csv.DictReader((OUT/name).open(encoding='utf-8-sig')))
def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
checks=[]
def check(name,test):
    assert test,name
    checks.append(dict(check=name,passed=True))
r=rows('p0_parameter_source_audit.csv');p=read('verification/parameter_summary.json')
check('all_139_unique_families_preserved',len(r)==len({x['parameter_id'] for x in r})==139)
check('P0_P1_complete_partition',sum(p['PARAMETER_PRIORITY_DISTRIBUTION'].values())==139)
check('five_independent_source_states',all(all(k in x for k in ['A_file_sha_verified','B_numeric_value_located','C_units_semantics_verified','D_current_BTO_applicable','E_case_calibrated_or_independently_validated']) for x in r))
check('55_SHA_not_calibrated_55',p['A_file_sha_verified']==55 and p['calibrated_coverage'] is None)
check('unknown_costs_not_filled',all(x['candidate_numeric_BTO_assignment']=='NULL' for x in r))
check('legacy_cost_aliases_not_active_BTO_costs',all(x['priority']=='P1' for x in r if x['parameter_id'] in ['ALPHA','BETA','LABOR23']))
e=read('verification/enumeration_summary.json');ind=read('verification/independent_recourse_checks.json')
check('complete_tiny_policy_enumeration',e['cases']==8 and e['feasible_policy_rows']==56 and e['includes_unconverted_kits_and_overstock'])
check('independent_shipments_match_all_Q',ind['passed'] and ind['scenario_checks']==112)
check('no_posthoc_positive_only_examples',len(rows('m3_counterexamples.csv'))>=3 and len(rows('m3_positive_examples.csv'))>=3)
check('all_required_22_top_level_deliveries',len([p for p in OUT.glob('*.*')])==22)
check('all_history_matches',read('verification/history_integrity.json')['passed'])
frozen=json.loads((ROOT/'docs/b1_r_integrated_research_audit/frozen_physical_core_identity.json').read_text(encoding='utf-8'))
check('current_core_matches_frozen_13_file_identity',len(frozen['core_files'])==13 and all(hashlib.sha256((ROOT/x['path']).read_bytes()).hexdigest()==x['sha256'] for x in frozen['core_files']))
check('math_spec_matches_frozen_identity',hashlib.sha256((ROOT/'docs/b1_architecture_refinement/02_refined_complete_model.md').read_bytes()).hexdigest()==frozen['math_spec_sha256'])
d=read('second_round_go_no_go.json')
check('three_gates_not_aggregate_pass',d['P0_PARAMETER_GATE']=='NO_GO' and d['LITERATURE_GATE']=='CONDITIONAL_GO' and d['DECISION_THEORY_GATE']=='CONDITIONAL_GO')
check('novelty_not_promoted',d['NOVEL_DECISION_PROPERTY']=='NOT_SUPPORTED' and 'UNKNOWN' in d['REGRET_METHOD_NOVELTY_STATUS'])
check('zero_solver_and_ML_authorization',d['NEW_GUROBI_INITIALIZATIONS']==d['NEW_OPTIMIZE_CALLS']==d['ML_FITS']==0 and d['EXECUTION_AUTHORIZED'] is False)
manifest=rows('sha256_manifest.csv')
check('delivery_hashes_match',all(hashlib.sha256((ROOT/x['path']).read_bytes()).hexdigest()==x['sha256'] for x in manifest))
(OUT/'verification/delivery_check_results.json').write_text(json.dumps(dict(checks=checks,passed=True,GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0),ensure_ascii=False,indent=2),encoding='utf-8')
print(f'{len(checks)} artifact checks PASS; solver initializations/optimize/ML=0')
