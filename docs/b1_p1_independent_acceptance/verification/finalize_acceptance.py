"""Seal the independent review after read-only checks; no authorization edits."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1];P1=ROOT/'docs/b1_p1_prototype'
sys.path[:0]=[str(ROOT/'src'),str(Path(__file__).resolve().parent)];sys.dont_write_bytecode=True
from read_only_audit import digest,snapshot
from prefab_b1_p1.execution import code_identity


def load(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
def js(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def table(name,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


if __name__=='__main__':
    h=load('hash_verification.json');tests=load('independent_test_replay.json');finite=load('finite_reference_audit.json')
    raw=load('independent_automotive_raw_comparison.json');calls=load('solver_call_budget_audit.json')
    assert h['passed'] and tests['passed'] and finite['all_passed'] and raw['status'].startswith('PASS')
    assert tests['B1_tests']+tests['B0_tests']+tests['B1R_tests']==170
    assert calls['original_total']==213 and calls['stage_original_counts']=={'GATE_1':44,'GATE_2_CORE':169}
    authpath=P1/'execution_authorization.json';authorization=json.loads(authpath.read_text(encoding='utf-8'))
    assert authorization['execution_authorized'] is False and digest(authpath)==h['authorization_sha256']
    rows=list(csv.DictReader((P1/'sha256_manifest.csv').open(encoding='utf-8-sig')))
    bad=[r['path'] for r in rows if digest(ROOT/r['path'])!=r['sha256']]
    assert not bad
    before=load('git_before.json');after=snapshot()
    def outside(line):return not line[3:].startswith('docs/b1_p1_independent_acceptance/')
    assert before['HEAD']==after['HEAD'] and before['branch']==after['branch']
    assert {r for r in before['status_porcelain'].splitlines() if outside(r)}=={r for r in after['status_porcelain'].splitlines() if outside(r)}
    js('git_after.json',after)
    baseline_files=['docs/b1_architecture_refinement/02_refined_complete_model.md',
        'docs/b1_architecture_refinement/03_symbols_and_formula_index.md',
        'docs/b1_architecture_refinement/04_T1_inventory_resource_thresholds.md',
        'docs/b1_architecture_refinement/05_T2_BOM_spatiotemporal_bounds.md',
        'docs/b1_architecture_refinement/06_T3_risk_criticality_migration.md',
        'docs/b1_architecture_refinement/07_complete_uncertainty_interface.md',
        'docs/b1_p1_prototype/validation_task_manifest.json','docs/b1_p1_prototype/execution_authorization.json']
    js('baseline_version_identity.json',dict(branch=after['branch'],HEAD=after['HEAD'],
        identity_type='CONTENT_HASH_PINNED_UNCOMMITTED_CANDIDATE_NOT_GIT_FROZEN_RELEASE',
        schema_version='B1-P1-0.1',formula_version='B1R.01-B1R.39',code_sha256=code_identity(),
        sources=[dict(path=p,sha256=digest(ROOT/p)) for p in baseline_files],
        case_protocol_model_identities_checked=35,source_changed=False))
    # Explicitly audit the coefficient restriction without generating new cases.
    manifest=json.loads((P1/'validation_task_manifest.json').read_text(encoding='utf-8'));kernels=[]
    for t in manifest['tasks']:
        d=json.loads((P1/t['case_file']).read_text(encoding='utf-8'))['instance']
        for a in d['activities']:
            if a['phase']=='PRE':
                for r,kernel in a['resources'].items():kernels.append(dict(instance_id=t['id'],activity=a['id'],resource=r,kernel=kernel))
    js('total_quota_coefficient_audit.json',dict(implemented_relation='bar_k_hat=sum_offset k',
        formal_relation='B1R.07 allows independently specified bar_k',
        all_frozen_pre_kernels_single_offset=all(len(r['kernel'])==1 for r in kernels),kernel_records=len(kernels),
        restriction='Current35 fit; general occupation-time vs throughput quota requires declared equality or audited auxiliary encoding',
        symbolic_counterexample='k0=k1=1;dailyC=1;formal bar_k=1,total=1 allows1job; tied coefficient2 with same total excludes1job',
        existing_inputs_modified=False))
    findings=[
    ('A01','HIGH','FIXED_POLICY_INTERFACE','build_direct ignores accepted fixed_terminal; only build_case applies it','contract_counterexamples.json;schema.py;direct.py;synthetic.py',
     'Gate1 safe only via frozen wrapper and no fixed_terminal cases; future general fixed-policy evaluation blocked','Unify apply-or-reject semantics in a separately approved repair; regression both entries'),
    ('A02','HIGH','SCENARIO_Q_CERTIFICATION','maxmin returns achieved S, not all scenario-optimal Q; exact(2,2) witness vs true(2,3)','contract_counterexamples.json;finite_reference_audit.json;execution.py',
     '213 valid for lex/projection targets, insufficient for per-scenario Q numerical certificate','Keep claims narrow; separately review8 existing-risk objective queries before numerical T3 Q claims'),
    ('A03','HIGH','STAGED_EXECUTION_GUARD','Per-instance budget only; no persistent cross-task gate/global ledger/dedup; one protocol SHA in authorization','execution.py;cli.py;solver_call_budget_audit.json',
     'No auto213 run; Gate1 requires scoped one-time authorization records and external reviewed task ledger','Prepare versioned authorization/ledger under later permission; no change now'),
    ('A04','MEDIUM','MISMATCH_STOP_TIMING','Range mismatch is compared after membership, not immediately after range extrema','execution.py::policy_set_queries/execute_authorized',
     'Hard per-instance cap remains; automatic Gate2 stop behavior not fully protocol-aligned','Check expected range before membership in a later approved repair'),
    ('A05','MEDIUM','TEST_EVIDENCE','8 representative narrow tests including target-table multiplicity and singleton mocks','test_evidence_limitations.csv',
     'Not fake tests; new exhaustive35 supplies independent values/sets, not real SDK validation','Preserve distinctions; actual objective locks/status/resource behavior belong to authorized solver gate'),
    ('A06','MEDIUM','MODEL_SCOPE','BTO only; PRE resource net/dedicated; fixed intraday event order; no normal locked cohorts','mathematical_code_traceability.csv',
     'Valid declared subdomain, not full normal scheduling or MTS completion','Maintain explicit scope; do not infer physical position advantage from arbitrary event convention'),
    ('A07','HIGH','AUTOMOTIVE_NUMERIC_DATA','release/plan interpretation/prep resources/cost/storage/risk/source quantity gaps','independent_automotive_raw_comparison.json;old compilation_gaps',
     'Raw source compilation PASS; complete automotive solve still BLOCK','Freeze sourced or openly parametric assumptions later; no automatic filling'),
    ('A08','HIGH','NOVELTY','T1/T3 novelty and core main-text gaps remain UNKNOWN; T2 witness classical','docs/b1_architecture_refinement/core_fulltext_status.csv',
     'Not a blocker to scoped micro validation; blocks originality claim','No novelty upgrade; no new algorithm implemented'),
    ('A09','MEDIUM','REAL_SDK','No real SDK/license/logging/MPS/status/memory behavior tested','independent_test_replay.json',
     'Gate1 is precisely the candidate place for authorized limited live validation','Do not claim mocked certification equals executed Gurobi certification'),
    ('A10','LOW','REDUNDANT_CALLS','8 empty-X membership solves add no new terminal-policy information','solver_call_budget_audit.json',
     '213 arithmetic still correct; not duplicate experimental samples','Retain frozen budget here; optional future simplification only via review'),
    ('A11','MEDIUM','FIRST_STAGE_FIXATION','fix_terminal_policy fixes X, not full q/J/timing; terminal sufficiency is conditional','decision_extension_compatibility.md;execution.py',
     'Q compatible under current no-memory assumptions; costs/trajectory comparisons need stronger fixation','Separate FIX_X and FIX_ALL_PRE before future extensions'),
    ('A12','MEDIUM','TOTAL_QUOTA_INTERFACE','Window quota coefficient tied to sum of daily occupation kernel; independent bar_k not native','total_quota_coefficient_audit.json;B1R.07;direct.py',
     'All35 current PRE kernels single-offset; generic multi-day throughput quota conditional','Declare tie/units, prove auxiliary encoding, or add independent coefficient in separate approved version')]
    table('independent_findings.csv',[dict(issue_id=i,severity=s,scope=c,finding=f,evidence=e,gate_effect=g,recommendation=a,
        status='OPEN_OR_EXPLICIT_CONDITION_NO_CODE_CHANGED') for i,s,c,f,e,g,a in findings])
    gate=dict(audit_date='2026-12-04',timezone='Asia/Shanghai',
        INDEPENDENT_REVIEW_CONCLUSION='CONDITIONAL_PASS',
        BASELINE_IDENTITY_VERIFIED=True,HISTORICAL_FILES_UNCHANGED=True,STATIC_TESTS_VERIFIED=True,
        FORMULATION_CODE_CONSISTENCY='CONDITIONAL_PUBLIC_FIXED_POLICY_INTERFACE_AND_QUOTA_COEFFICIENT_SCOPE',
        INFORMATION_STRUCTURE_VALID='PASS_TWO_STAGE_FULL_PATH_REVELATION_DECLARED',
        PHYSICAL_FLOW_VALID='PASS_FOR_FROZEN_BTO_FIXED_EVENT_DEDICATED_RESOURCE_DOMAIN',
        SMALL_INSTANCE_PROTOCOL_VALID='CONDITIONAL_LEX_TARGETS_VALID_SCENARIO_Q_SOLVER_CERT_GAP',
        B0_REGRESSION_STATUS='CONDITIONAL_SPECIAL_CASE_NO_FULL_DOMAIN_EQUIVALENCE_REQUIRED_OR_CLAIMED',
        SOLVER_CALL_BUDGET_VALID='ORIGINAL213_ARITHMETIC_PASS_FULL_Q_MECHANISM_PROPOSAL_NOT_AUTHORIZED',
        DECISION_EXTENSION_COMPATIBILITY='CONDITIONAL_REQUIRES_FIXED_POLICY_AND_EVALUATOR_ADAPTERS',
        NOVELTY_STATUS='NOVELTY_UNKNOWN',EXECUTION_AUTHORIZED=False,GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0,
        original_delivery_files_checked=193,historical_files_checked=20884,no_solver_tests_replayed=170,
        independent_micro_instances_checked=35,independent_MICRO_expectations_match=True,
        gate1=dict(status='ELIGIBLE_TO_REQUEST_SCOPED_AUTHORIZATION_WITH_ADMINISTRATIVE_CONDITIONS',
                   instances=12,max_calls=44,order=calls['gate1_order'],execution_authorized=False,
                   conditions=['ONLY_FROZEN_CLI_BUILD_CASE_PATH','ONE_ATTEMPT_PER_MANIFEST_TASK_UNLESS_SEPARATE_REVIEW',
                               'VERSIONED_AUTH_RECORDS_AND_REVIEWED_GLOBAL44_LEDGER','STOP_ON_UNCERTIFIED_OR_UNEXPECTED_RESULT',
                               'STOP_AFTER_GATE1_NO_AUTOMATIC_GATE2']),
        gate2=dict(status='NOT_RELEASED_PENDING_GATE1_ACCEPTANCE_AND_PROTOCOL_GAP_CLOSURE',original_instances=23,
                   original_calls=169,proposed_additional_Q_calls=8,proposed_max_calls=177,
                   extension_implemented=False,extension_authorized=False,execution_authorized=False),
        gate3=dict(status='RESULT_REVIEW_ONLY_NOT_AUTOMATIC',max_calls=0,Gurobi_initializations=0),
        original_complete_call_budget=213,proposed_mechanism_complete_budget=221,
        proposed_budget_is_not_a_change_to_frozen_protocol=True,
        formal_model_frozen=False,formal_experiment_authorized=False,post_review_protected_delivery_hashes_match=True,
        authorization_file_unchanged=True,current_branch=after['branch'],current_HEAD=after['HEAD'],
        tracked_or_preexisting_work_outside_review_directory_changed=False,
        protected_sha_manifest_not_changed=True,source_code_not_changed=True,PR_merged=False)
    js('independent_acceptance_gate.json',gate)
    js('post_review_integrity.json',dict(delivery_manifest_entries_rechecked=len(rows),mismatches=bad,
        original_delivery_manifest_sha256=digest(P1/'sha256_manifest.csv'),authorization_sha256=digest(authpath),
        authorization_false=True,Git_outside_review_directory_unchanged=True,original_source_or_data_written=False,
        historical_full_hash_scan=load('hash_verification.json')['checks'][1]))
    # Hash this review's outputs without recursively hashing its own manifest.
    own=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='review_sha256_manifest.csv']
    table('review_sha256_manifest.csv',[dict(path=p.relative_to(ROOT).as_posix(),sha256=digest(p),bytes=p.stat().st_size) for p in sorted(own)])
    print(json.dumps(dict(conclusion=gate['INDEPENDENT_REVIEW_CONCLUSION'],deliverables=len(own),tests=170,instances=35,
                         original_calls=213,gate1_max=44,gate2_core=169,proposed_Q_extension=8,
                         execution_authorized=False,Gurobi_initializations=0,optimize_calls=0),indent=2))
