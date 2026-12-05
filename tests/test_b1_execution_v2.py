"""Versioned execution tests. Grants and results are TEMP mocks, never Gurobi."""
from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from prefab_b1_execution_v2.protocols import ROOT,OUT,derive,verify,model_for
from prefab_b1_execution_v2.execution import code_identity,execute_authorized
from prefab_b1_execution_v2.ledger import StageController,GateStopped,LedgerCorrupt,file_hash,_journal
from prefab_b1_p1.linear import Expr
from prefab_b1_p1.exact_q import build_exact_q


class TemporaryStage:
    def __init__(self,stage='GATE2'):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.run=self.root/'bound_run'
        self.path=self.root/'protocol.json';shutil.copyfile(OUT/(stage.lower()+'_protocol.json'),self.path)
        self.p=json.loads(self.path.read_text(encoding='utf-8'))
        for item in self.p['inputs']:
            target=self.root/item['path'];target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/item['path'],target)
        self.auth=self.root/'TEMP_MOCK_GRANT.json'
        a=json.loads((OUT/(stage.lower()+'_authorization.json')).read_text(encoding='utf-8'))
        a.update(execution_authorized=True,grant_id='TEMP_NOT_REAL',run_id='TEMP_NOT_REAL',authorized_by='UNIT_TEST_ONLY',
                 authorized_at='2026-12-05',run_directory=str(self.run))
        self.write_auth(a)
    def write_auth(self,a):self.auth.write_text(json.dumps(a),encoding='utf-8')
    def ctrl(self,**kwargs):return StageController(self.root,self.path,self.auth,self.run,**kwargs)
    def close(self):self.temp.cleanup()
    def model(self):return model_for(self.p['tasks'][0])
    def record(self,call,status='OPTIMAL'):
        task=self.p['tasks'][0];m=self.model()
        source=task['id'] if self.p['stage']=='GATE2' else 'T3_flip_left'
        v=json.loads((ROOT/'docs/b1_p1_prototype/witnesses'/(source+'.json')).read_text(encoding='utf-8'))['assignment']
        v={n:v[n] for n in m.variables};raw=call['objective'];value=raw['constant']+sum(c*v[n] for n,c in raw['terms'].items())
        return dict(status=status,objective=float(value),bound=float(value),gap=0,values=v,solution_count=1,source='MOCK_NOT_REAL_RESULT')
    def invoke(self,c,index=0,provider=None,alter=None):
        task=self.p['tasks'][0];m=self.model();call=self.p['calls'][index];raw=deepcopy(call['objective'])
        fixed=[];e=json.loads((ROOT/task['case_file']).read_text(encoding='utf-8'))['expected']
        if call['kind'] not in ('PRIMARY_SERVICE','EXACT_Q'):
            fixed=[(m.objectives[0][1],F(e['service']))]
            if call['kind']!='SECONDARY_PREP_COST':
                fixed.append((m.objectives[1][1],F(e['cost'])))
                if call['candidate_policy'] is not None:fixed.extend((m.context['terminal'][s],F(q)) for s,q in call['candidate_policy'].items())
        if alter:alter(raw)
        return c.invoke(task['id'],m,call['sense'],raw,provider or (lambda:self.record(call)),fixed,call['candidate_policy'])
    def complete_first(self,c):
        task=self.p['tasks'][0];m=self.model();c.begin_task(task['id'],m)
        for i in range(len(task['call_ids'])):self.invoke(c,i)
        folder=self.run/'tasks'/task['id'];folder.mkdir(parents=True)
        e=json.loads((ROOT/task['case_file']).read_text(encoding='utf-8'))['expected']
        result=dict(status='LEXICOGRAPHIC_OPTIMAL_CERTIFIED',service=str(e['service']),cost=str(e['cost']),
            policy_analysis=dict(cohort_ranges=e['terminal_ranges'],joint_terminal_policies=e['terminal_policies']))
        (folder/'result.json').write_text(json.dumps(result),encoding='utf-8')
        for n in ['solver.log','base_feasibility.mps','model_specification.json','execution_identity.json',*[f'call_{i:03d}.mps' for i in range(1,len(task['call_ids'])+1)]]:
            (folder/n).write_text('TEMP_MOCK_NOT_REAL',encoding='utf-8')
        manifest={p.name:file_hash(p) for p in folder.iterdir()}
        (folder/'sha256_manifest.json').write_text(json.dumps(manifest),encoding='utf-8')
        (folder/'completion.json').write_text(json.dumps(dict(archive_integrity='PASS',manifest_sha256=file_hash(folder/'sha256_manifest.json'),mathematical_status=result['status'])),encoding='utf-8')
        c.finish_task(task['id'],folder/'result.json')


