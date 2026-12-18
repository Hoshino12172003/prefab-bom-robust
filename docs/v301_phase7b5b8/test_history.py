import unittest
from prefab_v301.adapter import InputError
from history_screen import (inputs, classes, pack_path, producer, transfer, small_trace,
                            screened_input, covers, replay, T1, PACK, P, SIZES)


class HistoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.i = inputs('Full')

    def test_actual_pre(self):
        i = self.i
        z = {}
        make = producer(i,T1)
        for s,q in make.inputs:
            line = producer(i,s)
            z[-22,line.id] = z[-22,producer(i,line.inputs[0][0]).id] = q
        for label in ('kit','T1','OEM'):
            if label=='T1':
                z[-2,make.id]=1
            if label=='OEM':
                z[-1,producer(i,PACK).id]=1
            self.assertEqual(replay(i,'PRE',z,{}).terminal,classes(i)[label])
        x,y = small_trace(inputs('Small'))
        for joint in (True,False):
            self.assertEqual(transfer(i,'T_HIGH',z,x,y,joint=joint)[2].on_time,2000)

    def test_crossing(self):
        p,_ = pack_path(self.i,P,{})
        t,_ = pack_path(self.i,'T_HIGH',{})
        self.assertEqual(p[:3],[252,411,504])
        self.assertTrue(covers(p,t,13))
        self.assertFalse(covers(p,t,14))
        with self.assertRaises(InputError):
            covers(p,t,36)

    def test_partial(self):
        partial = {s:q-1 for s,q in classes(self.i)['kit'].items()}
        self.assertEqual(pack_path(self.i,P,partial)[0][:20],pack_path(self.i,P,{})[0][:20])

    def test_negative(self):
        x,y = small_trace(inputs('Small'))
        x[0,producer(self.i,PACK).id]=160
        with self.assertRaises(InputError):
            transfer(self.i,'T_HIGH',{},x,y,joint=True)

    def test_levels(self):
        for size in SIZES:
            counts=[len(screened_input(size,l).inst.scenarios) for l in (1,2,3)]
            self.assertEqual(counts,[1,1,1] if size=='Small' else [1,3,3])
        with self.assertRaises(InputError):
            screened_input('Full',4)


if __name__=='__main__':
    unittest.main()
