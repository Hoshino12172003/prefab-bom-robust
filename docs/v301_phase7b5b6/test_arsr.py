import unittest
from collections import Counter
import gurobipy as gp
from arsr import load,facts,DATA,reduce_panel
from dispatch import requests


class Audit(unittest.TestCase):
    def test_day_zero(self):
        for path in DATA.glob('C-*.json'):
            i=load(path.stem,128).inst
            producer={s:a for a in i.activities.values() for s,_ in a.outputs}
            need=Counter()
            def visit(s,d,q):
                a=producer[s]
                start=d-a.lead
                if start==0:
                    for r,v in a.uses:
                        need[r]+=v*q
                for p,v in a.inputs:
                    visit(p,start,v*q)
            first=0
            for o in i.orders.values():
                if o.due==len(i.pre_days):
                    visit(o.shipment,o.due,o.quantity)
                    first+=o.quantity
            for w,(loss,r,cap,units) in facts(path.stem,i)[0].items():
                self.assertEqual(need[r],first*units)
                self.assertGreater((first-loss+1)*units,cap+int(i.budget))

    def test_prefix(self):
        for n,k in [(16,2),(32,4),(64,5),(128,10)]:
            small,safe,proof=reduce_panel(load('C-S-01',n))
            self.assertEqual(len(small.inst.scenarios),k)
            self.assertIn(proof['anchor'],small.inst.scenarios)
            self.assertEqual(len(safe),n-k)

    def test_build(self):
        with gp.Env(empty=True) as env:
            env.setParam('LogToConsole',0)
            env.start()
            for method in ('D+ARSR','G+ARSR','G+D+R+J+ARSR'):
                events=[]
                gen=requests(load('C-S-01',32),method,env,events.append)
                self.assertEqual(next(gen).Status,gp.GRB.LOADED)
                gen.close()
                self.assertEqual(events[0]['proof']['anchor'],'W023')


if __name__=='__main__':
    unittest.main()
