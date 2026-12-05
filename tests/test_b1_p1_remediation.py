"""Targeted B1-P1-R1 tests. All authorizations/results here are TEMP mocks."""
from copy import deepcopy
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from prefab_b1_p1.direct import build_direct
from prefab_b1_p1.synthetic import build_case
from prefab_b1_p1.schema import validate_instance
from prefab_b1_p1.replay import replay
from prefab_b1_p1.execution import fix_terminal_policy,policy_set_queries,execute_layers,scaled,execute_authorized
from prefab_b1_p1.exact_q import first_stage_policy,build_exact_q,evaluate_with_session
from prefab_b1_p1.ledger import Gate1Controller,GateStopped,LedgerCorrupt,inspect_status,file_hash
from prefab_b1_p1.gate1 import run_gate1

ROOT=Path(__file__).resolve().parents[1];P1=ROOT/'docs/b1_p1_prototype';R1=ROOT/'docs/b1_p1_targeted_remediation'


def case(name):return json.loads((P1/'synthetic_instances'/f'{name}.json').read_text(encoding='utf-8'))
def witness(name):return json.loads((P1/'witnesses'/f'{name}.json').read_text(encoding='utf-8'))['assignment']
def record(model,values,raw,status='OPTIMAL'):
    value=raw['constant']+sum(coef*values[n] for n,coef in raw['terms'].items())
    return dict(status=status,objective=float(value),bound=float(value),gap=0,values=dict(values),solution_count=1,
                source='SYNTHETIC_MOCK_NOT_REAL_SOLVER_RESULT')


class TempGate:
    def __init__(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.run=self.root/'bound_run'
        self.protocol=self.root/'gate1_protocol.json';shutil.copyfile(R1/'gate1_protocol.json',self.protocol)
        data=json.loads(self.protocol.read_text(encoding='utf-8'))
        for r in data['inputs']:
            target=self.root/r['path'];target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/r['path'],target)
        self.auth=self.root/'SIMULATED_authorization.json'
        a=json.loads((R1/'gate1_authorization.json').read_text(encoding='utf-8'))
        a.update(execution_authorized=True,authorized_by='SYNTHETIC_UNIT_TEST_ONLY',authorized_at='2026-12-04T00:00:00Z',
                 grant_id='TEMP_TEST_GRANT_NOT_REAL',run_id='TEMP_TEST_RUN_NOT_REAL',run_directory=str(self.run))
        self.auth.write_text(json.dumps(a),encoding='utf-8')
        self.invocations=0
    def close(self):self.temp.cleanup()
    def controller(self,**kwargs):return Gate1Controller(self.root,self.protocol,self.auth,self.run,**kwargs)
    def executor(self,override=None):
        owner=self
        def execute(model,authorization_path,output,protocol_path,controller,task_id):
            controller.validate_live_entry(task_id,model,authorization_path,protocol_path,output)
            output.mkdir(parents=True,exist_ok=False)
            config=json.loads(Path(protocol_path).read_text(encoding='utf-8'))
            values=witness(task_id) if config['expected']['feasible'] else None
            class Session:
                active=[];candidate=None;temporary=[];calls=0
                def solve(inner,sense,raw):
                    def provider():
                        owner.invocations+=1;inner.calls+=1
                        (output/f'call_{inner.calls:03d}.mps').write_text('SYNTHETIC_MOCK_NOT_REAL_MPS',encoding='utf-8')
                        if override is not None:return override(model,values,raw)
                        if values is None:return dict(status='INFEASIBLE',values={},solution_count=0,objective=None,bound=None,gap=None)
                        return record(model,values,raw)
                    return controller.invoke(task_id,model,sense,raw,provider,fixed=inner.active+inner.temporary,membership=inner.candidate)
                def fix(inner,expr,value):inner.active=inner.active+[(expr,value)]
                def membership(inner,policy):
                    inner.candidate=dict(policy);inner.temporary=[(model.context['terminal'][s],q) for s,q in policy.items()]
                    try:return inner.solve('min',scaled(type(model.context['cost'])()))
                    finally:inner.candidate=None;inner.temporary=[]
            session=Session();result=execute_layers(model,session,lambda *args:None,config['expected'])
            if result['status']=='LEXICOGRAPHIC_OPTIMAL_CERTIFIED':
                result['policy_analysis']=policy_set_queries(model,session,lambda *args:None,result,config['expected'])
            (output/'result.json').write_text(json.dumps(result),encoding='utf-8')
            for name in ('solver.log','base_feasibility.mps','model_specification.json','execution_identity.json'):
                (output/name).write_text('SYNTHETIC_MOCK_NOT_REAL_SOLVER_ARTIFACT',encoding='utf-8')
            hashes={p.name:file_hash(p) for p in output.iterdir()}
            (output/'sha256_manifest.json').write_text(json.dumps(hashes),encoding='utf-8')
            (output/'completion.json').write_text(json.dumps(dict(archive_integrity='PASS',
                manifest_sha256=file_hash(output/'sha256_manifest.json'),mathematical_status=result['status'])),encoding='utf-8')
            return result
        return execute
    def run_mock(self,**kwargs):return run_gate1(self.root,self.protocol,self.auth,self.run,executor=self.executor(),**kwargs)


