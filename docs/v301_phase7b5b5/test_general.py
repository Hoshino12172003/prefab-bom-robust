from dataclasses import replace
from itertools import product
import unittest
from general import load, screen, first_wave, replay, margins, InputError


def tight(i,k):
    return replace(i,node_caps=dict.fromkeys(i.nodes,k),state_caps=dict.fromkeys(i.states,k))


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.i=load('C-S-01',128).inst
        cls.full=screen(cls.i)

    def test_anchor(self):
        i=self.i
        self.assertEqual(sum(o.quantity for o in i.orders.values()),76)
        self.assertEqual(sum(o.quantity for o in i.orders.values() if o.due==6),20)
        self.assertFalse(i.opening_lots or i.history)
        self.assertEqual(i.scenarios['W119'].post_caps['I0'][0],0)
        for a in i.activities.values():
            if a.kind=='purchase':
                self.assertEqual(a.pre_cost,1)
            if a.kind=='assembly':
                self.assertEqual(sum(q for (_,s),q in a.inputs if s.startswith('M0-')),1)
            if a.id.startswith('makeM0'):
                self.assertEqual(sum(q for _,q in a.inputs),4)
                self.assertEqual(a.lead,1)
            if a.id in ('inA0','inB0','inG0'):
                self.assertEqual((a.lead,a.uses),(3,(('I0',1),)))
            if a.id.startswith('outM0'):
                self.assertEqual(a.lead,2)

    def test_storage_boundary(self):
        for k in (102,103):
            i=tight(self.i,k)
            pre=replay(i,'PRE',{(-1,'buyG0'):15},{})
            self.assertEqual(pre.terminal[('U0','G0')],15)
            if k==102:
                with self.assertRaisesRegex(InputError,'U0'):
                    replay(i,'POST',*self.full['NR'],scenario='NR',protection=pre.terminal)
            else:
                plans=dict(self.full)
                for w in ('W021','W029','W041','W056'):
                    plans[w]=first_wave(i,9)
                self.assertEqual(len(plans),118)
                for w,(x,y) in plans.items():
                    tr=replay(i,'POST',x,y,scenario=w,protection=pre.terminal)
                    self.assertGreaterEqual(tr.on_time,59)
                    self.assertLessEqual(tr.backlog_vehicle_days,17)
                    self.assertLessEqual(max(r[-1] for r in margins(i,x,y)),103)

    def test_joint_and_cost(self):
        # Two policies with same primary service. Deleting B changes cost minimizer.
        # One vehicle due 0, observation days 0..2, day 3 denotes unserved.
        def optimum(scenarios):
            values=[]
            for x in (0,1):
                days=[w[x] for w in scenarios]
                values.append((-min(int(t==0) for t in days),max(days),x))
            return min(values)
        self.assertEqual(optimum([(1,1)]),(0,1,0))
        self.assertEqual(optimum([(1,1),(3,1)]),(0,1,1))

    def test_envelopes(self):
        # Two vehicles due 0, feasible schedules described by delivery days.
        outcomes={(sum(t==0 for t in pair),sum(pair)) for pair in product(range(4),repeat=2)}
        for a,b,c in product(outcomes,repeat=3):
            dominates=any(s>=a[0] and d<=a[1] for s,d in (b,c))
            self.assertEqual(dominates, min((-min(a[0],s),max(a[1],d)) for s,d in (b,c))==(-a[0],a[1]))
        self.assertFalse(any(s>=1 and d<=2 for s,d in [(1,3),(0,2)]))


if __name__=='__main__':
    unittest.main()
