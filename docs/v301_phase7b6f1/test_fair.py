from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest
import gurobipy as gp
import fair


class BudgetTests(unittest.TestCase):
    def test_native_preflight(self):
        with gp.Env(empty=True) as env:
            env.setParam('LogToConsole',0)
            for key,value in fair.PARAMS.items():
                env.setParam(key,value)
            env.start()
            gen = fair.requests(fair.full(),'BOM',env,lambda e: None)
            try:
                m = next(gen)
                self.assertEqual(m.Status,gp.GRB.LOADED)
                self.assertEqual(m.NumVars,237124)
                for key,value in fair.PARAMS.items():
                    self.assertEqual(getattr(m.Params,key),value)
            finally:
                gen.close()

    def test_deadline(self):
        class Fake:
            Params = type('Params',(),{})
            Runtime = MaxMemUsed = SolCount = Fingerprint = 0
            Status = gp.GRB.OPTIMAL
            def setParam(self,*args):
                pass
            def optimize(self,callback):
                times.append(self.Params.TimeLimit)
                callback(self,gp.GRB.Callback.MESSAGE)
            def cbGet(self,key):
                return 'simulation only'

        def stream(data,method,env,emit):
            parent = None
            for _ in range(3):
                row = dict(event='request',task=dict(locks=[],fixed=None,tracks=['mock']),parent=parent)
                parent = fair.semantic_hash(row)
                emit(dict(row,digest=parent))
                yield Fake()

        times = []
        with TemporaryDirectory() as tmp, patch.object(fair,'requests',stream), patch.object(
                fair.time,'perf_counter',side_effect=[0,100,400,10801,10802]):
            result = fair.run(None,'mock',Path(tmp),3,None)
        self.assertEqual(times,[10700,10400])
        self.assertEqual(result['status'],'METHOD_LIMIT')


if __name__=='__main__':
    unittest.main()
