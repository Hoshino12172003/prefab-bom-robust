"""Hand ledgers and native build checks only. No solver dispatch."""
import unittest
from dataclasses import replace
from fractions import Fraction as F
from itertools import product
import gurobipy as gp

from prefab_v301.adapter import (Activity, FinishedState, Instance, InputError, OBJECTIVES,
                                 Order, Scenario, TerminalPolicy, fingerprint)
from prefab_v301.direct_input import Input, START
from prefab_v301.direct_check import matrix, residuals, vector, witness
from prefab_v301.lccg import (METHODS, Plan, Request, Resources, build, progress,
                              representatives, requests, verify_vector)

G = ('U','G')


def example():
    acts = {'buy':Activity('buy','purchase',0,(),((G,1),),(('S',1),),F(1),None)}
    orders,finished = {},{}
    for name,q,due in [('A',2,0),('B',1,2),('C',1,2)]:
        ship = ('O',name)
        terms = ((G,q),)
        orders[name] = Order(name,1,0,due,ship,name,(name,),'BTO','NONE',name,terms)
        finished[ship] = FinishedState(name,name)
        acts[name] = Activity(name,'assembly',0,terms,((ship,1),),(('F',1),),None,name)
    scenes = {}
    for w,supply in [('u',(3,0,0,0)),('v',(2,0,0,2)),('nom',(4,0,0,2))]:
        caps = {'S':supply,'F':(3,)*4}
        scenes[w] = Scenario(w,fingerprint(caps),(),caps)
    states = frozenset([G,*finished])
    b = Instance('B','mini','test','test','SYNTHETIC',{}, {},frozenset(('U','O')),states,
                 acts,orders,finished,(),(),(-1,),tuple(range(4)),{'S':'items','F':'cars'},
                 {'S':(2,)},caps,scenes,{}, {},'NONE',(),dict.fromkeys(states,9),
                 {'U':9,'O':9},TerminalPolicy('OPEN',frozenset([G]),frozenset([G]),
                 frozenset(),0,0,None,None),{G:F(0)},F(0),OBJECTIVES)
    return Input(b,START,frozenset(['S']),{},{})


def ledger(w):
    starts = {(0,'buy'):3,(0,'A'):1,(2,'B'):1}
    if w=='v':
        starts = {(0,'buy'):2,(2,'B'):1,(2,'C'):1,(3,'buy'):2,(3,'A'):1}
    return starts,{(t,k):q for (t,k),q in starts.items() if k!='buy'}


class Separation(unittest.TestCase):
    def test_joint_only(self):
        i = example().inst
        r = Resources(i)
        self.assertIsNone(r.first('v',2,2,{}))
        c = r.first('v',2,2,{},True)
        self.assertEqual(c.violation(2,2,{}),1)
        self.assertEqual(c.violation(2,3,{}),0)
        self.assertEqual(c.violation(1,2,{}),0)
        self.assertLessEqual(c.violation(2,2,{G:1}),0)
        self.assertFalse(r.first('v',2,3,{},True))

    def test_all_dates(self):
        i = example().inst
        r = Resources(i)
        for w,s in i.scenarios.items():
            for x in range(3):
                for dates in product(range(5),repeat=3):
                    if any(sum(q for d,q in zip(dates,(2,1,1)) if d<=t)>
                           x+sum(s.post_caps['S'][:t+1]) for t in range(4)):
                        continue
                    z = sum(v<=d for v,d in zip(dates,(0,2,2)))
                    b = sum(max(0,v-d) for v,d in zip(dates,(0,2,2)))
                    for joint in (True,False):
                        self.assertIsNone(r.first(w,z,b,{G:x},joint))

    def test_alternative_recipe(self):
        i = example().inst
        with self.assertRaises(ValueError):
            Resources(replace(i,activities=dict(i.activities,other=i.activities['buy'])))

    def test_dominance(self):
        self.assertEqual(representatives(example().inst),{'u':'u','v':'v','nom':'u'})

    def test_transition(self):
        for method in METHODS:
            log = []
            routine = progress(example(),method,log.append)
            task = next(routine)
            previous = set()
            for _ in range(15):
                if task.fixed is None:
                    self.assertTrue(previous<=set(task.tracks))
                    previous = set(task.tracks)
                    result = Plan({}, {w:ledger(w) for w in task.tracks},2,
                                  3 if 'v' in task.tracks else 2)
                else:
                    w, = task.tracks
                    self.assertEqual(task.fixed,())
                    result = None if w=='v' and task.target[1]<3 else Plan({}, {w:ledger(w)},2,3)
                try:
                    task = routine.send(result)
                except StopIteration as done:
                    self.assertEqual(done.value,(2,3,0))
                    break
            else:
                self.fail('no termination')
            self.assertEqual(sum(r['event']=='lock' for r in log),3)
            self.assertEqual(sum(r['event']=='cut' for r in log),int('+J' in method))
            self.assertEqual([r['level'] for r in log if r['event']=='add'],
                             [] if method=='D' else [2])

    def test_wrong_pre(self):
        g = progress(example(),'G',lambda e:None)
        next(g)
        g.send(Plan({}, {'u':ledger('u')},2,2))
        with self.assertRaises(InputError):
            g.send(Plan({(-1,'buy'):1},{'v':ledger('v')},2,3))

    def test_infeasible(self):
        g = progress(example(),'G',lambda e:None)
        next(g)
        with self.assertRaises(StopIteration) as out:
            g.send(None)
        self.assertIsNone(out.exception.value)

    def test_prior_conflict(self):
        g = progress(example(),'D',lambda e:None)
        next(g)
        g.send(Plan({}, {w:ledger(w) for w in example().inst.scenarios},2,3))
        with self.assertRaises(InputError):
            g.send(None)


