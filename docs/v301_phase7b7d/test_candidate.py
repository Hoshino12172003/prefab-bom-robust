"""Synthetic feedback only. Never records a solver certificate."""
from collections import Counter
from itertools import product
from unittest import TestCase,main
from unittest.mock import patch
import gurobipy as gp
from candidate import ARMS,Separator,progress,requests,anchor,separate,lccg,replace,replay
from panels import c


def toy():
    row = dict(id='TEST',seed=0,branches=[dict(stages=1,upstream=1,downstream=1,common=1)],
               codes=['0'],demand=[[2,1,2]])
    with patch.dict(c.SPEC,waves=[0,2,4],tail=1):
        base,*_ = c.network(row)
    scenes = {}
    for w,v in [('A',(0,2,1,2,2,2)),('B',(1,1,0,1,1,1)),('NR',(2,)*6)]:
        caps = dict(base.post_nominal_caps,T0=(0,0)+v+(0,))
        scenes[w] = c.Scenario(w,c.fingerprint(caps),(w,),caps)
    i = replace(base,scenarios=scenes,budget=c.F(0))
    return c.Input(i,c.START,frozenset(['S0']),{},{})


def trace(days):
    x,y = Counter(),Counter()
    for wave,t in zip([0,0,2,4,4],days,strict=True):
        oid = f'P0-W{wave}'
        y[t,oid]+=1
        x[t,'finish'+oid]+=1
        x[t-1,'outM0-A-0']+=1
        x[t-2,'makeM0-A-0']+=1
        for sku in ['G0','A0']:
            x[t-3,'in'+sku]+=1
            x[t-3,'buy'+sku]+=1
    return dict(x),dict(y)


