"""Offline checks only. No optimizer or Gurobi environment."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import local


class TestPilot(unittest.TestCase):
    def test_panels(self):
        previous = {}
        for n,total in [(32,2390),(64,8886),(128,34166)]:
            data,row,limits = local.plan(n)
            self.assertEqual(sum(limits.values()),total)
            self.assertEqual(len(data.inst.scenarios),n)
            for key,value in previous.items():
                self.assertEqual(data.inst.scenarios[key],value)
            previous = data.inst.scenarios

    def test_preflight_only(self):
        with patch.object(sys,'argv',['local.py','32']), patch.object(local,'run') as run:
            local.main()
            run.assert_not_called()

    def simulate(self,limit,ref):
        def tasks(data,method,env,emit):
            yield None
            return (2,3,0)
        with TemporaryDirectory() as tmp, patch.dict(sys.modules,{'gurobipy':unittest.mock.MagicMock()}), patch.object(local,'requests',tasks):
            with patch.object(local.time,'perf_counter',side_effect=[0,limit,limit]):
                return local.run(None,'D',Path(tmp),3,ref)

    def test_limit(self):
        result = self.simulate(3601,None)
        self.assertEqual((result['calls'],result['status'],result['levels']),(0,'METHOD_LIMIT',None))

    def test_bad_lock(self):
        def tasks(data,method,env,emit):
            if False:
                yield
            return (2,3,0)
        with TemporaryDirectory() as tmp, patch.dict(sys.modules,{'gurobipy':unittest.mock.MagicMock()}), patch.object(local,'requests',tasks):
            with self.assertRaisesRegex(ValueError,'objective mismatch'):
                local.run(None,'D',Path(tmp),3,[3,3,0])
            self.assertEqual(json.loads((Path(tmp)/'result.json').read_text())['status'],'FAILED')
            with self.assertRaises(FileExistsError):
                local.run(None,'D',Path(tmp),3,None)


if __name__=='__main__':
    unittest.main()