class ExecutionExtensionTests(unittest.TestCase):
    def setUp(self):self.t=TemporaryStage();self.addCleanup(self.t.close)
    def test01_remaining_selected_by_original_IDs(self):
        self.assertEqual((len(self.t.p['tasks']),len(self.t.p['calls'])),(23,169))
        self.assertNotIn('no_risk',[t['id'] for t in self.t.p['tasks']])
    def test02_gate1_stage_rejected(self):
        self.assertRaises(GateStopped,derive,'GATE_1')
    def test03_false_auth_no_directory(self):
        a=json.loads(self.t.auth.read_text());a['execution_authorized']=False;self.t.write_auth(a)
        self.assertRaises(PermissionError,self.t.ctrl);self.assertFalse(self.t.run.exists())
    def test04_missing_auth(self):
        self.t.auth.unlink();self.assertRaises(PermissionError,self.t.ctrl)
    def test05_executor_hash_mismatch(self):
        a=json.loads(self.t.auth.read_text());a['code_sha256']='bad';self.t.write_auth(a);self.assertRaises(PermissionError,self.t.ctrl)
    def test06_protocol_hash_mismatch(self):
        a=json.loads(self.t.auth.read_text());a['protocol_sha256']='bad';self.t.write_auth(a);self.assertRaises(PermissionError,self.t.ctrl)
    def test07_stage_budget_cannot_cross(self):
        a=json.loads(self.t.auth.read_text());a['stage']='T3';a['max_optimize_calls']=8;self.t.write_auth(a);self.assertRaises(PermissionError,self.t.ctrl)
    def test08_input_hash_mismatch(self):
        r=self.t.p['inputs'][0];(self.t.root/r['path']).write_text('bad');self.assertRaises(GateStopped,self.t.ctrl)
    def test09_model_mismatch_before_call(self):
        with self.t.ctrl() as c:
            m=self.t.model();m.metadata['tamper']=1;self.assertRaises(GateStopped,c.begin_task,self.t.p['tasks'][0]['id'],m)
            self.assertEqual(len(c.state['charged']),0)
    def test10_gate1_task_replay_rejected(self):
        with self.t.ctrl() as c:self.assertRaises(GateStopped,c.begin_task,'no_risk',self.t.model())
    def test11_objective_identity_rejected(self):
        with self.t.ctrl() as c:
            c.begin_task(self.t.p['tasks'][0]['id'],self.t.model())
            self.assertRaises(GateStopped,self.t.invoke,c,alter=lambda r:r.update(constant=1));self.assertEqual(len(c.state['charged']),0)
    def test12_exception_charged_and_stop(self):
        with self.t.ctrl() as c:
            c.begin_task(self.t.p['tasks'][0]['id'],self.t.model())
            def fail():raise RuntimeError('MOCK_FAILURE')
            self.assertRaises(RuntimeError,self.t.invoke,c,provider=fail)
            self.assertEqual(len(c.state['charged']),1);self.assertTrue(c.state['stopped'])
    def test13_timeout_charged(self):
        with self.t.ctrl() as c:
            c.begin_task(self.t.p['tasks'][0]['id'],self.t.model())
            self.assertRaises(GateStopped,self.t.invoke,c,provider=lambda:dict(status='TIME_LIMIT'))
            self.assertEqual(len(c.state['charged']),1)
    def test14_interrupted_task_resume_blocked(self):
        with self.t.ctrl() as c:c.begin_task(self.t.p['tasks'][0]['id'],self.t.model());self.t.invoke(c)
        self.assertRaises(GateStopped,self.t.ctrl().__enter__)
    def test15_corrupt_journal_rejected(self):
        with self.t.ctrl():pass
        (self.t.run/'ledger.jsonl').write_text('bad');self.assertRaises(LedgerCorrupt,self.t.ctrl().__enter__)
    def test16_task_boundary_resume(self):
        with self.t.ctrl() as c:self.t.complete_first(c);c.pause()
        self.assertRaises(GateStopped,self.t.ctrl().__enter__)
        with self.t.ctrl(resume=True) as c:self.assertEqual(len(c.state['charged']),5);self.assertEqual(len(c.state['completed']),1)
    def test17_duplicate_completed_task(self):
        with self.t.ctrl() as c:
            self.t.complete_first(c);self.assertRaises(GateStopped,c.begin_task,self.t.p['tasks'][0]['id'],self.t.model())
    def test18_lost_ledger_not_reset(self):
        with self.t.ctrl() as c:c.begin_task(self.t.p['tasks'][0]['id'],self.t.model());self.t.invoke(c)
        (self.t.run/'ledger.jsonl').unlink();self.assertRaises(LedgerCorrupt,self.t.ctrl().__enter__)
    def test19_no_auto_next_stage(self):
        self.assertFalse(self.t.p['automatic_next_stage']);self.assertEqual(self.t.p['max_optimize_calls'],169)
    def test20_expected_negative_membership_present(self):
        negatives=[r for r in self.t.p['calls'] if r['expected_status']=='INFEASIBLE']
        self.assertEqual(len(negatives),6);self.assertTrue(all(r['kind']=='JOINT_MEMBERSHIP' for r in negatives))
    def test21_t3_false_auth(self):
        t=TemporaryStage('T3');self.addCleanup(t.close);a=json.loads(t.auth.read_text());a['execution_authorized']=False;t.write_auth(a)
        self.assertRaises(PermissionError,t.ctrl)
    def test22_t3_independent8_scope(self):
        p=derive('T3');self.assertEqual((len(p['tasks']),len(p['calls']),p['max_optimize_calls']),(8,8,8))
    def test23_t3_all_PRE_fixed(self):
        p=derive('T3')
        for task in p['tasks']:
            m=model_for(task);fixed=[n for n,e,s in m.rows if n.startswith('fixed_pre|')]
            self.assertEqual(len(fixed),sum(v['stage']=='PRE' for v in m.variables.values()))
            self.assertEqual(len(m.objectives),1);self.assertEqual(m.objectives[0][0],'max')
    def test24_T3_cannot_use_Gate2_grant(self):
        t=TemporaryStage('T3');self.addCleanup(t.close);shutil.copyfile(self.t.auth,t.auth);self.assertRaises(PermissionError,t.ctrl)
    def test25_zero_provider_on_wrong_stage_task(self):
        with self.t.ctrl() as c:self.assertRaises(GateStopped,c.begin_task,'T3Q-001',self.t.model())
    def test26_unauthorized_real_entry_blocks_before_SDK(self):
        self.assertRaises(PermissionError,execute_authorized,self.t.model(),OUT/'gate2_authorization.json',self.t.root/'out',ROOT/self.t.p['tasks'][0]['instance_protocol_file'])
    def test27_tampered_frozen_plan_rejected(self):
        p=deepcopy(self.t.p);p['calls'][0]['expected_value']='99';self.t.path.write_text(json.dumps(p));self.assertRaises(GateStopped,self.t.ctrl)
    def test28_revoke_before_call(self):
        with self.t.ctrl() as c:
            c.begin_task(self.t.p['tasks'][0]['id'],self.t.model());a=json.loads(self.t.auth.read_text());a['execution_authorized']=False;self.t.write_auth(a)
            self.assertRaises(PermissionError,self.t.invoke,c);self.assertEqual(len(c.state['charged']),0)
    def test29_T3_all8_mock_certified_and_ninth_blocked(self):
        from prefab_b1_p1.exact_q import evaluate_with_session
        t=TemporaryStage('T3');self.addCleanup(t.close);providers=[]
        with t.ctrl() as c:
            for task,call in zip(t.p['tasks'],t.p['calls']):
                m=model_for(task);c.begin_task(task['id'],m)
                source=Path(task['case_file']).stem
                v=json.loads((ROOT/'docs/b1_p1_prototype/witnesses'/(source+'.json')).read_text(encoding='utf-8'))['assignment']
                v={n:v[n] for n in m.variables}
                class Session:
                    def solve(inner,sense,raw):
                        def provider():
                            providers.append(call['id']);value=raw['constant']+sum(coef*v[n] for n,coef in raw['terms'].items())
                            return dict(status='OPTIMAL',objective=float(value),bound=float(value),gap=0,values=v,solution_count=1)
                        return c.invoke(task['id'],m,sense,raw,provider)
                result=evaluate_with_session(m,Session(),expected_Q=task['expected_Q'])
                self.assertEqual(result['value_source'],'INDEPENDENT_FIXED_PRE_SCENARIO_OPTIMUM')
                folder=t.run/'tasks'/task['id'];folder.mkdir(parents=True)
                (folder/'result.json').write_text(json.dumps(result),encoding='utf-8')
                for n in ('solver.log','base_feasibility.mps','model_specification.json','execution_identity.json','call_001.mps'):
                    (folder/n).write_text('TEMP_MOCK_NOT_REAL',encoding='utf-8')
                (folder/'sha256_manifest.json').write_text(json.dumps({p.name:file_hash(p) for p in folder.iterdir()}),encoding='utf-8')
                (folder/'completion.json').write_text(json.dumps(dict(archive_integrity='PASS',manifest_sha256=file_hash(folder/'sha256_manifest.json'),mathematical_status=result['status'])),encoding='utf-8')
                c.finish_task(task['id'],folder/'result.json')
            self.assertEqual(len(c.state['charged']),8);self.assertEqual(len(providers),8);self.assertTrue(c.state['done'])
            self.assertRaises(GateStopped,c.invoke,task['id'],m,'max',call['objective'],lambda:providers.append('NINTH'))
            self.assertEqual(len(providers),8)


if __name__=='__main__':unittest.main()
