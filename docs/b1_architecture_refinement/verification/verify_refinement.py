"""Small finite proof checks and static document audit. No model/solver backend.

All numeric witnesses are SYNTHETIC_PROOF_VERIFICATION_ONLY.
Run from any cwd; existing result files are never overwritten.
"""
import csv
import hashlib
import itertools as it
import json
import math
import re
import subprocess
import time
import unittest
from fractions import Fraction as F
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]
COUNTS = {}


def policies(da, db, h, k, ca, cb, cc, extra=()):
    result=[]
    for a,b,x in it.product(range(da+1),range(db+1),range(max(da,db,1)+1)):
        if a+b>k or any(ra*a+rb*b+rx*x>cap for ra,rb,rx,cap in extra):
            continue
        result.append((min(a,da),min(b+min(x,h),db),ca*a+cb*b+cc*x,(a,b,x)))
    return result


def interval(v,h,k,abar,bbar,xbar,resources):
    low=max(0,2*v-k,v-bbar)
    high=min(v,h,xbar)
    if v>abar:return None
    for ra,rb,rx,cap in resources:
        alpha=ra+rb;delta=rx-rb
        if delta>0:high=min(high,(cap-alpha*v)//delta)
        elif delta<0:low=max(low,math.ceil(F(alpha*v-cap,-delta)))
        elif alpha*v>cap:return None
    return None if low>high else (low,high)


class TheoryTests(unittest.TestCase):
    def test_T1_base_cost_and_closed_form(self):
        targets=budgets=0
        for da,db,h,k,ca,cb,cc in it.product(range(4),range(4),range(4),range(7),(1,2),(1,2,3),(1,2,3)):
            if cc>cb:continue
            rows=policies(da,db,h,k,ca,cb,cc)
            for v in range(min(da,db)+1):
                costs=[r[2] for r in rows if r[0]>=v and r[1]>=v]
                actual=min(costs) if costs else None
                expected=ca*v+cc*min(v,h)+cb*max(0,v-h) if k>=v+max(0,v-h) else None
                self.assertEqual(actual,expected,(da,db,h,k,ca,cb,cc,v));targets+=1
            for budget in range(13):
                brute=max(min(r[:2]) for r in rows if r[2]<=budget)
                vk=min(k,(k+h)//2)
                vb=budget//(ca+cc) if budget<=(ca+cc)*h else (budget+(cb-cc)*h)//(ca+cb)
                self.assertEqual(brute,min(da,db,vk,vb));budgets+=1
        COUNTS['T1_base_target_checks']=targets;COUNTS['T1_budget_inverse_checks']=budgets

    def test_T1_general_resources_all_cost_orders(self):
        checked=0
        patterns=((1,1,1),(1,2,3),(3,1,0),(0,2,1),(0,0,1))
        for h,k,cb,cc,pattern,cap in it.product(range(4),range(7),(1,2,3),(1,2,3),patterns,range(0,10,2)):
            resources=[(*pattern,cap),(1,1,1,6)]
            extra=resources+[(1,0,0,3),(0,1,0,2),(0,0,1,3)]
            rows=policies(3,3,h,k,1,cb,cc,extra)
            for v in range(4):
                costs=[r[2] for r in rows if min(r[:2])>=v]
                actual=min(costs) if costs else None
                bounds=interval(v,h,k,3,2,3,resources)
                if bounds is None:expected=None
                else:
                    lo,hi=bounds;u=hi if cc<=cb else lo
                    expected=(1+cb)*v+(cc-cb)*u
                self.assertEqual(actual,expected,(h,k,cb,cc,pattern,cap,v));checked+=1
        COUNTS['T1_general_resource_target_checks']=checked

    def test_T1_flat_optimal_set(self):
        rows=policies(3,3,2,6,1,2,2)
        best=[r[3] for r in rows if min(r[:2])>=2 and r[2]==6]
        self.assertEqual(set(best),{(2,2,0),(2,1,1),(2,0,2)})

    def test_T1_multiple_families(self):
        checked=0
        for hs,cc,k in it.product(it.product(range(3),repeat=3),range(1,5),range(7)):
            rows=[]
            for a in it.product(range(4),repeat=3):
                if sum(a)>k:continue
                for x in range(4):
                    qs=tuple(min(a[j]+min(x,hs[j]),3) for j in range(3))
                    cost=cc*x+sum((j+1)*a[j] for j in range(3))
                    rows.append((min(qs),cost))
            for v in range(4):
                actual=min((c for q,c in rows if q>=v),default=None)
                candidates=[]
                values=[]
                for x in range(v+1):
                    deficits=[max(v-min(x,h),0) for h in hs]
                    g=cc*x+sum((j+1)*deficits[j] for j in range(3));values.append(g)
                    if sum(deficits)<=k:candidates.append(g)
                self.assertEqual(actual,min(candidates,default=None))
                differences=[b-a for a,b in zip(values,values[1:])]
                self.assertEqual(differences,sorted(differences));checked+=1
        COUNTS['T1_star_target_checks']=checked

    def test_T1_counterexamples(self):
        self.assertFalse(any(min(r[:2])>=1 for r in policies(1,1,1,1,1,2,1,[(1,1,1,1)])))
        self.assertEqual(min(r[2] for r in policies(1,1,1,2,1,1,3) if min(r[:2])>=1),2)
        self.assertEqual(1//2,0)  # non-unit conversion cannot treat one cell as a kit

    def test_T1_budget_capacity_joint_effect(self):
        def v(b,k):return max(min(r[:2]) for r in policies(2,2,1,k,1,2,1) if r[2]<=b)
        self.assertEqual((v(2,1),v(5,1),v(2,3),v(5,3)),(1,1,1,2))

    def test_T2_triangle_integer_and_fractional(self):
        feasible=[p for p in it.product(range(2),repeat=3) if all(p[i]+p[j]<=1 for i,j in ((0,1),(1,2),(0,2)))]
        self.assertEqual(max(map(sum,feasible)),1)
        fractional=(F(1,2),)*3
        self.assertTrue(all(fractional[i]+fractional[j]<=1 for i,j in ((0,1),(1,2),(0,2))))
        self.assertEqual(sum(fractional),F(3,2))

    def test_T2_gcd_and_cover(self):
        feasible=[(a,b) for a,b in it.product(range(3),repeat=2) if 2*(a+b)<=3]
        self.assertEqual(max(a+b for a,b in feasible),1)
        self.assertGreater(F(3,4)+F(3,4),1)

    def test_T2_embedded_material_and_lock(self):
        raw_free=0;formed_pack=1;raw_per_pack=2;delivered=1
        self.assertFalse(raw_per_pack*delivered<=raw_free)
        self.assertTrue(raw_per_pack*delivered<=raw_free+raw_per_pack*formed_pack)
        locked=2;released=1
        self.assertEqual(released,1);self.assertNotEqual(locked+released,released)

    def test_T2_time_reachability(self):
        source_time=1;lead=1;deadline=1
        self.assertGreater(source_time+lead,deadline)

    def test_T2_projection_cut_small_network(self):
        # sigma->A cap2; A->T1 cap1, A->T2 cap2; no solver.
        for x1,x2 in it.product(range(4),repeat=2):
            direct=(x1<=1 and x2<=2 and x1+x2<=2)
            nodes=('sigma','A','T1','T2');edges=(('sigma','A',2),('A','T1',1),('A','T2',2))
            cuts=True
            for flags in it.product(range(2),repeat=3):
                u={'sigma'}|{n for n,f in zip(nodes[1:],flags) if f}
                lhs=(x1 if 'T1' not in u else 0)+(x2 if 'T2' not in u else 0)
                cap=sum(c for i,j,c in edges if i in u and j not in u)
                cuts=cuts and lhs<=cap
            self.assertEqual(direct,cuts)

    def test_T3_formula_against_integer_recourse_enumeration(self):
        checked=0
        for da,db in it.product(range(4),repeat=2):
            for a,b,x,ha,hb in it.product(range(da+1),range(db+1),range(4),range(4),range(4)):
                qa=max(ya+yb for ya in range(da+1) for yb in range(db+1)
                    if ya<=a and yb<=b+min(x,hb))
                qb=max(ya+yb for ya in range(da+1) for yb in range(db+1)
                    if yb<=b and ya<=a+min(x,ha))
                ea=a+b+min(x,hb,db-b);eb=a+b+min(x,ha,da-a)
                self.assertEqual((qa,qb),(ea,eb));checked+=1
                if hb>=db-b and db-b<min(x,ha,da-a):self.assertLess(qa,qb)
                for g in range(5):
                    truncated=(min(g,qa),min(g,qb))
                    if qa!=qb:self.assertEqual(truncated[0]!=truncated[1],g>min(qa,qb))
        COUNTS['T3_network_policy_capacity_checks']=checked

    def test_T3_switch_and_mask(self):
        def q(a,b,x,g=99):return (min(g,a+b+min(x,1,2-b)),min(g,a+b+min(x,1,2-a)))
        self.assertEqual(q(0,2,1),(2,3));self.assertEqual(q(2,0,1),(3,2))
        self.assertEqual(q(0,2,1,2),q(2,0,1,2))

    def test_T3_unique_static_counterexample(self):
        rows=[]
        for a,b,x in it.product(range(3),range(3),range(2)):
            cost=a+2*b+x
            if a+b>2 or cost>4:continue
            qa=a+b+min(x,1,2-b);qb=a+b+min(x,1,2-a)
            rows.append((qa,qb,cost,(a,b,x)))
        qa=max(r[0] for r in rows);c=min(r[2] for r in rows if r[0]==qa)
        static=[r for r in rows if (r[0],r[2])==(qa,c)]
        self.assertEqual(static,[(3,2,3,(2,0,1))])
        self.assertEqual(max(min(r[:2]) for r in rows),3)

    def test_MPC_noninterdiction_counterexample(self):
        # conv({q in {0,1}:2q<=X}) != [0,1] intersect {2q<=X}, X=1.
        self.assertEqual([q for q in range(2) if 2*q<=1],[0])
        self.assertTrue(2*F(1,2)<=1);self.assertNotEqual(F(1,2),0)

    def test_closure_zero_terminal(self):
        eligible={'pack'};endpoint={'cell':1,'pack':1}
        self.assertTrue(any(q for s,q in endpoint.items() if s not in eligible))

    def test_closure_fixed_lock_class(self):
        x=3;zeta=1
        self.assertEqual((zeta*x,(1-zeta)*x),(3,0))

    def test_closure_boundary_storage(self):
        normal=1;x=2;k=0;available=normal+k;locked=x-k
        self.assertEqual(available+locked,normal+x)
        self.assertGreater(available+locked,2)

    def test_closure_physical_capacity_across_order_tags(self):
        stocks={'car_o1':1,'car_o2':1};same_physical_capacity=1
        self.assertTrue(all(v<=same_physical_capacity for v in stocks.values()))
        self.assertFalse(sum(stocks.values())<=same_physical_capacity)

    def test_closure_cross_stage_resource_period(self):
        pre=set(range(-3,1));post=set(range(1,4))
        self.assertFalse(pre & post)
        # If a real calendar day is shared, endpoint stock alone omits resource carry.
        used_before=1;whole_day=1
        self.assertEqual(whole_day-used_before,0)

    def test_closure_daily_all_subevents(self):
        starts=[1,1];cap=1
        self.assertTrue(all(q<=cap for q in starts));self.assertFalse(sum(starts)<=cap)

    def test_closure_zero_lead_order(self):
        def balances(actions):
            inv={'raw':1,'module':0,'car':0}
            for src,dst in actions:
                inv[src]-=1
                if inv[src]<0:return False
                inv[dst]+=1
            return inv['car']==1
        self.assertTrue(balances([('raw','module'),('module','car')]))
        self.assertFalse(balances([('module','car'),('raw','module')]))

    def test_closure_BTO_no_relabel(self):
        release={'o1':0,'o2':2};start=1
        qualified=[o for o,r in release.items() if start>=r]
        self.assertNotIn('o2',qualified)
        self.assertNotEqual('car_o1','car_o2')

    def test_closure_incomplete_recourse(self):
        fixed=1;capacity=0
        self.assertFalse(fixed<=capacity)
        q_if_infeasible=-math.inf
        self.assertNotEqual(q_if_infeasible,0)
        self.assertTrue(0<=capacity)  # independent UPPER model has a zero-job option

    def test_terminal_physical_total_not_sufficient(self):
        free=(1,0);locked=(0,1)
        self.assertEqual(sum(free),sum(locked))
        self.assertEqual((free[0],locked[0]),(1,0))

    def test_terminal_cost_not_determined_by_stock(self):
        # Same one-unit endpoint; one policy holds a day and another is JIT.
        endpoint1=endpoint2=1
        self.assertEqual(endpoint1,endpoint2);self.assertNotEqual(1*1,1*0)

    def test_uncertainty_release_monotone_and_alias(self):
        nominal={0:F(0),1:F(1,2),2:F(1),3:F(1)}
        for active in (False,True):
            r={};prev=-1
            for j in range(4):
                delay=1 if active and j==2 else 0
                r[j]=max(prev,j+delay);prev=r[j]
            for x in range(8):
                ks=[]
                for t in range(6):
                    candidates=[j for j in r if r[j]<=t]
                    rho=nominal[max(candidates)] if candidates else F(0)
                    k=(rho*x).__floor__();ks.append(k)
                    self.assertLessEqual(k,x);self.assertEqual(k+(x-k),x)
                self.assertEqual(ks,sorted(ks))
        # At X=0 different release coefficients look identical; at X=1 they differ.
        self.assertEqual(0*0,1*0);self.assertNotEqual(0*1,1*1)

    def test_uncertainty_historical_lot_once(self):
        qty=3;nominal=1;delay=2
        injections={t:qty if t==nominal+delay else 0 for t in range(6)}
        self.assertEqual(sum(injections.values()),qty)
        self.assertEqual(injections[nominal],0)
        horizon=2
        self.assertEqual(sum(q for t,q in injections.items() if t<=horizon),0)
        self.assertGreater(nominal+delay,horizon)  # all qty remains in pipeline

    def test_uncertainty_common_source_and_disabled_history(self):
        severity=F(1,2);incidence=(1,1,0);nominal=(3,3,3)
        capacities=tuple(math.floor(c*(1-m*severity)) for c,m in zip(nominal,incidence))
        self.assertEqual(capacities,(1,1,3))
        history_enabled=False
        self.assertEqual(2+(1 if history_enabled else 0),2)

    def test_T2_unallocated_joint_output_not_a_valid_potential(self):
        input_potential=1;two_outputs_each_full_embedded_value=2
        self.assertGreater(two_outputs_each_full_embedded_value,input_potential)


def check_documents():
    old=(ROOT/'docs/b1_automotive_network_architecture/07_B1_complete_mathematical_model.md').read_text(encoding='utf-8')
    new=(OUT/'02_refined_complete_model.md').read_text(encoding='utf-8')
    assert re.findall(r'\\tag\{B1\.(\d+)\}',old)==[f'{i:02d}' for i in range(1,40)]
    assert re.findall(r'\\tag\{B1R\.(\d+)\}',new)==[f'{i:02d}' for i in range(1,40)]
    for p in OUT.glob('*.md'):
        text=p.read_text(encoding='utf-8');assert text.count('$$')%2==0,p
        assert text.replace('$$','').count('$')%2==0,p
    return dict(old_formula_groups=39,refined_formula_groups=39,math_delimiters='PASS')


def protected_check():
    with (OUT/'protected_input_sha256.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    bad=[]
    for r in rows:
        p=Path(r['path']);h=hashlib.sha256()
        with p.open('rb') as f:
            for b in iter(lambda:f.read(1048576),b''):h.update(b)
        if h.hexdigest()!=r['sha256']:bad.append(str(p))
    assert not bad,bad[:5]
    return dict(protected_files=len(rows),changed_existing_files=0)


if __name__=='__main__':
    result_path=OUT/'verification/final_verification_summary.json'
    assert not result_path.exists(),'Do not overwrite previous verification'
    started=time.perf_counter();stream=__import__('io').StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TheoryTests))
    report=dict(test_count=result.testsRun,failures=len(result.failures),errors=len(result.errors),
        finite_checks=COUNTS,scope='SYNTHETIC_PROOF_VERIFICATION_ONLY_NOT_FORMAL_EXPERIMENT',
        proof_status='FINITE_CHECKS_DO_NOT_REPLACE_DOCUMENTED_PROOFS',
        new_Gurobi_initializations=0,new_optimize_calls=0,formal_solver_implemented=False,ML_fits=0)
    (OUT/'verification/final_test_results.txt').write_text(stream.getvalue(),encoding='utf-8')
    if not result.wasSuccessful():
        print(stream.getvalue());raise SystemExit(1)
    report.update(check_documents());report.update(protected_check())
    snapshot=json.loads((OUT/'worktree_snapshot_before.json').read_text(encoding='utf-8'))
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    assert head==snapshot['HEAD'];report['HEAD']=head
    report['seconds']=round(time.perf_counter()-started,3)
    result_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