class Native(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = gp.Env(empty=True)
        cls.env.setParam('OutputFlag',0)
        cls.env.setParam('MemLimit',1)
        cls.env.start()

    @classmethod
    def tearDownClass(cls):
        cls.env.dispose()

    def test_rebuild_with_locks(self):
        data = example()
        c = Resources(data.inst).first('v',2,2,{},True)
        for locks in ((),(2,),(2,3)):
            d = build(data,Request(('u','v'),locks,(c,)),self.env)
            try:
                snap = matrix(d)
                vals,_,_ = witness(d.data,{}, {w:ledger(w) for w in ('u','v')})
                self.assertFalse(residuals(snap,vector(d,vals)))
                task = Request(('u','v'),locks,(c,))
                ticks = (2,3,0)[len(locks)]
                plan = verify_vector(d,snap,task,vector(d,vals),ticks,ticks)
                self.assertEqual((plan.z,plan.b),(2,3))
                with self.assertRaisesRegex(InputError,'unclosed'):
                    verify_vector(d,snap,task,vector(d,vals),ticks,ticks+1)
                vals['b',] = 2
                self.assertIn(('joint_cut',0),residuals(snap,vector(d,vals)))
                self.assertEqual(d.model.SolCount,0)
            finally:
                d.model.dispose()

    def test_threshold_and_zero_policy(self):
        d = build(example(),Request(('v',),(2,),(),(),(2,2)),self.env)
        try:
            snap = matrix(d)
            vals,_,_ = witness(d.data,{}, {'v':ledger('v')})
            self.assertIn(('target_delay',),residuals(snap,vector(d,vals)))
            vals['x','PRE',-1,'buy'] = 1
            self.assertIn(('fixed',-1,'buy'),residuals(snap,vector(d,vals)))
        finally:
            d.model.dispose()

    def test_no_dispatch(self):
        log = []
        g = requests(example(),'G+D+R+J',self.env,log.append)
        m = next(g)
        self.assertEqual(m.Status,gp.GRB.LOADED)
        with self.assertRaisesRegex(InputError,'unknown'):
            next(g)
        self.assertEqual([r['event'] for r in log],['input','request','stop'])

    def test_drift(self):
        g = requests(example(),'G',self.env,lambda e:None)
        next(g).getVars()[0].UB = 0
        with self.assertRaisesRegex(InputError,'drift'):
            next(g)

    def test_c_small_real_matrices(self):
        from prefab_v301.benchmark_c import load, network, draw
        data = load('C-S-01',16)
        _,starts,deliveries,prep,_ = network(draw('S',1))
        resource = Resources(data.inst)
        cut = resource.first('W005',76,0,{})
        self.assertGreater(cut.violation(76,0,{}),0)
        for task in [Request(('NR',),(),()),
                     Request(('W005',),(),(),tuple(sorted(prep.items())),(0,5000)),
                     Request(('NR','W005'),(),(cut,))]:
            d = build(data,task,self.env)
            try:
                snap = matrix(d)
                response = {w:({}, {}) for w in task.tracks}
                if task.tracks==('NR',):
                    response['NR'] = starts,deliveries
                vals,_,_ = witness(d.data,dict(task.fixed or ()),response)
                ticks = vals['z',]
                plan = verify_vector(d,snap,task,vector(d,vals),ticks,ticks)
                self.assertEqual(plan.prep,dict(task.fixed or ()))
                self.assertEqual(d.model.Status,gp.GRB.LOADED)
            finally:
                d.model.dispose()
