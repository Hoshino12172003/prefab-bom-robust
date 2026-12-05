"""Independent review probes; all true grants and mock artifacts stay in TEMP."""
import importlib.abc,importlib.util,json,hashlib,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
attempts=[]
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='gurobipy' or fullname.startswith('gurobipy.'):
            attempts.append(fullname);raise AssertionError('SDK forbidden')
sys.meta_path.insert(0,Block())
from prefab_b1_execution_v2.protocols import derive,verify,model_for,read
from prefab_b1_execution_v2.execution import code_identity
from prefab_b1_execution_v2.ledger import StageController,GateStopped,LedgerCorrupt,file_hash
from prefab_b1_execution_v2.cli import run

class Fixture:
    def __init__(self,stage='T3'):
        self.temp=tempfile.TemporaryDirectory();self.folder=Path(self.temp.name);self.run=self.folder/'run'
        self.stage=stage;self.p=derive(stage);self.path=self.folder/'protocol.json'
        self.path.write_text(json.dumps(self.p),encoding='utf-8');self.auth=self.folder/'SIMULATED_NOT_REAL.json'
        self.a=dict(execution_authorized=True,stage=stage,protocol_sha256=file_hash(self.path),code_sha256=code_identity(),
            max_optimize_calls=self.p['max_optimize_calls'],task_ids=[t['id'] for t in self.p['tasks']],grant_id='REVIEW_MOCK',
            run_id='REVIEW_MOCK',authorized_by='INDEPENDENT_UNIT_TEST_ONLY',authorized_at='2026-12-05',run_directory=str(self.run))
        self.save()
    def save(self):self.auth.write_text(json.dumps(self.a),encoding='utf-8')
    def controller(self,**kw):return StageController(ROOT,self.path,self.auth,self.run,**kw)
    def close(self):self.temp.cleanup()

class ReviewProbes(unittest.TestCase):
    def setUp(self):self.f=Fixture()
    def tearDown(self):self.f.close()
    def test_01_old_protected531_bytes(self):
        items=read(OUT/'protected_snapshot.json')
        self.assertTrue(all(file_hash(ROOT/r['path'])==r['sha256'] for r in items))
    def test_02_stage_derivation_and_no_Gate1(self):
        import csv
        p=derive('GATE2');done=read(ROOT/'docs/b1_p1_gate1_validation/gate1_acceptance_gate.json')
        with (ROOT/'docs/b1_p1_gate1_validation/gate1_actual_call_ledger.csv').open(encoding='utf-8-sig') as f: ids={r['original_call_id'] for r in csv.DictReader(f)}
        self.assertEqual((len(p['tasks']),len(p['calls'])),(23,169));self.assertFalse(ids&{r['original_call_id'] for r in p['calls']})
        with self.assertRaises(GateStopped):derive('GATE1')
    def test_03_false_authorization(self):
        self.f.a['execution_authorized']=False;self.f.save()
        with self.assertRaises(PermissionError):self.f.controller()
        self.assertFalse(self.f.run.exists())
    def test_04_missing_authorization(self):
        self.f.auth.unlink()
        with self.assertRaises(PermissionError):self.f.controller()
    def test_05_wrong_stage_grant(self):
        self.f.a['stage']='GATE2';self.f.save()
        with self.assertRaises(PermissionError):self.f.controller()
    def test_06_wrong_code_grant(self):
        self.f.a['code_sha256']='0'*64;self.f.save()
        with self.assertRaises(PermissionError):self.f.controller()
    def test_07_wrong_protocol_grant(self):
        self.f.a['protocol_sha256']='0'*64;self.f.save()
        with self.assertRaises(PermissionError):self.f.controller()
    def test_08_illegal_extra_budget(self):
        self.f.p['max_optimize_calls']=9;self.f.path.write_text(json.dumps(self.f.p),encoding='utf-8')
        with self.assertRaises(GateStopped):self.f.controller()
    def test_09_source_derived_call_tamper(self):
        self.f.p['calls'][0]['expected_value']='999';self.f.path.write_text(json.dumps(self.f.p),encoding='utf-8')
        with self.assertRaises(GateStopped):self.f.controller()
    def test_10_full_PRE_fixed_independently(self):
        for t in derive('T3')['tasks']:
            m=model_for(t);pre={n for n,s in m.variables.items() if s['stage']=='PRE'}
            fixed={n[len('fixed_pre|'):] for n,e,s in m.rows if n.startswith('fixed_pre|')}
            self.assertEqual(pre,fixed);self.assertEqual(len(m.objectives),1);self.assertEqual(m.objectives[0][0],'max')
    def test_11_failed_provider_charged_and_no_retry(self):
        task=self.f.p['tasks'][0];m=model_for(task);call=self.f.p['calls'][0]
        with self.f.controller() as c:
            c.begin_task(task['id'],m)
            def bad():raise RuntimeError('SIMULATED_FAILURE')
            with self.assertRaises(RuntimeError):c.invoke(task['id'],m,'max',call['objective'],bad)
            self.assertEqual(len(c.state['charged']),1);self.assertTrue(c.state['stopped'])
        with self.assertRaises(GateStopped):self.f.controller().__enter__()
    def test_12_wrong_objective_stops_before_provider(self):
        task=self.f.p['tasks'][0];m=model_for(task);calls=[]
        with self.f.controller() as c:
            c.begin_task(task['id'],m)
            with self.assertRaises(GateStopped):c.invoke(task['id'],m,'min',self.f.p['calls'][0]['objective'],lambda:calls.append(1))
            self.assertEqual(calls,[]);self.assertEqual(c.state['charged'],[])
    def test_13_ledger_corruption_blocks(self):
        with self.f.controller() as c:pass
        (self.f.run/'ledger.jsonl').write_text('INVALID',encoding='utf-8')
        with self.assertRaises(LedgerCorrupt):self.f.controller().__enter__()
    def test_14_revocation_blocks_new_task(self):
        with self.f.controller() as c:
            self.f.a['execution_authorized']=False;self.f.save()
            with self.assertRaises(PermissionError):c.begin_task(self.f.p['tasks'][0]['id'],model_for(self.f.p['tasks'][0]))
            self.assertTrue(c.state['stopped'])

if __name__=='__main__':
    import io
    stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ReviewProbes))
    (OUT/'verification/independent_probe_results.txt').write_text(stream.getvalue(),encoding='utf-8')
    summary=dict(passed=result.wasSuccessful(),tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
        skips=len(result.skipped),SDK_import_attempts=attempts,GUROBI_INITIALIZATIONS=0,OPTIMIZE_CALLS=0,
        old_core_identity=__import__('prefab_b1_p1.execution',fromlist=['code_identity']).code_identity(),new_execution_identity=code_identity())
    (OUT/'verification/independent_probe_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2));raise SystemExit(not result.wasSuccessful())