class InterfaceTests(unittest.TestCase):
    def policy(self,name):
        c=case(name);m=build_case(c);v=witness(name)
        return c,m,first_stage_policy(m,{n:v[n] for n,s in m.variables.items() if s['stage']=='PRE'},dict(type='FROZEN_HAND_TRACE',sha256=file_hash(P1/'witnesses'/f'{name}.json')))

    def test_all35_frozen_matrix_fingerprints_unchanged(self):
        manifest=json.loads((P1/'validation_task_manifest.json').read_text(encoding='utf-8'))
        for task in manifest['tasks']:self.assertEqual(build_case(case(task['id'])).fingerprint(),task['model_sha256'])

    def test_raw_builder_and_wrapper_apply_same_terminal_policy(self):
        c=case('T3_flip_left');a=build_direct(c['instance']);b=build_case(c)
        self.assertEqual(a.fingerprint(),b.fingerprint());self.assertEqual(a.metadata['fixed_policy'],c['instance']['fixed_terminal'])
        self.assertEqual(sum(n.startswith('fixed_policy|') for n,e,s in a.rows),len(c['instance']['states']))

    def test_terminal_fix_is_idempotent_but_conflicting_fix_rejected(self):
        c=case('T3_flip_left');m=build_case(c);before=m.fingerprint()
        fix_terminal_policy(m,c['instance']['fixed_terminal']);self.assertEqual(m.fingerprint(),before)
        other=dict(c['instance']['fixed_terminal'],A=1,B=1)
        with self.assertRaises(ValueError):fix_terminal_policy(m,other)

    def test_partial_noninteger_or_unsupported_terminal_policy_rejected(self):
        for bad in (None,{'C':1},dict(case('T3_flip_left')['instance']['fixed_terminal'],C=True)):
            c=case('T3_flip_left');c['instance']['fixed_terminal']=bad
            with self.assertRaises(ValueError):build_case(c)

    def test_original_ignored_policy_counterexample_now_rejected(self):
        c=case('T3_flip_left');m=build_direct(c['instance'])
        q={('PRE','','purchase',0):3,('PRE','','preA',0):1,('PRE','','preB',0):1,
           ('POST','R1','postB',1):1,('POST','R1','finalA',1):1,('POST','R1','finalB',1):2,
           ('POST','R2','postA',1):1,('POST','R2','finalA',1):2,('POST','R2','finalB',1):1}
        y={('R1','a',1):1,('R1','b',1):2,('R2','a',1):2,('R2','b',1):1}
        values=replay(m,q,y);errors=m.audit(values)
        self.assertEqual(values['eta'],3);self.assertIn('fixed_policy|A',errors);self.assertIn('fixed_policy|B',errors)

    def test_full_first_stage_requires_every_q_J_X_and_no_post(self):
        c,m,p=self.policy('legal_JIT');self.assertTrue(any(n.startswith('q|PRE|') for n in p['decisions']))
        with self.assertRaises(ValueError):first_stage_policy(m,{'X|raw':1},{'test':'partial'})
        values=dict(p['decisions']);values['eta']=1
        with self.assertRaises(ValueError):first_stage_policy(m,values,{'test':'extra'})

    def test_full_fix_prevents_timing_reoptimization_at_same_terminal_X(self):
        c,m,p=self.policy('legal_JIT');q=build_exact_q(c['instance'],p,'NR')
        alternative=replay(m,{('PRE','','purchase',-1):1,('POST','NR','assemble',1):1},{('NR','o',1):1})
        self.assertEqual(m.audit(alternative),[]);self.assertEqual(alternative['X|raw'],p['decisions']['X|raw'])
        self.assertTrue(any(n.startswith('fixed_pre|') for n in q.audit(alternative)))

    def test_exact_Q_is_single_scenario_with_all_PRE_fixed(self):
        c,m,p=self.policy('T3_flip_left');q=build_exact_q(c['instance'],p,'R2')
        self.assertEqual([w['id'] for w in q.context['instance']['scenarios']],['R2'])
        self.assertEqual(len(q.objectives),1);self.assertEqual(q.objectives[0][0],'max')
        self.assertEqual(sum(n.startswith('fixed_pre|') for n,e,s in q.rows),len(p['decisions']))

    def test_all8_exact_Q_targets_with_independent_fixed_policy_identity(self):
        for name in ('T3_flip_left','T3_flip_right','T3_shared_mask','T3_third_cap'):
            c,m,p=self.policy(name)
            for i,omega in enumerate(c['instance']['scenarios']):
                q=build_exact_q(c['instance'],p,omega['id']);values={n:witness(name)[n] for n in q.variables};calls=[]
                class Session:
                    def solve(inner,sense,raw):calls.append(1);return record(q,values,raw)
                result=evaluate_with_session(q,Session(),expected_Q=c['expected']['scenario_Q'][i])
                self.assertEqual(result['Q_exact'],str(c['expected']['scenario_Q'][i]));self.assertEqual(len(calls),1)
                self.assertEqual(result['policy_id'],p['policy_id']);self.assertEqual(result['value_source'],'INDEPENDENT_FIXED_PRE_SCENARIO_OPTIMUM')

    def test_robust_achieved_service_never_labelled_exact_Q(self):
        c=case('T3_flip_left');m=build_case(c)
        values=json.loads((ROOT/'docs/b1_p1_independent_acceptance/verification/slack_scenario_full_assignment.json').read_text(encoding='utf-8'))
        class Session:
            def solve(inner,sense,raw):return record(m,values,raw)
            def fix(inner,*args):pass
        result=execute_layers(m,Session(),lambda *args:None,c['expected'])
        self.assertEqual(result['scenario_services']['R2']['value'],'2')
        self.assertIn('NOT_EXACT_Q',result['scenario_services']['R2']['value_source'])
        with self.assertRaises(ValueError):evaluate_with_session(m,Session())

    def test_timeout_suboptimal_unknown_never_exact_Q(self):
        c,m,p=self.policy('T3_flip_left');q=build_exact_q(c['instance'],p,'R2')
        for status in ('TIME_LIMIT','MEM_LIMIT','SUBOPTIMAL','UNKNOWN'):
            class Session:
                def solve(inner,*args):return dict(status=status,objective=2,bound=3,values={},gap=1)
            result=evaluate_with_session(q,Session());self.assertIsNone(result['Q_exact']);self.assertIn('UNCERTIFIED',result['value_source'])

    def test_infeasible_Q_stays_NULL(self):
        c=case('plan_FIXED');m=build_case(c)
        p=first_stage_policy(m,{n:0 for n,v in m.variables.items() if v['stage']=='PRE'},{'test':'fixed_no_pre'})
        q=build_exact_q(c['instance'],p,'NR')
        class Session:
            def solve(inner,*args):return dict(status='INFEASIBLE',values={},solution_count=0)
        result=evaluate_with_session(q,Session());self.assertIsNone(result['Q_exact']);self.assertIn('NOT_ZERO',result['value_source'])

    def test_tampered_policy_or_different_model_rejected(self):
        c,m,p=self.policy('T3_flip_left');bad=deepcopy(p);bad['decisions']['X|C']=2
        with self.assertRaises(ValueError):build_exact_q(c['instance'],bad,'R1')
        with self.assertRaises(ValueError):build_exact_q(case('T3_flip_right')['instance'],p,'R1')

    def test_multi_day_PRE_quota_kernel_explicitly_rejected(self):
        d=deepcopy(case('T1_base')['instance']);d['activities'][1]['resources']['pre_process']={'0':1,'1':1}
        with self.assertRaisesRegex(ValueError,'multi-day PRE'):validate_instance(d)

    def test_nonunit_rational_resource_coefficients_supported(self):
        d=deepcopy(case('T1_base')['instance']);d['activities'][1]['resources']['pre_process']={'0':'2/3'}
        m=build_direct(d);quota=next(e for n,e,s in m.rows if n=='quota|pre_process')
        self.assertEqual(quota.terms['q|PRE||preA|0'],F(2,3))

    def test_PRE_zero_or_empty_kernel_must_be_omitted(self):
        for kernel in ({},{'0':0},{'0':1,'1':0}):
            d=deepcopy(case('T1_base')['instance']);d['activities'][1]['resources']['pre_process']=kernel
            with self.assertRaisesRegex(ValueError,'quota scope'):validate_instance(d)

    def test_range_mismatch_stops_before_next_solve_or_membership(self):
        c=case('legal_JIT');m=build_case(c);values=witness('legal_JIT');calls=[]
        class Session:
            def solve(inner,sense,raw):calls.append(1);return record(m,values,raw)
            def membership(inner,*args):raise AssertionError('unexpected membership')
        with self.assertRaisesRegex(ValueError,'range mismatch'):
            policy_set_queries(m,Session(),lambda *args:None,dict(status='LEXICOGRAPHIC_OPTIMAL_CERTIFIED',service='1',cost='1'),
                               expected=dict(terminal_ranges={'raw':[0,0]}))
        self.assertEqual(len(calls),1)

    def test_duck_typed_fake_controller_cannot_reach_SDK(self):
        with tempfile.TemporaryDirectory() as folder:
            auth=Path(folder)/'mock_authorization.json';protocol=Path(folder)/'protocol.json'
            auth.write_text('{"execution_authorized":true}');protocol.write_text('{}')
            class Fake:
                def validate_live_entry(self,*args):raise AssertionError('must reject fake type first')
            with self.assertRaises(PermissionError):execute_authorized(build_case(case('no_risk')),auth,Path(folder)/'out',protocol,Fake(),'no_risk')
            self.assertFalse((Path(folder)/'out').exists())