class Candidate(TestCase):
    def setUp(self):
        self.data = toy()
        self.a = trace([4,4,5,7,7])
        self.b = trace([3,4,8,6,7])

    def test_known_service(self):
        for w,x,b in [('A',self.a,2),('B',self.b,4)]:
            t = replay(self.data.inst,'POST',*x,scenario=w,protection={})
            self.assertEqual((t.on_time,t.backlog_vehicle_days),(3,b))

    def test_single_vs_multi(self):
        for arm,expected in [('BJ',3),('BM',4)]:
            sep = Separator(self.data,arm,lambda e:None)
            p = sep.profile('B',{})
            cut = sep.row('B',p,2)
            self.assertEqual(cut.violation(3,0,{}),expected)
            self.assertTrue(cut.stock)

    def test_all_arms(self):
        for arm in ARMS:
            events = []
            stream = progress(self.data,arm,events.append)
            task = next(stream)
            for _ in range(20):
                if task.fixed is not None:
                    self.assertEqual((task.fixed,task.cuts),((),()))
                plans = {w:self.a if w=='A' else self.b for w in task.tracks}
                ans = lccg.Plan({},plans,3,4)
                try:
                    task = stream.send((ans,'test'))
                except StopIteration as done:
                    self.assertEqual(done.value,(3,4,0))
                    break
            else:
                self.fail('did not terminate')
            locks = [e for e in events if e['event']=='lock']
            self.assertEqual(len(locks),3)
            self.assertTrue(all(set(e['traces'])=={'A','B','NR'} for e in locks))

    def test_dynamic(self):
        # A alone can meet b=2. Disable static bank only for the controller test.
        events = []
        with patch.object(Separator,'static',return_value=()):
            gen = progress(self.data,'BM',events.append)
            q = next(gen)
            self.assertEqual(q.tracks,('A',))
            q = gen.send((lccg.Plan({},dict(A=self.a),3,2),'master'))
            self.assertEqual(q.fixed,())
            q = gen.send((lccg.Plan({},dict(B=self.b),3,4),'oracle'))
            self.assertEqual(q.locks,(3,))
            q = gen.send((lccg.Plan({},dict(A=self.a),3,2),'second'))
            self.assertEqual(q.tracks,('A',))
            self.assertEqual(q.cuts[-1].violation(3,2,{}),2)
            self.assertEqual(events[-1]['origin'],'dynamic')
            with self.assertRaises(ValueError):
                separate([2],1)

    def test_no_oracle_cuts_on_failure(self):
        stream = progress(self.data,'BM',lambda e:None)
        next(stream)
        trial = stream.send((lccg.Plan({},dict(A=self.a),3,4),'test'))
        self.assertEqual(trial.cuts,())
        task = stream.send((None,'simulated-failure'))
        self.assertEqual(task.tracks,('A','B'))
        self.assertTrue(task.cuts)

    def test_reject_wrong_fixed_policy(self):
        stream = progress(self.data,'BM',lambda e:None)
        next(stream)
        trial = stream.send((lccg.Plan({},dict(A=self.a),3,4),'test'))
        self.assertEqual(trial.fixed,())
        with self.assertRaisesRegex(ValueError,'wrong oracle'):
            stream.send((lccg.Plan({(-1,'buyG0'):1},dict(B=self.b),3,4),'wrong'))

    def test_dynamic_limit(self):
        events = []
        with patch.object(Separator,'static',return_value=()):
            stream = progress(self.data,'BM',events.append)
            next(stream)
            stream.send((lccg.Plan({},dict(A=self.a),3,2),'one'))
            stream.send((lccg.Plan({},dict(B=self.b),3,4),'two'))
            task = stream.send((lccg.Plan({},dict(A=self.a),3,2),'three'))
            old = task.cuts
            self.assertEqual(len(old),1)
            task = stream.send((lccg.Plan({},dict(A=self.a),3,4),'four'))
            self.assertEqual(task.locks,(3,4))
            self.assertEqual(task.cuts,old)
            self.assertEqual(sum(e.get('origin')=='dynamic' for e in events),1)

    def test_static_parity(self):
        for arms in [('DM','BS','BM'),('DJ','BJ')]:
            banks = [next(progress(self.data,a,lambda e:None)).cuts for a in arms]
            self.assertTrue(banks[0])
            self.assertEqual(len(set(banks)),1)
        with self.assertRaises(ValueError):
            next(progress(self.data,'unregistered',lambda e:None))

    def test_gating(self):
        for L in product(range(3),repeat=5):
            P = max(L)
            V = sum(max(0,x-(L[t-1] if t else 0)) for t,x in enumerate(L))
            for K in range(P,V+2):
                old = anchor(L,K)[0]
                exact = separate(L,K)[0]
                self.assertGreaterEqual(exact,old)
                if not P<K<V:
                    self.assertEqual(exact,old)

    def test_matrix_replay_all_levels(self):
        from prefab_v301.direct_check import witness,residuals
        from pool import snapshot
        with gp.Env(empty=True) as env:
            env.setParam('OutputFlag',0)
            env.start()
            for arm in ('DM','BM'):
                stream = progress(self.data,arm,lambda e:None)
                q = next(stream)
                for step in range(12):
                    plans = {w:self.a if w=='A' else self.b for w in q.tracks}
                    d = lccg.build(self.data,q,env)
                    try:
                        ledger,_,_ = witness(d.data,{},plans)
                        ledger.update({('z',):3,('b',):4})
                        values = [ledger.get(k,0) for k in d.v]
                        snap = snapshot(d)
                        self.assertFalse(residuals(snap,values))
                        values[d.b.index] = 3
                        if q.fixed is None:
                            self.assertTrue(residuals(snap,values))
                    finally:
                        d.model.dispose()
                    try:
                        q = stream.send((lccg.Plan({},plans,3,4),'test'))
                    except StopIteration as done:
                        self.assertEqual(done.value,(3,4,0))
                        break
                else:
                    self.fail('missing terminal lock')

    def test_build_only(self):
        with gp.Env(empty=True) as env:
            env.setParam('OutputFlag',0)
            env.start()
            for arm in ARMS:
                events = []
                gen = requests(self.data,arm,env,events.append)
                m = next(gen)
                self.assertEqual(m.Status,gp.GRB.LOADED)
                task = events[-1]['task']
                for j,cut in enumerate(task['cuts']):
                    row = [r for r in m.getConstrs() if r.ConstrName.startswith('joint_cut_')][j]
                    self.assertEqual(row.RHS,cut['rhs'])
                    self.assertEqual(row.Sense,'>')
                    self.assertEqual(m.getCoeff(row,m.getVars()[-2]),cut['z'])
                    self.assertEqual(m.getCoeff(row,m.getVars()[-1]),cut['b'])
                with self.assertRaises(ValueError):
                    next(gen)


if __name__=='__main__':
    main()
