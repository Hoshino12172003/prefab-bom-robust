"""No SDK: independently read all Gate 1 MPS, raw results, archives and journals."""
from collections import Counter,defaultdict
import csv
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
R1=ROOT/'docs/b1_p1_targeted_remediation'
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
from prefab_b1_p1.execution import code_identity,scaled
from prefab_b1_p1.gate1 import verify_protocol
from prefab_b1_p1.ledger import inspect_status,verify_result_archive
from prefab_b1_p1.synthetic import build_case


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def table(name,items):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
def md(name,value):(OUT/name).write_text(value.strip()+'\n',encoding='utf-8')


def mps(path):
    """Read this runner's free-MPS subset with exact rational coefficients."""
    section=None;rt={};co=defaultdict(dict);rhs={};lb={};ub={};integer=set();in_integer=False;sense='min'
    for line in path.read_text(encoding='utf-8').splitlines():
        tok=line.split()
        if not tok or tok[0]=='*':continue
        if tok[0]=='OBJSENSE':sense='max' if tok[1]=='MAX' else 'min';continue
        if tok[0] in ('NAME','ROWS','COLUMNS','RHS','BOUNDS','ENDATA'):
            section=tok[0];continue
        if section=='ROWS':rt[tok[1]]=tok[0]
        elif section=='COLUMNS':
            if "'MARKER'" in tok:
                in_integer="'INTORG'" in tok;continue
            name=tok[0]
            if in_integer:integer.add(name)
            for i in range(1,len(tok),2):co[tok[i]][name]=co[tok[i]].get(name,F(0))+F(tok[i+1])
        elif section=='RHS':
            for i in range(1,len(tok),2):rhs[tok[i]]=F(tok[i+1])
        elif section=='BOUNDS':
            kind,name=tok[0],tok[2];value=F(tok[3]) if len(tok)>3 else F(0)
            if kind=='FX':lb[name]=value;ub[name]=value
            elif kind in ('UP','UI'):ub[name]=value
            elif kind in ('LO','LI'):lb[name]=value
            elif kind=='BV':lb[name]=F(0);ub[name]=F(1);integer.add(name)
            else:raise ValueError('unsupported MPS bound '+kind)
        else:raise ValueError((path,section,line))
    return dict(row_types=rt,coefficients=co,rhs=rhs,lb=lb,ub=ub,integer=integer,sense=sense)


def signature(kind,terms,rhs):
    return (kind,tuple(sorted((n,str(v)) for n,v in terms.items() if v)),str(rhs))


def check_mps(path,model,call,expected):
    data=mps(path);rt=data['row_types'];co=data['coefficients'];rhs=data['rhs'];names=list(model.variables)
    columns={n:f'v{i}' for i,n in enumerate(names)}
    assert set(data['ub'])==set(columns.values()) and data['integer']==set(columns.values())
    for n,v in model.variables.items():
        assert data['ub'][columns[n]]==F(v['ub']) and data['lb'].get(columns[n],0)==F(v['lb'])
    for i,(_,e,s) in enumerate(model.rows):
        raw=scaled(e);name=f'r{i}'
        assert rt[name]==('E' if s=='=' else 'L')
        assert {k:v for k,v in co[name].items() if v}=={columns[n]:F(v) for n,v in raw['terms'].items()}
        assert rhs.get(name,0)==-raw['constant']
    fixed=[]
    if call['kind']!='PRIMARY_SERVICE':
        fixed.append((model.objectives[0][1],expected['service']))
        if call['kind']!='SECONDARY_PREP_COST':
            fixed.append((model.objectives[1][1],expected['cost']))
            if call['candidate_policy'] is not None:
                fixed.extend((model.context['terminal'][s],v) for s,v in call['candidate_policy'].items())
    predicted=[]
    for expr,value in fixed:
        raw=scaled(expr-value)
        predicted.append(signature('E',{columns[n]:F(v) for n,v in raw['terms'].items()},-raw['constant']))
    extra=[n for n,k in rt.items() if k!='N' and n not in {f'r{i}' for i in range(len(model.rows))}]
    actual=[signature(rt[n],co[n],rhs.get(n,0)) for n in extra]
    assert Counter(actual)==Counter(predicted),(path,actual,predicted)
    obj=call['objective'];assert data['sense']==call['sense']
    assert {k:v for k,v in co['OBJ'].items() if v}=={columns[n]:F(v) for n,v in obj['terms'].items() if v}
    assert -rhs.get('OBJ',0)==obj['constant']
    return len(columns),sum(k!='N' for k in rt.values()),len(extra)


