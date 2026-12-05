"""Exact witnesses of interface/protocol limitations; does not change frozen inputs."""
import builtins
from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
original_import=builtins.__import__


def no_sdk(name,*args,**kwargs):
    if name=='gurobipy' or name.startswith('gurobipy.'):raise AssertionError('SDK forbidden')
    return original_import(name,*args,**kwargs)


if __name__=='__main__':
    builtins.__import__=no_sdk
    from prefab_b1_p1.direct import build_direct
    from prefab_b1_p1.synthetic import build_case
    from prefab_b1_p1.replay import replay
    from prefab_b1_p1.execution import execute_layers,scaled
    case=json.loads((ROOT/'docs/b1_p1_prototype/synthetic_instances/T3_flip_left.json').read_text(encoding='utf-8'))
    original_input=json.dumps(case,sort_keys=True)
    # Same frozen input, different existing public entry. No input/risk changes.
    unwrapped=build_direct(case['instance']);wrapped=build_case(case)
    q={('PRE','','purchase',0):3,('PRE','','preA',0):1,('PRE','','preB',0):1,
       ('POST','R1','postB',1):1,('POST','R1','finalA',1):1,('POST','R1','finalB',1):2,
       ('POST','R2','postA',1):1,('POST','R2','finalA',1):2,('POST','R2','finalB',1):1}
    y={('R1','a',1):1,('R1','b',1):2,('R2','a',1):2,('R2','b',1):1}
    assignment=replay(unwrapped,q,y)
    assert unwrapped.audit(assignment)==[]
    rejected=wrapped.audit(assignment);assert rejected and all(r.startswith('fixed_policy|') for r in rejected)
    fixed_report=dict(frozen_input_unchanged=True,requested_policy=case['instance']['fixed_terminal'],
        public_build_direct_policy={s:assignment['X|'+s] for s in case['instance']['fixed_terminal']},
        public_build_direct_service=assignment['eta'],wrapper_rejects_on_rows=rejected,
        public_builder_includes_fixed_policy_rows=any(n.startswith('fixed_policy|') for n,e,s in unwrapped.rows),
        wrapper_includes_fixed_policy_rows=any(n.startswith('fixed_policy|') for n,e,s in wrapped.rows),
        exact_unwrapped_matrix_residuals=unwrapped.audit(assignment),scope='INTERFACE_MISMATCH_FROZEN_CLI_WRAPPER_UNAFFECTED')
    # A legitimate lexicographic optimum need not maximize nonworst recourse.
    q={('PRE','','purchase',0):3,('PRE','','preB',0):2,
       ('POST','R1','finalB',1):2,('POST','R2','finalB',1):2}
    y={('R1','b',1):2,('R2','b',1):2}
    slack=replay(wrapped,q,y);assert wrapped.audit(slack)==[]
    assert slack['eta']==2 and wrapped.context['cost'].value(slack)==3
    records=[]
    class MockSession:
        def solve(self,sense,raw):
            value=raw['constant']+sum(F(c)*slack[k] for k,c in raw['terms'].items())
            return dict(status='OPTIMAL',gap=0,objective=float(value),bound=float(value),values=slack)
        def fix(self,*args):pass
    accepted=execute_layers(wrapped,MockSession(),lambda i,r:records.append(r),case['expected'])
    assert accepted['status']=='LEXICOGRAPHIC_OPTIMAL_CERTIFIED'
    finite=json.loads((OUT/'finite_reference_audit.json').read_text(encoding='utf-8'))
    true=next(r['computed']['scenario_Q'] for r in finite['instances'] if r['instance_id']=='T3_flip_left')
    slack_report=dict(record_type='STATIC_EXACT_FEASIBLE_WITNESS_PLUS_MOCK_NO_REAL_SOLVER_RESULT',
        scalar_robust_optimum=2,minimum_cost=3,achieved_scenario_services=[int(e.value(slack)) for e in wrapped.context['services'].values()],
        independent_fixed_policy_optimal_scenario_Q=true,matrix_residuals=wrapped.audit(slack),
        existing_layer_certifier_accepts_mock=True,T3_scenario_Q_not_checked_by_existing_execute_layers=True,
        actual_Gurobi_initializations=0,actual_optimize_calls=0)
    assert json.dumps(case,sort_keys=True)==original_input
    result=dict(fixed_terminal_entry_mismatch=fixed_report,nonworst_recourse_slack=slack_report,
                frozen_inputs_changed=0,GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,ML_FITS=0)
    (OUT/'contract_counterexamples.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'verification/slack_scenario_full_assignment.json').write_text(json.dumps(slack,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
