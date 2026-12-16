import unittest
from dataclasses import replace
from screen import load, construct, replay
from windows import windows
from prefab_v301.adapter import InputError


class ProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.i=load('C-S-01',128).inst

    def test_capacity_window(self):
        self.assertIn(('P3.0',3,3,20),list(windows(self.i)))
        cap=self.i.scenarios['W085'].post_caps['P3.0']
        self.assertGreaterEqual(sum(cap[:4]),20)
        self.assertEqual(cap[3],0)

    def test_reject_foreign_plan(self):
        pair=construct(self.i,'NR')
        with self.assertRaises(InputError):
            replay(self.i,'POST',*pair,scenario='W119',protection={})

    def test_no_silent_kit_loss(self):
        starts,sends=construct(self.i,'W064')
        starts.pop(next(k for k in starts if k[1].startswith('buy')))
        with self.assertRaises(InputError):
            replay(self.i,'POST',starts,sends,scenario='W064',protection={})

    def test_storage_can_break_transfer(self):
        pair=construct(self.i,'NR')
        state=('U0','G0')
        tight=replace(self.i,state_caps={**self.i.state_caps,state:1})
        with self.assertRaises(InputError):
            replay(tight,'POST',*pair,scenario='NR',protection={state:2})

    def test_no_negative_time(self):
        self.assertIsNone(construct(self.i,'W085'))
        self.assertTrue(all(t>=0 for t,k in construct(self.i,'W064')[0]))


if __name__=='__main__':
    unittest.main()