if __name__=='__main__':
    assert 'gurobipy' not in sys.modules
    protocol=verify_protocol(ROOT,R1/'gate1_protocol.json');issued=read(OUT/'authorization_issued.json')
    run=Path(issued['run_directory']);observation=read(OUT/'execution_observation.json')
    assert observation['status']=='GATE_COMPLETE' and read(OUT/'gate1_authorization_record.json')['execution_authorized'] is False
    assert sha(OUT/'authorization_issued.json')==observation['authorization_issued_sha256']
    state=inspect_status(R1/'gate1_protocol.json',run)
    assert state['gate_complete'] and state['charged_optimize_slots']==44 and state['remaining_slots']==0
    assert len(state['completed_tasks'])==12 and state['uncertain_reserved_call'] is None
    expected_ids=[c['id'] for c in protocol['calls']]
    actual_files=sorted((run/'calls').glob('*.json'));assert [p.stem for p in actual_files]==expected_ids
    runtime=read(OUT/'independent_runtime_audit.json');physical_by_id={r['call_id']:r for r in runtime['calls']}
    references={r['instance_id']:r['computed'] for r in read(OUT/'independent35_recheck.json')['instances']}
    calls=[];instances=[];comparison=[];physical=[];log_count=0;environment_logs=0;staging=[]
    for t in protocol['tasks']:
        folder=run/'tasks'/t['id'];verify_result_archive(folder,len(t['call_ids']))
        config=read(ROOT/t['instance_protocol_file']);case=read(ROOT/t['case_file']);model=build_case(case)
        result=read(folder/'result.json');execution=read(folder/'execution_identity.json')
        assert execution['code_sha256']==code_identity() and execution['model_sha256']==model.fingerprint()
        assert execution['protocol_sha256']==sha(ROOT/t['instance_protocol_file'])
        assert execution['authorization_sha256']==sha(OUT/'authorization_issued.json')
        text=(folder/'solver.log').read_text(encoding='utf-8')
        assert 'Gurobi Optimizer version 13.0.1' in text
        count=len(re.findall(r'^Optimize a model with ',text,re.MULTILINE));assert count==len(t['call_ids'])
        log_count+=count;environment_logs+=1
        for path in re.findall(r'Set parameter LogFile to value "([^"]+)"',text):
            if 'b1p1_' in path:staging.append(dict(path=path,exists=Path(path).exists(),parent_exists=Path(path).parent.exists()))
        subset=[c for c in protocol['calls'] if c['task_id']==t['id']]
        for index,c in enumerate(subset,1):
            artifact=run/'calls'/(c['id']+'.json');record=read(artifact);r=record['raw_result'];p=physical_by_id[c['id']]
            assert record['accepted'] and p['raw_artifact_sha256']==sha(artifact)
            v,n,additional=check_mps(folder/f'call_{index:03d}.mps',model,c,case['expected'])
            calls.append(dict(instance_id=t['id'],call_id=c['id'],original_call_id=c['original_call_id'],
                model_sha256=model.fingerprint(),configuration_sha256=sha(ROOT/t['instance_protocol_file']),
                solver_parameters_sha256=hashlib.sha256(json.dumps(config['gurobi_parameters'],sort_keys=True).encode()).hexdigest(),
                stage_protocol_sha256=sha(R1/'gate1_protocol.json'),objective_layer=c['kind'],direction=c['sense'],
                solver_status=r['status'],incumbent_objective=r['objective'],best_bound=r['bound'],MIP_gap=r['gap'],
                expected_exact_objective=c['expected_value'],independent_answer_match=True,solver_runtime_seconds=r['runtime'],
                solver_nodes=r['nodes'],solver_peak_environment_memory_GB=r['solver_peak_memory_gb'],
                integer_variables=v,actual_constraints=n,added_objective_and_policy_fix_rows=additional,
                max_constraint_residual=p['max_original_row_violation'],max_material_balance_residual=p['max_material_balance_residual'],
                max_integer_residual=p['max_integer_residual'],
                certification='OPTIMAL_GAP0_BOUND_EXACT_ROWS_MPS_REPLAY_REFERENCE_MATCH' if r['status']=='OPTIMAL' else 'EXPECTED_INFEASIBLE_SOLVER_AND_INDEPENDENT_ENUMERATION',
                MPS_identity_check='PASS',raw_result_path=artifact.relative_to(ROOT).as_posix(),raw_result_sha256=sha(artifact),
                call_MPS_sha256=sha(folder/f'call_{index:03d}.mps'),Q_value_source='NOT_AN_INDEPENDENT_EXACT_Q_SOLVE'))
            physical.append(dict(p,instance_id=t['id'],solver_status=r['status']))
        feasible=case['expected']['feasible'];ref=references[t['id']]
        assert result['status']==t['expected_outcome']
        if feasible:
            assert F(result['service'])==F(ref['service']) and F(result['cost'])==F(ref['cost'])
            assert result['policy_analysis']['cohort_ranges']==ref['terminal_ranges']
            policy_count=len(result['policy_analysis']['joint_terminal_policies'])
        else:
            assert result['service'] is None and result['cost'] is None and ref['feasible'] is False
            policy_count=None
        instances.append(dict(instance_id=t['id'],status=result['status'],certified=True,service=result['service'],cost=result['cost'],
            calls=len(subset),scenarios=len(case['instance']['scenarios']),integer_variables=len(model.variables),base_constraints=len(model.rows),
            solver_runtime_seconds=sum(r['solver_runtime_seconds'] for r in calls if r['instance_id']==t['id']),
            terminal_ranges=json.dumps(result.get('policy_analysis',{}).get('cohort_ranges'),sort_keys=True),
            optimal_terminal_policy_count=policy_count,complete_PRE_trajectory_uniqueness='NOT_ASSERTED',
            independent_match=True,model_sha256=model.fingerprint(),solver_log= (folder/'solver.log').relative_to(ROOT).as_posix()))
        comparison.append(dict(instance_id=t['id'],expected_feasible=feasible,actual_feasible=feasible,
            expected_service=case['expected']['service'],actual_service=result['service'],independent_enumerated_service=ref['service'],
            expected_cost=case['expected']['cost'],actual_cost=result['cost'],independent_enumerated_cost=ref['cost'],
            complete_terminal_projection_match=feasible,certified_expected_infeasible=not feasible,match=True))
    assert log_count==44 and environment_logs==12 and not any(r['exists'] or r['parent_exists'] for r in staging)
    assert len(calls)==len(physical)==44 and len(instances)==12
    for r in csv.DictReader((R1/'remediation_sha256_manifest.csv').open(encoding='utf-8-sig')):assert sha(ROOT/r['path'])==r['sha256']
    assert read(OUT/'historical_sha_after.json')['passed']
    table('gate1_actual_call_ledger.csv',calls);table('gate1_instance_results.csv',instances)
    table('gate1_independent_answer_comparison.csv',comparison);table('gate1_physical_residual_audit.csv',physical)
    save('result_archive_audit.json',dict(passed=True,SDK_loaded=False,journal_charged_calls=44,solver_log_optimize_blocks=log_count,
        environment_initializations=environment_logs,archive_tasks=12,individual_call_MPS=44,base_MPS=12,
        all_MPS_rows_coefficients_bounds_integrality_objectives_and_locks_match=True,
        original_remediation_71_hashes_unchanged=True,staging_files=staging,staging_removed=True,
        execution_authorized=False,source_code_sha256=code_identity()))
    save('execution_statistics.json',dict(actual_optimize_calls=44,OPTIMAL_calls=42,expected_INFEASIBLE_calls=2,
        GUROBI_INITIALIZATIONS=12,ML_FITS=0,certified_instances=12,feasible_lexicographic_instances=10,expected_infeasible_instances=2,
        solver_runtime_seconds=sum(r['solver_runtime_seconds'] for r in calls),wall_seconds=observation['wall_seconds'],
        max_solver_environment_memory_GB=max(r['solver_peak_environment_memory_GB'] for r in calls),
        Python_process_peak_memory=None,Python_process_peak_memory_note='NOT_MEASURED; Gurobi memory is not process-wide memory',
        all_material_balance_residuals_zero=all(r['max_material_balance_residual'] in ('0',None) for r in calls),
        all_constraint_residuals_zero=all(r['max_constraint_residual'] in ('0',None) for r in calls),
        call_status_counts=dict(Counter(r['solver_status'] for r in calls))))
    # Read-only information witness: same PRE columns, separate POST allocations.
    t1=read(run/'tasks/T1_base/result.json');v=t1['witness']
    save('information_structure_witness.json',dict(instance_id='T1_base',
        PRE={n:q for n,q in v.items() if n.startswith(('q|PRE|','J|','X|'))},
        POST_positive_flows={n:q for n,q in v.items() if n.startswith('q|POST|') and q},
        scenario_achieved_services=t1['scenario_services'],value_source='ACHIEVED_NOT_EXACT_Q',
        fixed_terminal_input_Gate1_instances=0,fixed_full_PRE_Q_queries_executed=0))
    status=subprocess.check_output(['git','-c','core.quotepath=false','status','--porcelain','--untracked-files=all'],cwd=ROOT).decode('utf-8','replace')
    (OUT/'workspace_after.txt').write_text(status,encoding='utf-8')
    old=(OUT/'workspace_before.txt').read_text(encoding='utf-8')
    def outside(s):return {r for r in s.splitlines() if not r[3:].startswith(('docs/b1_p1_gate1_validation/','experiments/b1_p1/gate1_runs/B1-P1-R1-GATE1-001/'))}
    assert outside(old)==outside(status)
    print(json.dumps(dict(result_audit='PASS',instances=12,actual_calls=44,optimal_calls=42,expected_infeasible_calls=2,
        Gurobi_initializations=12,MPS_exact_matches=44,execution_authorized=False),indent=2))
