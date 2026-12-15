import csv
import json
import unittest
from collections import Counter
from dataclasses import replace
from fractions import Fraction

from prefab_v301 import benchmark_c as c
from prefab_v301.adapter import InputError


class DatasetC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sample = c.load('C-S-01',16).inst

    def test_registry(self):
        with (c.OUT/'instances.csv').open() as f:
            index = list(csv.DictReader(f))
        self.assertFalse(c.SPEC['execution_authorized'])
        self.assertEqual(len(index),120)
        self.assertEqual(len({r['input_sha256'] for r in index}),120)
        self.assertEqual(len({r['seed'] for r in index}),30)
        for r in index:
            name,n = r['id'].split('-R')
            i = c.load(name,int(n)).inst
            self.assertEqual(i.evidence_admission,'SYNTHETIC_ALGORITHM_BENCHMARK_ONLY')
            self.assertEqual(len(i.scenarios),int(n))
            self.assertEqual(c.sizes(i),(int(r['integer_L1']),int(r['rows_L1'])))
            self.assertEqual(json.loads((c.DATA/(name+'.json')).read_text())['identities'][n],
                             r['input_sha256'])

    def test_witness_and_component_totals(self):
        networks = set()
        for path in sorted(c.DATA.glob('C-*.json')):
            rec = json.loads(path.read_text())
            row = rec['draw']
            networks.add(c.fingerprint([row['branches'],sorted(row['codes'])]))
            b,x,y,ref,loads = c.network(row)
            scenes,events = c.shocks(row,b,loads)
            i = c.compile_panel(b,scenes,128).inst
            self.assertEqual(len(set(row['codes'])),len(row['codes']))
            self.assertEqual(c.replay(i,'PRE',ref,{}).prep_cost,i.budget)
            tr = c.replay(i,'POST',x,y,scenario='NR',protection={})
            self.assertEqual((tr.terminal,tr.on_time,tr.backlog_vehicle_days),({},sum(y.values()),0))
            purchases = Counter()
            for (t,k),q in x.items():
                if k.startswith('buy'):
                    purchases[k] += q
            for j,branch in enumerate(row['branches']):
                self.assertEqual(purchases[f'buyG{j}'],branch['common']*sum(y.values()))
                for value,tag in enumerate('AB'):
                    vehicles = sum(o.quantity for o in i.orders.values()
                                   if o.product_config[j]==str(value))
                    self.assertGreater(vehicles,0)
                    self.assertEqual(purchases[f'buy{tag}{j}'],branch['stages']*vehicles)
            # Independent full-calendar reconstruction and partial-order check.
            groups = {}
            for w,r,t,p in events:
                v = scenes[w].post_caps
                self.assertEqual([a for a in v if v[a]!=i.post_nominal_caps[a]],[r])
                loss,d,h = c.SPEC['profiles'][p]
                for day,q in enumerate(i.post_nominal_caps[r]):
                    remain = min(h+1,max(0,t+d+h-day)) if day>=t else 0
                    self.assertEqual(v[r][day],q*(4*(h+1)-loss*remain)//(4*(h+1)))
                self.assertTrue(any(loads[day,r]>a for day,a in enumerate(v[r])))
                for old in groups.setdefault(r,[]):
                    self.assertTrue(any(a>b for a,b in zip(old,v[r])))
                    self.assertTrue(any(a<b for a,b in zip(old,v[r])))
                groups[r].append(v[r])
        self.assertEqual(len(networks),30)

    def test_nested(self):
        i = self.sample
        for n in (32,64,128):
            bigger = c.load('C-S-01',n).inst
            self.assertEqual(list(i.scenarios.values()),list(bigger.scenarios.values())[:n//2])
            self.assertEqual(replace(i,experiment_id=bigger.experiment_id,
                                     experiment_sha256=bigger.experiment_sha256,
                                     scenarios=bigger.scenarios),bigger)
            i = bigger

    def test_unregistered_panel(self):
        with self.assertRaises(InputError):
            c.load('C-S-01',17)

    def test_missing_components(self):
        i,x,y,ref,_ = c.network(c.draw('S',1))
        with self.assertRaises(InputError):
            c.replay(i,'PRE',{key:v for key,v in ref.items() if key[1]!='buyG0'},{})

    def test_budget(self):
        i,_,_,ref,_ = c.network(c.draw('S',1))
        with self.assertRaises(InputError):
            c.replay(replace(i,budget=i.budget-Fraction(1,100)),'PRE',ref,{})

    def test_interruption(self):
        _,x,y,_,_ = c.network(c.draw('S',1))
        with self.assertRaises(InputError):
            c.replay(self.sample,'POST',x,y,scenario='W001',protection={})

    def test_reveal(self):
        i,_,_,ref,_ = c.network(c.draw('S',1))
        with self.assertRaises(InputError):
            c.replay(i,'PRE',{(t+1,k):v for (t,k),v in ref.items()},{})

    def test_native_counts(self):
        with (c.OUT/'native.csv').open() as f:
            for r in csv.DictReader(f):
                data = c.load(r['id'].split('-R')[0],16)
                self.assertEqual(r['input_sha256'],data.identity())
                self.assertEqual(c.sizes(data.inst),(int(r['integer']),int(r['rows'])))
