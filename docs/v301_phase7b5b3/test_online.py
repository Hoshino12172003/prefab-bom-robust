import json
import unittest
from dataclasses import replace
from pathlib import Path

from local import ROOT, plan
from online import reduce_panel, expand, requests, semantic_hash
from prefab_v301.adapter import InputError
import gurobipy as gp


class OnlineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = plan(32)[0]
        cls.small,cls.safe = reduce_panel(cls.data)

    def test_partition(self):
        self.assertEqual(len(self.safe),26)
        self.assertFalse(set(self.safe)&set(self.small.inst.scenarios))

    def test_reject_budget_drift(self):
        with self.assertRaises(InputError):
            reduce_panel(replace(self.data,inst=replace(self.data.inst,budget=0)))

    def test_first_native_master(self):
        with gp.Env(empty=True) as env:
            env.setParam('LogToConsole',0)
            env.start()
            for method in ('D+U','G+U','G+D+R+J+U'):
                events=[]
                gen=requests(self.data,method,env,events.append)
                model=next(gen)
                self.assertEqual(model.Status,gp.GRB.LOADED)
                gen.close()
                self.assertEqual(len(events[-1]['task']['tracks']),6 if method=='D+U' else 1)
                parent=None
                for e in events:
                    self.assertEqual(e['parent'],parent)
                    parent=e.pop('digest')
                    self.assertEqual(parent,semantic_hash(e))

    def test_original_locks(self):
        for n in (32,64,128):
            data=plan(n)[0]
            small,safe=reduce_panel(data)
            for method in ('G','G+D+R+J'):
                count=0
                path=ROOT.parent/'v301-7b5-local'/data.inst.experiment_id/method/'events.jsonl'
                with path.open() as f:
                    for line in f:
                        e=json.loads(line).get('event',{})
                        if e.get('event')=='lock':
                            lock=e
                            traces=expand(data.inst,e,{w:w for w in small.inst.scenarios},safe)
                            self.assertEqual(len(traces),n)
                            count+=1
                self.assertEqual(count,3)
            with self.assertRaises(InputError):
                expand(data.inst,lock,{w:w for w in small.inst.scenarios},dict(safe,NR=({},{})))


if __name__=='__main__':
    unittest.main()
