import csv
import unittest
from prefab_v301_v2.audit7b1b import DEST, blocks, bounds, cuts, periodic


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = periodic.build()[1]
        cls.c = cuts(cls.b)
        with (DEST/'audit.csv').open() as f:
            cls.rows = list(csv.DictReader(f))

    def test_exact(self):
        shared,post = blocks()
        self.assertEqual(shared[0],3993*24+2944+2)
        self.assertEqual(post[0],259301+3993*65+2*3858*65)
        with (DEST/'exact.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows),30)
        for row in rows:
            for j,key in enumerate(['integer','rows_L1','nnz_L1']):
                self.assertEqual(int(row[key]),shared[j]+int(row['scenarios'])*post[j])
            self.assertEqual(int(row['rows_L3']),int(row['rows_L1'])+2)
            self.assertEqual(int(row['nnz_L3']),int(row['nnz_L1'])+2)

    def test_baseline(self):
        for w,s in self.b.scenarios.items():
            self.assertEqual(bounds(self.c,s.post_caps,True),(0,0))
            self.assertEqual(bounds(self.c,s.post_caps,False)[0],
                             dict(NR=0,S_HIGH=1007,P_HIGH=628,T_HIGH=417,
                                  S_MED=257,P_MED=0,T_MED=0)[w])

    def test_time(self):
        caps = dict(self.b.post_nominal_caps)
        for day,expected in [(0,(2000,84000)),(41,(2000,2000)),(42,(0,0))]:
            caps['zp7->zp8'] = tuple(0 if t==day else 2000 for t in range(65))
            short,bd = bounds(self.c,caps,True)
            self.assertEqual(short,expected[0])
            self.assertEqual(bd,expected[1])

    def test_gamma_and_panel_partition(self):
        get = lambda p: {x['id'] for x in self.rows if x['panel']==p}
        self.assertTrue(get('G1') < get('G2'))
        self.assertTrue(get('BAT') < get('Network') < get('System'))
        self.assertEqual(get('System'),get('XL'))
        self.assertTrue(all(w.startswith('R14_') for w in get('System')-get('Network')))

    def test_upper_and_lower(self):
        for x in self.rows:
            self.assertGreaterEqual(int(x['zero_short_lb']),int(x['any_pre_short_lb']))
            if not int(x['violated_slots']):
                self.assertEqual(int(x['zero_BD_lb']),0)
        self.assertTrue(any(int(x['violated_slots']) and not int(x['zero_short_lb'])
                            for x in self.rows))
