"""No optimizer calls. Zero starts are a feasibility witness, never an optimum."""
import unittest
from full import full, first, gp, lccg, snapshot, build
from run_full import engine, replay_lock, requests
from prefab_v301.adapter import InputError
from prefab_v301.direct_check import witness, vector, residuals
from prefab_v301.verification import joint_objectives

class FullTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = full()

    def test_arms(self):
        for method,n in [('G',1),('D',7),('D3',3),('BOM',1)]:
            q = next(engine(self.data,method,lambda e:None))
            self.assertEqual(len(q.tracks),n)
            self.assertEqual(len(q.subset(self.data).inst.orders),1286)

    def test_locks(self):
        i = self.data.inst
        mapping = lccg.representatives(i)
        scores,_ = joint_objectives(i,{}, {w:({}, {}) for w in mapping})
        row = dict(locks=scores,prep=[],responses={w:[[],[]] for w in mapping.values()})
        replay_lock(i,row,mapping)
        self.assertEqual(len(row['traces']),7)
        row['locks'] = (1,)
        with self.assertRaises(InputError):
            replay_lock(i,row,mapping)

    def test_dispatch_without_solve(self):
        with gp.Env(empty=True) as env:
            env.setParam('OutputFlag',0)
            env.start()
            events = []
            gen = requests(self.data,'BOM',env,events.append)
            try:
                model = next(gen)
                self.assertEqual(model.Status,gp.GRB.LOADED)
                self.assertEqual(events[-1]['event'],'request')
                self.assertEqual(events[-1]['task']['tracks'],['S_HIGH'])
                self.assertEqual(events[-1]['variables'],237124)
            finally:
                gen.close()

    def test_fixed_and_matrix(self):
        with gp.Env(empty=True) as env:
            env.setParam('OutputFlag',0)
            env.start()
            q = first(self.data,'BOM')
            w, = q.tracks
            sparse,scores,_ = witness(q.subset(self.data),{}, {w:({}, {})})
            for task in (lccg.Request((w,),(),(),(),scores[:2]),
                         lccg.Request((w,),scores[:2],())):
                d = build(self.data,task,env)
                try:
                    v = vector(d,sparse)
                    self.assertEqual(residuals(snapshot(d),v),[])
                    v[d.z.index] = 1
                    self.assertTrue(residuals(snapshot(d),v))
                    self.assertEqual(d.model.Status,gp.GRB.LOADED)
                finally:
                    d.model.dispose()

if __name__=='__main__':
    unittest.main()
