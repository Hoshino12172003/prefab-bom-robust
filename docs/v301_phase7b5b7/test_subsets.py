from dataclasses import replace
import unittest
from audit import *
from small import small_trace
from prefab_v301.adapter import InputError


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=source()
        cls.p=[panel(s).inst for s in SIZES]

    def test_nested(self):
        last=set()
        for i,end in zip(self.p,SIZES.values()):
            validate(i,end,self.raw)
            members={v for o in i.orders.values() for v in o.members}
            self.assertLess(last,members)
            last=members
        self.assertEqual(len(last),28000)

    def test_missing_history(self):
        i=self.p[0]
        with self.assertRaises(InputError):
            validate(replace(i,history=i.history[1:]),0,self.raw)

    def test_missing_group(self):
        i=self.p[0]
        with self.assertRaises(InputError):
            validate(replace(i,orders=dict(list(i.orders.items())[1:])),0,self.raw)

    def test_complete(self):
        i=self.p[0]
        x,y=small_trace(i)
        for w in i.scenarios:
            tr=replay(i,'POST',x,y,scenario=w,protection={})
            self.assertEqual((tr.on_time,tr.backlog_vehicle_days),(2000,0))
        x[0,'seat-supplier_inv::zp7::Q2J']-=1
        with self.assertRaises(InputError):
            replay(i,'POST',x,y,scenario='NR',protection={})

    def test_upper(self):
        i=self.p[-1]
        self.assertEqual(list(ceilings(i,13,'NR'))[-1],(74,3003,1451,1,1551))
        self.assertEqual(list(ceilings(i,13,'P_HIGH'))[-1][-1],1935)
        self.assertEqual(list(ceilings(i,13,'T_HIGH'))[-1][-1],1567)

    def test_capacity(self):
        for i in self.p:
            self.assertEqual(set(representatives(i).values()),{'S_HIGH','P_HIGH','T_HIGH'})
            self.assertTrue(all(dict(o.required_inputs).get(PACK,0) in (0,1) for o in i.orders.values()))


if __name__=='__main__':
    unittest.main()
