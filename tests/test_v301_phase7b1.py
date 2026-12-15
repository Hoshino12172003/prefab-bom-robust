import unittest
from itertools import combinations
from prefab_v301_v2 import risk7b1 as r


class RiskPanels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = r.periodic.build()[1]
        cls.sources,cls.events,cls.panels,cls.losses = r.catalog(cls.b)

    def test_regression(self):
        self.assertEqual(r.instance(self.b,'U7').scenarios,self.b.scenarios)
        self.assertEqual(set(r.instance(self.b,'U7','frontier').scenarios),
                         {'S_HIGH','P_HIGH','T_HIGH'})

    def test_calendar(self):
        for p,(loss,d,h,_) in r.PROFILES.items():
            seq = [r.capacity(103,t,p) for t in range(-1,d+h+1)]
            self.assertEqual(seq[0],103)
            self.assertEqual(seq[1:d+1],[(103*(4-loss))//4]*d)
            self.assertEqual(seq[-1],103)
            self.assertEqual(seq[1:],sorted(seq[1:]))
        self.assertFalse(self.losses['R00_0_FAST'])
        self.assertTrue(self.losses['R00_6_FAST'])

    def test_gamma(self):
        atoms = self.panels['G1'][1:]
        legal = set(self.panels['G1'])
        for a,b in combinations(atoms,2):
            sa,sb = (set(self.sources[self.events[w][0]]) for w in (a,b))
            if not sa & sb:
                w = a+'+'+b
                legal.add(w)
                self.assertEqual(self.losses[w],self.losses[a] | self.losses[b])
        self.assertEqual(legal,set(self.panels['G2']))
        self.assertEqual(len(legal),563)
        self.assertEqual(len({a for a,t in self.losses['SITE_battery_3_HIGH']}),2)

    def test_all_certificates(self):
        for name,ids in self.panels.items():
            self.assertEqual(len(ids),len(set(ids)))
            alias,proof,keep = r.reduce_panel(ids,self.losses)
            seen = set()
            for w in ids:
                rep = alias[w]
                hard = proof.get(rep,rep)
                self.assertIn(hard,keep)
                cap = r.scenario(self.b,w,self.losses[w]).post_caps
                seen.add(tuple(cap.values()))
                self.assertEqual(cap,r.scenario(self.b,rep,self.losses[rep]).post_caps)
                parent = r.scenario(self.b,hard,self.losses[hard]).post_caps
                for key,row in cap.items():
                    self.assertTrue(all(0<=a<=b<=c for a,b,c in
                                        zip(parent[key],row,self.b.post_nominal_caps[key])))
            self.assertEqual(len(seen),len(keep)+len(proof))
            for i,j in combinations(keep,2):
                x,y = self.losses[i],self.losses[j]
                self.assertFalse(r.dominates(x,y) or r.dominates(y,x))

    def test_timing_incomparable(self):
        a,b = self.losses['P_HIGH'],self.losses['R05_21_HIGH']
        self.assertFalse(r.dominates(a,b) or r.dominates(b,a))

    def test_scope(self):
        self.assertEqual(len(r.instance(self.b,'XL').scenarios),1137)
        self.assertEqual(len(self.b.scenarios),7)
        self.assertTrue(all('battery' in a for w in self.panels['BAT']
                            for a,t in self.losses[w]))
        with self.assertRaises(KeyError):
            r.instance(self.b,'unknown')

    def test_direct_identity(self):
        from prefab_v301.direct_input import Input, START
        from dataclasses import replace
        with self.assertRaises(ValueError):
            r.instance(replace(self.b,experiment_sha256='unknown'),'XL')
        seen = set()
        for name in self.panels:
            i = r.instance(self.b,name)
            purchases = frozenset(k for k in i.post_nominal_caps if k.startswith('BUY@'))
            identity = Input(i,START,purchases,{},{}).identity()
            self.assertNotIn(identity,seen)
            seen.add(identity)
