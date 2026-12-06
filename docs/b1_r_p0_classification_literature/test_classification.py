"""Run: python -B -m unittest discover -s docs/b1_r_p0_classification_literature -p test_*.py -v"""
import csv, importlib.util, itertools, json, pathlib, sys, unittest
sys.dont_write_bytecode=True
HERE=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('p0_recompute',HERE/'recompute.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class ClassificationTests(unittest.TestCase):
    def test_partition_exhaustive_and_disjoint(self):
        production=r.load_prior()
        for x in itertools.product(range(5),repeat=5):
            raw=x[0]>0;dedicated=sum(x[1:])>0
            flags=[raw and not dedicated,not raw and dedicated,raw and dedicated,not raw and not dedicated]
            self.assertEqual(sum(flags),1,x)
            self.assertEqual(production.inventory_form(x),r.FORMS[flags.index(True)],x)

    def test_all_zero_and_all_positive_support_patterns(self):
        self.assertEqual(r.independent_form((0,0,0,0,0)),'ZERO')
        for x in itertools.product(range(2),repeat=5):
            self.assertIn(r.independent_form(x),r.FORMS)

    def test_upstream_and_downstream_dedicated_is_pure(self):
        for a,b,u,v in itertools.product(range(3),repeat=4):
            if a+b>0 and u+v>0:
                self.assertEqual(r.load_prior().inventory_form((0,a,b,u,v)),'PURE_DEDICATED')

    def test_all_endpoint_policies_reconstructed(self):
        self.assertEqual(set(r.policies()),set(r.load_prior().POLICIES))
        self.assertEqual(len(r.policies()),51)
        self.assertEqual(sum(r.expense(x)<=5 for x in r.policies()),29)

    def test_omitted_policies_restore_single_form_comparator(self):
        # CE9: upstream A1 and downstream B1 are one dedicated form, V=2, cost=5.
        x=(0,1,0,0,1)
        self.assertEqual(r.independent_form(x),'PURE_DEDICATED')
        self.assertEqual(r.expense(x),5)
        self.assertEqual(r.service(x,1,1,2),2)
        legacy=lambda z:not sum(z[1:]) or z[0]==0 and z[3:]==(0,0) or z[:3]==(0,0,0)
        self.assertFalse(legacy(x))
        pp=[z for z in r.policies() if r.expense(z)<=5]
        self.assertEqual(max(r.service(z,1,1,2) for z in pp if legacy(z)),1)
        self.assertEqual(max(r.service(z,1,1,2) for z in pp if r.independent_form(z)!='MIXED_RAW_DEDICATED'),2)

    def test_all_25_results_and_witnesses(self):
        with (HERE/'corrected_mixed_vs_single_results.csv').open(encoding='utf-8-sig') as f:
            rows=list(csv.DictReader(f))
        self.assertEqual({(int(z['F']),int(z['J'])) for z in rows},set(itertools.product(range(5),repeat=2)))
        for z in rows:
            self.assertEqual(sum(int(z[k+'_count']) for k in r.FORMS),int(z['feasible_policies']))
            for k in r.FORMS:
                for x in json.loads(z[k+'_optima']):
                    self.assertEqual(r.independent_form(tuple(x)),k)
                    self.assertEqual(r.service(tuple(x),1,int(z['F']),int(z['J'])),int(z[k+'_V']))
                    self.assertEqual(r.expense(x),int(z[k+'_C']))
            self.assertEqual(z['strict_gain']=='True',int(z['MIXED_RAW_DEDICATED_V'])>int(z['best_single_form']))

    def test_t12_proof_block_unchanged_from_baseline(self):
        import subprocess
        p='docs/b1_r_structural_theory_development/t1_flexibility_commitment_theory.md'
        original=subprocess.check_output(['git','show','396e45a94188b3a10954333ec7ae895b4e121810:'+p],cwd=r.ROOT).decode('utf-8')
        current=(r.ROOT/p).read_text(encoding='utf-8')
        extract=lambda s:s.split('**S-T1.2')[1].split('严格混合：')[0].replace('\r\n','\n')
        self.assertEqual(extract(original),extract(current))

    def test_t11_adaptive_and_fixed_closed_form(self):
        for g,d,H,F,J in itertools.product(range(5),range(1,4),range(4),range(4),range(4)):
            c=min(d,H,F,J)
            self.assertEqual(r.service((g,0,0,0,0),H,F,J,d),min(g,c))
            fixed=max(min(a,b,c) for a,b in itertools.product(range(g+1),repeat=2) if a+b<=g)
            self.assertEqual(fixed,min(g//2,c))

    def test_t13_bom_quota_corollary(self):
        for ra,rb,g,ca,cb in itertools.product(range(1,4),range(1,4),range(7),range(4),range(4)):
            adaptive=min(g//ra,g//rb,ca,cb)
            fixed=max(min(a//ra,b//rb,ca,cb) for a,b in itertools.product(range(g+1),repeat=2) if a+b<=g)
            for target in range(5):
                self.assertEqual(adaptive>=target,ra*target<=g and rb*target<=g and target<=min(ca,cb))
                self.assertEqual(fixed>=target,target*(ra+rb)<=g and target<=min(ca,cb))

    def test_t3_formula_and_strict_truncation_boundary(self):
        for g,a,b,H,F,J in itertools.product(range(4),range(3),range(3),range(4),range(5),range(5)):
            qa=a+b+min(g,H,2-b);qb=a+b+min(g,H,2-a)
            self.assertEqual(r.flow((g,a,b,0,0),0,H,F,J),min(F,J,qa))
            self.assertEqual(r.flow((g,a,b,0,0),H,0,F,J),min(F,J,qb))
            if qa<qb:self.assertEqual(min(F,J,qa)<min(F,J,qb),min(F,J)>qa)

    def test_i1_all_optima_switch_and_biased_policy_counterexample(self):
        pp=[x for x in r.policies() if r.expense(x)<=4]
        a=r.best(pp,1,1,4);b=r.best(pp,1,2,4)
        self.assertEqual(a[:2],(2,4));self.assertEqual(b[:2],(2,3))
        self.assertEqual({sum(x[3:]) for x in a[2]},{1})
        self.assertEqual({sum(x[3:]) for x in b[2]},{0})
        biased=[(1,0,2,0,0),(1,2,0,0,0)]
        self.assertEqual([(r.flow(x,0,1,4,4),r.flow(x,1,0,4,4)) for x in biased],[(2,3),(3,2)])
        self.assertEqual(r.service((1,1,1,0,0),1,4,4),3)
        self.assertTrue(all(r.service(x,1,4,4)==2 and r.expense(x)==5 for x in biased))

    def test_original_counterexamples_retained(self):
        import io,subprocess
        p='docs/b1_r_structural_theory_development/theorem_counterexample_register.csv'
        original=subprocess.check_output(['git','show','396e45a94188b3a10954333ec7ae895b4e121810:'+p],cwd=r.ROOT).decode('utf-8-sig')
        before=list(csv.DictReader(io.StringIO(original)))
        with (r.ROOT/p).open(encoding='utf-8-sig') as f:after=list(csv.DictReader(f))
        self.assertEqual(after[:len(before)],before)
        self.assertEqual([z['id'] for z in before],['CE'+str(i) for i in range(1,9)])
        self.assertEqual(after[-1]['id'],'CE9')

if __name__=='__main__':unittest.main()
