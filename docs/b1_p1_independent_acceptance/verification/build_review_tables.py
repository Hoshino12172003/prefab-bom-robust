"""Build evidence tables and proposed gate schedule; never edit frozen artifacts."""
import ast
import csv
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1];P1=ROOT/'docs/b1_p1_prototype'
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
from prefab_b1_p1.synthetic import build_case
from prefab_b1_p1.execution import code_identity,scaled

GATE1={'no_risk','multilevel','shared_component','multi_input_output','window_0','window_1','T1_base',
       'BTO_release','locked_release','hard_storage_infeasible','plan_FIXED','plan_UPPER'}


def table(name,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def loc(path,needle):
    rows=(ROOT/path).read_text(encoding='utf-8').splitlines()
    return path+':'+str(next(i for i,r in enumerate(rows,1) if needle in r))


def js(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':
    manifest=json.loads((P1/'validation_task_manifest.json').read_text(encoding='utf-8'))
    finite=json.loads((OUT/'finite_reference_audit.json').read_text(encoding='utf-8'))
    reference={r['instance_id']:r['computed'] for r in finite['instances']}
    identities=[];calls=[];instances=[];proposals=[]
    def add(task,kind,objective,target,status,policy=None,coordinate='',direction='',scale=1):
        i=len(calls)+1
        calls.append(dict(call_id=f'F{i:03d}',origin='EXISTING_FROZEN_213',instance_id=task['id'],
            planned_gate='GATE_1' if task['id'] in GATE1 else 'GATE_2_CORE',
            model_variant='BASE_SHARED_PRE_ALL_SCENARIOS' if kind=='PRIMARY_SERVICE' else 'FIX_PRIMARY' if kind=='SECONDARY_PREP_COST' else 'FIX_PRIMARY_AND_PREP_COST'+('_FIX_CANDIDATE_X' if kind=='JOINT_MEMBERSHIP' else ''),
            objective_layer=kind,objective=objective,coordinate=coordinate,direction=direction,
            candidate_policy=json.dumps(policy,sort_keys=True) if policy is not None else '',
            expected_status=status,expected_exact_objective=target if target is not None else 'NULL',
            objective_scale=str(scale),expected_scaled_objective=str(F(target)*scale) if target is not None else 'NULL',
            required_certification='OPTIMAL+gap0+original_exact_rows+fixed_layers+objective_bound' if status=='OPTIMAL' else 'INFEASIBLE; no fabricated zero service',
            independent_comparison='finite_reference_audit.json full physical-event enumeration; pre-frozen hand target',
            failure_stop='STOP_GATE_ON_IDENTITY_ERROR_UNCERTIFIED_TARGET_RANGE_OR_JOINT_SET_MISMATCH; no automatic retry',
            model_sha256=task['model_sha256'],protocol_file=task['protocol_file'],execution_authorized=False))
    for task in manifest['tasks']:
        c=json.loads((P1/task['case_file']).read_text(encoding='utf-8'));d=c['instance'];e=c['expected'];a=reference[task['id']]
        model=build_case(c);assert model.fingerprint()==task['model_sha256']
        protocol=json.loads((P1/task['protocol_file']).read_text(encoding='utf-8'));assert protocol['expected']==e
        start=len(calls)
        add(task,'PRIMARY_SERVICE','max eta',a['service'],'OPTIMAL' if a['feasible'] else 'INFEASIBLE',scale=scaled(model.objectives[0][1])['scale'])
        redundant=0
        if a['feasible']:
            add(task,'SECONDARY_PREP_COST','min same C_prepare',a['cost'],'OPTIMAL',scale=scaled(model.objectives[1][1])['scale'])
            for s in sorted(a['terminal_ranges']):
                for direction,index in [('min',0),('max',1)]:
                    add(task,'TERMINAL_RANGE',direction+' X['+s+']',a['terminal_ranges'][s][index],'OPTIMAL',coordinate=s,direction=direction)
            keys=sorted(a['terminal_ranges']);members={json.dumps(p,sort_keys=True) for p in a['terminal_policies']}
            for values in product(*(range(a['terminal_ranges'][s][0],a['terminal_ranges'][s][1]+1) for s in keys)):
                policy=dict(zip(keys,values));feasible=json.dumps(policy,sort_keys=True) in members
                add(task,'JOINT_MEMBERSHIP','min 0',0 if feasible else None,'OPTIMAL' if feasible else 'INFEASIBLE',policy=policy)
            if not keys:redundant=1 # empty-X membership repeats an already certified feasible model
        count=len(calls)-start
        assert count==task['max_optimize_calls']==protocol['max_calls_per_instance']
        identities.append(dict(instance_id=task['id'],model_sha256=model.fingerprint(),code_sha256=code_identity(),
                               frozen_call_budget=count,redundant_empty_membership=bool(redundant),protocol_matches_case=True))
        concerns=[]
        if task['id'].startswith('T3_'):concerns.append('SCENARIO_Q_NOT_MAXIMIZED_IN_213; parent wrapper required for fixed policy')
        if task['id'].startswith('B0_'):concerns.append('nominal local mapping only; no U0 or full-domain equivalence')
        if task['id']=='T1_general_resource_interval':concerns.append('tests a+b+x source row only; not every signed interval case')
        if task['id']=='T1_star':concerns.append('one active family per risk; not simultaneous multiple-family service')
        if task['id']=='shared_component':concerns.append('terminal policy is empty; output allocation multiplicity is recourse, not first-stage multiplicity')
        if task['id'] in ('window_0','window_1','window_2'):concerns.append('one-day acquisition breakpoint, not all20/21/22 negative cases')
        if task['id']=='nonzero_exposure':concerns.append('synthetic day0 supply0, not a real opportunity calendar')
        if task['id']=='hard_storage_infeasible':concerns.append('boundary infeasible; not all dynamic hard-storage conflicts')
        if task['id']=='history':concerns.append('late history retained; initial raw=0 here; normal+history simultaneous competition covered only unit tests')
        if task['id']=='T2_integer_triangle':concerns.append('classical integer witness; no new separator or LP solve')
        instances.append(dict(instance_id=task['id'],purpose=e['derivation'],model_mechanism=';'.join(sorted({x['kind'] for x in d['activities']})),
            W=d['W'],H=d['H'],states=len(d['states']),activities=len(d['activities']),scenarios=len(d['scenarios']),
            normal_stock=sum(s['initial'] for s in d['states']),historical_lots=len(d['history']),
            budget=d['budget'],plan_mode=d['plan_mode'],order_mode=d['order_mode'],
            frozen_service=e['service'],independent_service=a['service'],frozen_cost=e['cost'],independent_cost=a['cost'],
            frozen_feasibility=e['feasible'],independent_feasibility=a['feasible'],
            independent_terminal_policies=json.dumps(a['terminal_policies'],sort_keys=True),
            independent_terminal_ranges=json.dumps(a['terminal_ranges'],sort_keys=True),
            independently_computed_scenario_Q=json.dumps(a['scenario_Q']),
            independent_basis='NEW_BOUNDED_PHYSICAL_EVENT_ENUMERATION_NO_PROTOTYPE_REFERENCE_OR_MATRIX_USED',
            future_certificate='exact original rows; primary+secondary; full projected terminal policy set; INFEASIBLE stays NULL',
            boundary_and_limitations='; '.join(concerns) or 'finite BTO/ex-ante event order/dedicated preparation-resource domain only',
            ability_to_detect='source/consumption/completion/cost/resource/order/recourse errors within these frozen micro data; not every generic extension',
            only_solver_internal_consistency=False,audit_result='INDEPENDENT_TARGETS_MATCH',original_call_budget=count,
            planned_gate='GATE_1' if task['id'] in GATE1 else 'GATE_2'))
        if task['id'].startswith('T3_'):
            for index,omega in enumerate(d['scenarios']):
                proposals.append(dict(proposed_call_id=f'Q{len(proposals)+1:03d}',origin='REVIEW_PROPOSAL_NOT_FROZEN_NOT_AUTHORIZED',
                    instance_id=task['id'],planned_gate='GATE_2_Q_EXTENSION',scenario_id=omega['id'],
                    model_variant='SAME_ALL_SCENARIO_BLOCKS; GIVEN_X; FIX_ETA_VSTAR; FIX_CPRE_CSTAR; MAX_SELECTED_SCENARIO_SERVICE',
                    objective='max S['+omega['id']+']',expected_status='OPTIMAL',expected_exact_objective=a['scenario_Q'][index],
                    fixed_policy=json.dumps(d['fixed_terminal'],sort_keys=True),
                    parent_model_sha256=task['model_sha256'],required_certification='OPTIMAL+gap0+original exact rows+given X+fixed cost/service+objective bound',
                    independent_comparison='new independent finite enumeration plus source T3 formula',
                    preconditions='terminal sufficiency; scenario-separable recourse; no prep carry-memory; same given X; no full first-stage redesign',
                    implementation_status='NOT_IMPLEMENTED; requires separately reviewed extension and new code/protocol identities',
                    failure_stop='STOP_GATE; no automatic budget extension',execution_authorized=False))
    assert len(calls)==manifest['total_call_budget']==213
    table('staged_solver_call_manifest.csv',calls);table('proposed_T3_Q_call_extension.csv',proposals)
    table('small_instance_independent_audit.csv',instances);table('model_identity_audit.csv',identities)
    stages={g:sum(r['planned_gate']==g for r in calls) for g in ('GATE_1','GATE_2_CORE')}
    kinds={k:sum(r['objective_layer']==k for r in calls) for k in ('PRIMARY_SERVICE','SECONDARY_PREP_COST','TERMINAL_RANGE','JOINT_MEMBERSHIP')}
    js('solver_call_budget_audit.json',dict(original_total=213,stage_original_counts=stages,layer_counts=kinds,
        original_instances=35,gate1_instances=sum(r['id'] in GATE1 for r in manifest['tasks']),
        gate1_order=[r['id'] for r in manifest['tasks'] if r['id'] in GATE1],
        gate2_order=[r['id'] for r in manifest['tasks'] if r['id'] not in GATE1],
        gate3_optimize_calls=0,proposed_Q_extension=len(proposals),proposed_Q_extension_already_authorized=False,
        proposed_gate2_with_Q=stages['GATE_2_CORE']+len(proposals),proposed_complete_max_calls=213+len(proposals),
        environment_budget_if_Q_queries_reuse_parent_sessions=35,
        redundant_empty_policy_membership=sum(r['redundant_empty_membership'] for r in identities),
        duplicate_call_ids=len(calls)-len({r['call_id'] for r in calls}),
        existing_execution_does_not_enforce_global_gate_or_prevent_repeated_fresh_output_runs=True,
        original_code_protocol_authorization_unchanged=True))
    # Exact source references and declared scope, rather than copying prior PASS.
    modules=[
    ('M01','多产品多级BOM','one q consumes full b- vector, completion produces full b+ vector','direct.py','def net_at','PASS_IN_DECLARED_DOMAIN','multi_input_output;multilevel','No output duplication; zero cycles excluded'),
    ('M02','共享组件与专用用途','scenario-specific consumption of common free stock; fixed transformation output classes','direct.py','for s, coef in acts[aid][\'inputs\']','PASS_IN_DECLARED_DOMAIN','shared_component;T1_*;T3_*','Actual raw case lacks bottom common-to-multiple-assembly mapping'),
    ('M03','正常与准备生产资源竞争','PRE dedicated/net C and quota; no endogenous normal preparation schedule','direct.py','def capacities','CONDITIONAL_DEDICATED_RESOURCE_ASSUMPTION','T1_base;unit shared-resource tests','Do not call gross normal capacity residual capacity'),
    ('M04','MTS分配','BTO-only schema rejects MTS','schema.py',"d['order_mode'] != 'BTO'",'NOT_IMPLEMENTED_EXPLICIT_SCOPE','test_MTS_rejected','No MTS allocation proof; not a bug in approved BTO scope'),
    ('M05','共同库容','physical group sum F+locked; reveal N+X; PRE J dedicated','direct.py',"storage('POST', w, 'REVEAL'",'PASS_IN_DECLARED_DOMAIN','hard_storage_infeasible;locked common-cap unit tests','Fixed intra-day event order matters with tight storage'),
    ('M06','准备窗口','-W..0; complete operation/resource support before reveal','direct.py','last_usage = max','PASS_IN_DECLARED_DOMAIN','window_0/1/2;B0_map_*','W elapsed time; W+1 labels; not real enterprise W'),
    ('M07','计划模式','sum same-day flow =plan or <=plan by global mode','direct.py',"m.row(f'plan|",'PASS_MODES_SEPARATE','plan_FIXED;plan_UPPER','Raw planned_flow meaning still unknown'),
    ('M08','提前期和拓扑','completion=start+lead; arrivals before zero DAG; explicit PRE/POST order','direct.py','def timeline','CONDITIONAL_FIXED_EVENT_DOMAIN','multilevel;B0_map_*;positive-lead unit tests','No complete equivalence to arbitrary intraday split-batch scheduling'),
    ('M09','库存守恒','J and F equal previous+arrivals-input-delivery','direct.py',"m.row(f'post_balance",'PASS_IN_DECLARED_DOMAIN','all independent35 plus negative tests','No evidence of repeated material within approved cases'),
    ('M10','预算费用','PRE flow cost +h*J*delta +g*q*lead; same secondary cost','direct.py',"m.row('budget'",'PASS_NORMALIZED_ACCOUNTING_ONLY','T1_*;pipeline_cost;legal_JIT','Unknown real case economic costs remain BLOCK'),
    ('M11','累计释放','floor rho X and increment Kt-Kt-1; boundary K0 once','direct.py',"m.row(f'floor_upper",'PASS_PROTECTED_COHORT_DOMAIN','locked_release','Normal locked cohorts unsupported; B0 whole-kit floor is different'),
    ('M12','信息结构','one common PRE block, POST block per scenario; whole path revealed at tau','direct.py',"prepq = variables('PRE'",'PASS_TWO_STAGE_NOT_MULTISTAGE','T1_base;nonanticipativity unit test','Not rolling observation of an unknown future risk trajectory'),
    ('M13','不完全追索','all scenario recourse blocks must be feasible; infeasible is NULL','execution.py',"record['status'] == 'INFEASIBLE'",'PASS_STATUS_LOGIC_WITH_MOCK_ONLY','hard_storage_infeasible;plan_FIXED','Real SDK status and infeasibility certification untested'),
    ('M14','词典序目标','max eta then exact fixed eta min same cost; fix cost for ranges','execution.py','def execute_layers','PASS_LOGIC_UNTESTED_REAL_SDK','exact-certificate and objective-lock tests','No epsilon weighted objective; mocks do not test actual SDK fix'),
    ('M15','固定政策入口','optional fixed_terminal accepted by schema but ignored by raw build_direct','synthetic.py','def build_case','INTERFACE_DEFECT_WRAPPER_ONLY_SAFE','contract_counterexamples.json','General entry gives feasible service3 for requested fixed service2 policy'),
    ('M16','逐场景精确Q','eta<=S does not imply S=max_y S for nonworst risk','direct.py',"m.row(f'worst_service",'MISSING_IN_213_SCENARIO_Q_CERTIFICATE','T3_*; exact slack witness','Achieved(2,2) can be lex-optimal while true Q=(2,3)'),
    ('M17','最优集合','coordinate min/max plus exact joint membership under two optimal-value equalities','execution.py','def policy_set_queries','PASS_PROJECTION_LOGIC_WITH_PROTOCOL_CONDITION','T1_equal_cost_multiopt;independent35','No full timing-trajectory uniqueness; mismatch check occurs after membership'),
    ('M18','结构化风险','exact finite event image with source incidence and cumulative lags','risk.py','def generate_scenarios','CONDITIONAL_SMALL_EVENT_SCHEMA','risk unit tests','35 execution instances supply explicit finite profiles, not full B1 numeric calibration'),
    ('M19','安全去重','hash all rational capacity/release/delay profiles','risk.py','def effective_identity','PASS_SUFFICIENT_PARAMETER_EQUALITY','alias/dedup unit tests','Not a complete general feasible-set-equivalence oracle'),
    ('M20','订单聚合','raw VIN partition by full BOM,node,due; release NULL','automotive.py','groups = []','CONDITIONAL_SOURCE_ONLY','independent_automotive_raw_comparison.json','Need release and all future VIN-specific terms before exact BTO pooling'),
    ('M21','总配额系数与占用核','implemented bar_k = sum_offsets k; B1R.07 permits separately declared bar_k','direct.py','total = sum','CONDITIONAL_COEFFICIENT_TIE_OR_EXACT_AUXILIARY_ENCODING','all frozen PRE activity/resource kernels are single-offset','Independent throughput quota under multi-day occupation is not a native schema field; extra audited encoding or future interface needed')]
    traces=[]
    for i,module,formula,file,needle,status,tests,limit in modules:
        path='src/prefab_b1_p1/'+file
        traces.append(dict(module_id=i,model_module=module,mathematical_relation=formula,code=loc(path,needle),
                           implementation_status=status,independent_evidence=tests,assumptions_and_limitations=limit))
    formula_rows=list(csv.DictReader((ROOT/'docs/b1_architecture_refinement/formula_revision_audit.csv').open(encoding='utf-8-sig')))
    source_map={1:8,2:6,3:9,4:9,5:9,6:3,7:21,8:5,9:10,10:10,11:10,12:10,13:11,14:11,15:5,
                16:9,17:9,18:3,19:1,20:5,21:4,22:4,23:14,24:9,25:9,26:7,27:9,28:12,29:16,30:13,
                31:14,32:14,33:17,34:17,35:18,36:18,37:19,38:1,39:20}
    thematic=list(traces)
    for f in formula_rows:
        number=int(f['new_formula'].split('.')[-1]);base=thematic[source_map[number]-1]
        row=dict(base);row.update(module_id=f['new_formula'],model_module=f['module'],mathematical_relation=f['after_expression'])
        if number in (21,22):
            row.update(code=loc('src/prefab_b1_p1/direct.py',"m.row(f'demand|"),implementation_status='PASS_BTO_ONLY_MTS_EXPLICITLY_UNSUPPORTED')
        if number in (24,25):
            row.update(code=loc('src/prefab_b1_p1/replay.py','def operational_accounting'),implementation_status='DERIVED_EXACT_DELIVERY_RECORDS_NOT_NEW_DECISION_COLUMNS')
        if number==38:
            row.update(code=loc('tests/test_b1_p1.py','def test_T2_triangle_exact_integer_and_fractional_reference'),
                       implementation_status='THEORETICAL_VALID_BOUND_NOT_IMPLEMENTED_AS_CUT; INTENTIONAL_NO_ALGORITHM_SCOPE',
                       assumptions_and_limitations='B1R potential bound remains theoretical; classical integer witness only, no separation or new algorithm')
        traces.append(row)
    table('mathematical_code_traceability.csv',traces)
    weak=[
      ('test_T1_star_no_duplication_of_shared_input','deficits>=1 plus one matrix witness does not prove full star optimum; new independent exhaustive audit supplies it'),
      ('test_multiple_optima_kept','len(expected policies)>1 reads frozen target; not a solver/independent discovery of the set'),
      ('test_new_scenario_changes_recourse_not_X','checks one hand witness service pair; does not perturb a risk or independently derive recourse optimum'),
      ('test_policy_ranges_not_misrepresented_as_joint_set','empty terminal-policy case tests only singleton{}; no rejected joint member'),
      ('test_terminal_policy_ranges_and_joint_membership_protocol','mock returns singleton range1; no true multiopt or infeasible candidate session'),
      ('test_secondary_requires_primary_exact_certification','mock fix is pass; tests control flow/certifier, not actual SDK equality insertion'),
      ('test_actual_case_compile_file_preserves_normal_resources','reads stored JSON; independent raw XLSB comparison now separately performed'),
      ('test_risk_ranking_flip_mask_and_third_cap','one supplied feasible witness, not SDK-maximized scenario Q')]
    tree=ast.parse((ROOT/'tests/test_b1_p1.py').read_text(encoding='utf-8'))
    methods={n.name:n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef)}
    table('test_evidence_limitations.csv',[dict(test=name,code='tests/test_b1_p1.py:'+str(methods[name].lineno),limitation=text,
        classification='REAL_EXECUTED_TEST_BUT_NARROWER_EVIDENCE; NOT_A_FABRICATED_TEST') for name,text in weak])
    print(json.dumps(dict(original_calls=len(calls),stages=stages,kinds=kinds,additional_proposed=len(proposals),
                          instances=len(instances),trace_rows=len(traces)),indent=2))