class LedgerTests(unittest.TestCase):
    def setUp(self):self.g=TempGate()
    def tearDown(self):self.g.close()

    def test_normal_mock_gate_completes_exactly44_calls(self):
        status=self.g.run_mock();self.assertTrue(status['gate_complete']);self.assertEqual(self.g.invocations,44)
        self.assertEqual(status['charged_optimize_slots'],44);self.assertEqual(len(status['completed_tasks']),12)
        self.assertFalse(status['automatic_gate2'])

    def test_missing_authorization_stops_before_run_directory(self):
        self.g.auth.unlink()
        with self.assertRaises(PermissionError):self.g.controller()
        self.assertFalse(self.g.run.exists())

    def test_false_authorization_stops_before_any_provider(self):
        a=json.loads(self.g.auth.read_text());a['execution_authorized']=False;self.g.auth.write_text(json.dumps(a))
        with self.assertRaises(PermissionError):self.g.run_mock()
        self.assertEqual(self.g.invocations,0);self.assertFalse(self.g.run.exists())

    def test_completed_gate_repeat_never_reoptimizes_or_uses_fresh_path(self):
        self.g.run_mock();self.assertEqual(self.g.invocations,44)
        self.g.run_mock();self.assertEqual(self.g.invocations,44)
        with self.assertRaises(PermissionError):Gate1Controller(self.g.root,self.g.protocol,self.g.auth,self.g.root/'new_directory')

    def test44_slot_limit_blocks45th_attempt(self):
        self.g.run_mock()
        with self.g.controller() as c:
            with self.assertRaises(GateStopped):c.invoke('no_risk',build_case(case('no_risk')),'max',{},lambda:self.fail('45th call'))
        self.assertEqual(inspect_status(self.g.protocol,self.g.run)['charged_optimize_slots'],44)

    def test_duplicate_task_and_unused_budget_transfer_rejected(self):
        self.g.run_mock(stop_after_tasks=1)
        with self.assertRaises(GateStopped):
            with self.g.controller(resume=True) as c:c.begin_task('no_risk',build_case(case('no_risk')))
        self.assertEqual(inspect_status(self.g.protocol,self.g.run)['charged_optimize_slots'],3)

    def test_provider_exception_is_charged_and_frozen_stop_blocks_retry(self):
        def failure(*args):raise RuntimeError('SIMULATED_optimize_exception')
        with self.assertRaises(RuntimeError):run_gate1(self.g.root,self.g.protocol,self.g.auth,self.g.run,executor=self.g.executor(failure))
        status=inspect_status(self.g.protocol,self.g.run);self.assertEqual(status['charged_optimize_slots'],1);self.assertTrue(status['stopped'])
        with self.assertRaises(GateStopped):self.g.run_mock(resume=True)
        self.assertEqual(self.g.invocations,1)

    def test_timeout_charged_and_no_next_task(self):
        def failure(*args):return dict(status='TIME_LIMIT',values={},gap=None)
        with self.assertRaises(GateStopped):run_gate1(self.g.root,self.g.protocol,self.g.auth,self.g.run,executor=self.g.executor(failure))
        self.assertEqual(self.g.invocations,1);self.assertTrue(inspect_status(self.g.protocol,self.g.run)['stopped'])

    def test_keyboard_interrupt_charged_and_not_retried(self):
        def failure(*args):raise KeyboardInterrupt('SIMULATED_INTERRUPT')
        with self.assertRaises(KeyboardInterrupt):run_gate1(self.g.root,self.g.protocol,self.g.auth,self.g.run,executor=self.g.executor(failure))
        self.assertEqual(inspect_status(self.g.protocol,self.g.run)['charged_optimize_slots'],1)
        with self.assertRaises(GateStopped):self.g.run_mock(resume=True)

    def test_certified_task_boundary_resume_does_not_repeat_calls(self):
        status=self.g.run_mock(stop_after_tasks=2);self.assertTrue(status['paused']);self.assertEqual(self.g.invocations,6)
        before=file_hash(self.g.run/'tasks/no_risk/result.json')
        with self.assertRaises(GateStopped):self.g.run_mock()
        status=self.g.run_mock(resume=True);self.assertTrue(status['gate_complete']);self.assertEqual(self.g.invocations,44)
        self.assertEqual(file_hash(self.g.run/'tasks/no_risk/result.json'),before)

    def test_uncertain_reserved_slot_kept_and_recovery_fails_closed(self):
        with self.g.controller() as c:
            c.begin_task('no_risk',build_case(case('no_risk')))
            call=c.protocol['calls'][0];c._append('CALL_RESERVED',dict(call_id=call['id']))
        status=inspect_status(self.g.protocol,self.g.run);self.assertEqual(status['charged_optimize_slots'],1);self.assertIsNotNone(status['uncertain_reserved_call'])
        with self.assertRaises(GateStopped):self.g.run_mock(resume=True)
        self.assertEqual(self.g.invocations,0)

    def test_corrupt_ledger_rejected_without_truncation(self):
        self.g.run_mock(stop_after_tasks=1);path=self.g.run/'ledger.jsonl'
        with path.open('ab') as f:f.write(b'{broken')
        before=path.read_bytes()
        with self.assertRaises(LedgerCorrupt):self.g.run_mock(resume=True)
        self.assertEqual(path.read_bytes(),before);self.assertEqual(self.g.invocations,3)

    def test_active_ledger_corruption_stops_before_next_slot(self):
        with self.g.controller() as c:
            c.begin_task('no_risk',build_case(case('no_risk')))
            path=self.g.run/'ledger.jsonl'
            with path.open('ab') as f:f.write(b'{broken')
            before=path.read_bytes()
            with self.assertRaises(LedgerCorrupt):c.invoke('no_risk',build_case(case('no_risk')),'max',{},lambda:self.fail('corrupt ledger executed'))
            self.assertEqual(path.read_bytes(),before)
        self.assertEqual(self.g.invocations,0)

    def test_lost_ledger_cannot_reset_budget_with_existing_evidence(self):
        self.g.run_mock(stop_after_tasks=1);(self.g.run/'ledger.jsonl').unlink()
        with self.assertRaises(LedgerCorrupt):self.g.run_mock(resume=True)
        self.assertEqual(self.g.invocations,3)

    def test_corrupt_certified_log_rejected_on_resume(self):
        self.g.run_mock(stop_after_tasks=1);(self.g.run/'tasks/no_risk/solver.log').write_text('CORRUPTED_TEMP_MOCK_LOG')
        with self.assertRaises(LedgerCorrupt):self.g.run_mock(resume=True)
        self.assertEqual(self.g.invocations,3)

    def test_input_hash_change_rejected_before_execution(self):
        p=self.g.root/'docs/b1_p1_prototype/synthetic_instances/no_risk.json'
        with p.open('a',encoding='utf-8') as f:f.write(' ')
        with self.assertRaises(GateStopped):self.g.run_mock()
        self.assertEqual(self.g.invocations,0)

    def test_stage_or_task_escalation_rejected(self):
        with self.assertRaises(GateStopped):
            with self.g.controller() as c:c.begin_task('T3_flip_left',build_case(case('T3_flip_left')))
        self.assertEqual(self.g.invocations,0)

    def test_wrong_objective_cannot_consume_another_slot(self):
        m=build_case(case('no_risk'))
        with self.g.controller() as c:
            c.begin_task('no_risk',m)
            with self.assertRaises(GateStopped):c.invoke('no_risk',m,'min',scaled(m.objectives[1][1]),lambda:self.fail('wrong objective ran'))
            self.assertTrue(c.state['stopped']);self.assertEqual(len(c.state['charged']),0)

    def test_concurrent_controller_rejected_by_real_OS_file_lock(self):
        with self.g.controller():
            with self.assertRaises(GateStopped):
                with self.g.controller():pass
        self.assertEqual(self.g.invocations,0)

    def test_revocation_after_open_stops_before_call(self):
        m=build_case(case('no_risk'))
        with self.g.controller() as c:
            c.begin_task('no_risk',m)
            a=json.loads(self.g.auth.read_text());a['execution_authorized']=False;self.g.auth.write_text(json.dumps(a))
            with self.assertRaises(PermissionError):c.invoke('no_risk',m,'max',scaled(m.objectives[0][1]),lambda:self.fail('revoked call'))
            self.assertTrue(c.state['stopped']);self.assertEqual(len(c.state['charged']),0)


if __name__=='__main__':unittest.main()
