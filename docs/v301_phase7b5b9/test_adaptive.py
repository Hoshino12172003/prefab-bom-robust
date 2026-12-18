import unittest
from arsr import load,reduce_panel,delayed
from adaptive import adaptive,requests,Bank
from pool import Pool,snapshot,symbolic,gp
from prefab_v301 import lccg
from prefab_v301.direct_check import matrix
from prefab_v301.adapter import InputError
from prefab_v301.verification import replay


class TestAdaptive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load('C-S-01',32)
        cls.sub,cls.safe,_ = reduce_panel(cls.data)
        cls.env = gp.Env(empty=True)
        cls.env.setParam('LogToConsole',0)
        cls.env.start()

    @classmethod
    def tearDownClass(cls):
        cls.env.dispose()

    def test_arms(self):
        for method in ('D','G','G+D+R+J','adaptive'):
            log = []
            g = requests(self.data,method,self.env,log.append)
            try:
                self.assertEqual(next(g).Status,gp.GRB.LOADED)
                self.assertEqual(log[0]['root'],self.data.identity())
                with self.assertRaises(InputError):
                    next(g)
                self.assertEqual(log[-1]['event'],'stop')
            finally:
                g.close()

    def test_witness(self):
        i = self.data.inst
        w = next(iter(self.safe))
        p = self.safe[w]
        tr = replay(i,'POST',*p,scenario=w,protection={})
        bank = Bank(i)
        bank.add(w,p,{},'a')
        z,b = tr.on_time,tr.backlog_vehicle_days
        self.assertTrue(bank.find(w,z,b,{}))
        self.assertFalse(bank.find(w,z+1,b,{}))
        self.assertFalse(bank.find(w,z,b-1,{}))
        s = next(iter(i.terminal.allowed))
        self.assertFalse(bank.find(w,z,b,{s:i.state_caps[s]+1}))

    def test_joint_only(self):
        i = self.data.inst
        bank = Bank(i)
        w='NR'
        plan=delayed(i,1)
        bank.add(w,plan,{},'delayed')
        tr=replay(i,'POST',*plan,scenario=w,protection={})
        self.assertTrue(bank.find(w,tr.on_time,1,{}))
        self.assertFalse(bank.find(w,tr.on_time,0,{}))
        self.assertTrue(any(not bank.find(j,tr.on_time,1,{}) for j in i.scenarios))

    def test_simulated_transitions(self):
        # Synthetic empty flows exercise control only; no native status claims.
        log=[]
        g=adaptive(self.sub,log.append)
        i=self.sub.inst
        q=next(g)
        bd=sum(o.quantity*(len(i.post_days)-o.due) for o in i.orders.values())
        for j in range(3):
            self.assertIsNone(q.fixed)
            self.assertEqual(len(q.locks),j)
            a=lccg.Plan({},{w:({},{}) for w in q.tracks},0,bd)
            if j<2:
                q=g.send((a,'mock'))
            else:
                with self.assertRaises(StopIteration) as end:
                    g.send((a,'mock'))
                self.assertEqual(end.exception.value,(0,bd,0))
        self.assertTrue(any(e['event']=='reuse' for e in log))

    def test_pressure_cut(self):
        # Cut rejects a full-service, zero-stock threshold, without claiming
        # that the relaxed master would choose that threshold.
        i=self.sub.inst
        z=sum(o.quantity for o in i.orders.values())
        bound=lccg.Resources(i)
        c=bound.first('W023',z,0,{})
        self.assertGreater(c.violation(z,0,{}),0)
        self.assertLessEqual(c.violation(0,10**6,{}),0)

    def test_persistence(self):
        pool=Pool(self.sub,self.env)
        tracks=tuple(self.sub.inst.scenarios)
        pre=next((t,a.id) for a in self.sub.inst.activities.values()
                 for t in self.sub.inst.start_days(a.id,'PRE'))
        try:
            for q in [lccg.Request((tracks[0],),(),(),(),(2,100)),
                      lccg.Request((tracks[-1],),(),(),((pre,1),),(3,90)),
                      lccg.Request((tracks[0],),(),(),(),(2,100)),
                      lccg.Request(tracks[-1:],(),()),
                      lccg.Request(tracks[::-1],(1,),()),
                      lccg.Request(tracks[::-1],(1,2),())]:
                fresh=lccg.build(self.sub,q,self.env)
                try:
                    live=pool.get(q)
                    self.assertEqual(snapshot(fresh),matrix(fresh))
                    self.assertEqual(symbolic(snapshot(live)),symbolic(matrix(fresh)))
                    self.assertEqual(live.model.ModelSense,fresh.model.ModelSense)
                finally:
                    fresh.model.dispose()
            with self.assertRaises(InputError):
                pool.get(lccg.Request(tracks,(),()))
        finally:
            pool.close()

    def test_corrupt_domain(self):
        pool=Pool(self.sub,self.env)
        try:
            d=pool.get(lccg.Request(tuple(self.sub.inst.scenarios)[:1],(),()))
            d.z.LB=1
            with self.assertRaises(InputError):
                snapshot(d)
        finally:
            pool.close()


if __name__=='__main__':
    unittest.main()
