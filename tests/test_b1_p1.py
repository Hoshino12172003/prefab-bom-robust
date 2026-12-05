"""B1-P1 only: exact arithmetic, finite references, positive/negative tests, no SDK."""
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
import importlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import subprocess
import os
from unittest.mock import patch

from prefab_b1_p1.schema import validate_instance, zero_order
from prefab_b1_p1.synthetic import catalog, build_case, reference_witness, simple, nominal, activity, state, resource, t1_reference
from prefab_b1_p1.direct import build_direct
from prefab_b1_p1.replay import replay
from prefab_b1_p1.risk import damage, deduplicate, generate_scenarios
from prefab_b1_p1.execution import execute_authorized, execute_layers, certify, scaled, fix_terminal_policy, policy_set_queries
from prefab_b1_p1.linear import Expr


class B1Tests(unittest.TestCase):
    def setUp(self):
        self.cases={c['instance']['id']:c for c in catalog()}

    def witness(self,name):
        c=self.cases[name];m=build_case(c);v=replay(m,*reference_witness(c));return m,v

    def bad(self,d):
        with self.assertRaises((ValueError,KeyError,TypeError)):
            validate_instance(d)

    def test_all_frozen_schemas(self):
        for c in self.cases.values():validate_instance(c['instance'])

    def test_all_feasible_hand_witnesses_and_costs(self):
        for name,c in self.cases.items():
            if not c['expected']['feasible']:continue
            m,v=self.witness(name)
            self.assertEqual(m.audit(v),[],name)
            self.assertEqual(v['eta'],c['expected']['service'],name)
            self.assertEqual(m.context['cost'].value(v),c['expected']['cost'],name)

    def test_every_T1_optimal_policy_has_a_full_flow_witness(self):
        for name,c in self.cases.items():
            if not name.startswith('T1_') or name=='T1_star':continue
            for policy in c['expected']['optimal_policies']:
                case=deepcopy(c);case['expected']['optimal_policies']=[policy]
                m=build_case(case);v=replay(m,*reference_witness(case))
                self.assertEqual(m.audit(v),[],(name,policy))
                self.assertEqual(m.context['cost'].value(v),c['expected']['cost'])

    def test_missing_parameter_rejected(self):
        d=simple();del d['budget'];self.bad(d)

    def test_unsupported_fields_not_silently_ignored(self):
        d=simple();d['normal_locked_inventory']={'raw':1};self.bad(d)

    def test_unknown_evidence_rejected(self):
        d=simple();d['parameter_evidence']['cost']['category']='UNKNOWN';self.bad(d)

    def test_unbounded_purchase_rejected(self):
        d=self.cases['legal_JIT']['instance'];d['activities'][0]['max_batch']=None;self.bad(d)

    def test_negative_lead_rejected(self):
        d=simple();d['activities'][0]['lead']=-1;self.bad(d)

    def test_MTS_rejected(self):
        d=simple();d['order_mode']='MTS';self.bad(d)

    def test_free_production_rejected(self):
        d=simple();d['activities'][0]['inputs']={};self.bad(d)

    def test_inactive_state_qualification_rejected(self):
        d=simple();d['activities'][0]['inputs']={'nonexistent':1};self.bad(d)

    def test_float_coefficient_rejected(self):
        d=simple();d['activities'][0]['cost']=0.0;self.bad(d)

    def test_transport_cannot_change_material_or_node_identity(self):
        d=self.cases['L3_OEM']['instance'];d['states'][1]['material']='different';self.bad(d)

    def test_supply_resource_counts_arrival_not_departure(self):
        d=self.cases['window_1']['instance'];d['resources']=[resource('supply',1,1,1,1,'S',tail=1)]
        d['activities'][0]['resources']={'supply':{'0':1}};self.bad(d)
        d['activities'][0]['resources']={'supply':{'1':1}};d['scenarios']=[nominal(d)];validate_instance(d)

    def test_safe_bound_required(self):
        d=simple();d['states'][1]['bound']=0;self.bad(d)

    def test_empty_risk_set_rejected(self):
        d=simple();d['scenarios']=[];self.bad(d)

    def test_duplicate_order_rejected(self):
        d=simple();d['orders']*=2;self.bad(d)

    def test_zero_day_cycle_rejected(self):
        d=self.cases['multilevel']['instance'];d['activities'].append(activity('back','POST',{'mid':1},{'raw':1}));self.bad(d)

    def test_zero_day_self_cycle_rejected(self):
        d=simple();d['activities'].append(activity('loop','POST',{'raw':1},{'raw':1}));self.bad(d)

    def test_zero_topological_chain(self):
        d=self.cases['multilevel']['instance'];self.assertEqual(zero_order(d['activities'],'POST'),['convert','assemble'])

    def test_explicit_event_order_must_follow_dependencies(self):
        d=self.cases['multilevel']['instance'];d['zero_event_order']['POST']=['assemble','convert'];self.bad(d)

    def test_event_order_is_not_implicitly_filled(self):
        d=simple();del d['zero_event_order'];self.bad(d)

    def test_no_prep_car_assembly(self):
        d=simple();d['activities'][0]['phase']='PRE';self.bad(d)

    def test_no_initial_or_purchased_BTO_car(self):
        d=simple();d['states'][1]['initial']=1;self.bad(d)
        d=simple();d['activities'].append(activity('buycar','POST',{}, {'car':1},kind='PURCHASE'));self.bad(d)

    def test_BTO_release_has_no_early_column(self):
        m,v=self.witness('BTO_release')
        self.assertNotIn('q|POST|NR|assemble|1',m.variables)
        self.assertEqual(v['q|POST|NR|assemble|2'],1)

    def test_car_cannot_serve_another_order(self):
        m,v=self.witness('shared_component');v['y|NR|o2|1']=1
        self.assertTrue(m.audit(v))

    def test_material_balance_detects_created_stock(self):
        m,v=self.witness('no_risk');key=next(k for k in v if k.startswith('F|NR|raw|'));v[key]+=1
        self.assertTrue(any(x.startswith('post_balance') for x in m.audit(v)))

    def test_negative_intermediate_inventory_detected(self):
        m,v=self.witness('multilevel');key=next(k for k in v if k.startswith('F|NR|mid|'));v[key]=-1;self.assertTrue(m.audit(v))

    def test_joint_output_consumed_once(self):
        m,v=self.witness('multi_input_output')
        self.assertEqual(v['q|POST|NR|coprocess|1'],1);self.assertEqual(v['eta'],2)
        v['q|POST|NR|coprocess|1']=2;self.assertTrue(m.audit(v))

    def test_terminal_nonprotective_state_zero(self):
        m,v=self.witness('no_risk');self.assertEqual(m.variables['X|raw']['ub'],'0')
        v['X|raw']=1;self.assertTrue(m.audit(v))

    def test_fixed_locked_class_cannot_be_relabelled(self):
        d=self.cases['locked_release']['instance'];d['states'][0]['locked']='decision';self.bad(d)

    def test_pure_physical_cohort_immunity_relabel_rejected(self):
        d=simple();d['states'].append(state('immune_raw',material='raw',terminal=True))
        d['activities'].append(activity('relabel','PRE',{'raw':1},{'immune_raw':1}));self.bad(d)

    def test_release_monotonicity(self):
        d=self.cases['locked_release']['instance'];d['scenarios'][0]['release']['raw']['2']='0';self.bad(d)

    def test_boundary_floor_and_no_double_release(self):
        m,v=self.witness('locked_release')
        self.assertEqual([v[f'K|NR|raw|{t}'] for t in range(3)],[0,0,1])
        v['K|NR|raw|1']=1;self.assertTrue(any('floor_' in e for e in m.audit(v)))

    def test_boundary_full_release_counted_once(self):
        d=deepcopy(self.cases['locked_release']['instance']);d['scenarios'][0]['release']['raw']={str(t):'1' for t in range(3)}
        m=build_direct(d);v=replay(m,{('PRE','','purchase',0):1,('POST','NR','assemble',1):1},{('NR','o',1):1})
        self.assertEqual(m.audit(v),[]);self.assertEqual(v['F|NR|raw|0'],1)

    def test_locked_inventory_still_occupies_common_storage(self):
        d=deepcopy(self.cases['locked_release']['instance']);d['states'][0]['initial']=1;d['states'][0]['capacity']=1
        m=build_direct(d);v=replay(m,{('PRE','','purchase',0):1},{})
        self.assertTrue(any('REVEAL' in x for x in m.audit(v)))

    def test_physical_labels_share_storage(self):
        d=simple();d['states'].append(state('raw_tag',material='raw',initial=1,cap=1));d['states'][0]['capacity']=1;d['states'][0]['pre_capacity']=1
        m=build_direct(d);v=replay(m,{},{});self.assertTrue(any('stockcap' in x for x in m.audit(v)))

    def test_dedicated_pre_storage_not_normal_shared_storage(self):
        d=deepcopy(self.cases['legal_JIT']['instance']);d['states'][0].update(initial=1,pre_capacity=1,capacity=2)
        m=build_direct(d);v=replay(m,{('PRE','','purchase',0):1},{})
        self.assertEqual(m.audit(v),[])

    def test_day_capacity_sums_all_zero_subevents(self):
        d=self.cases['multi_input_output']['instance'];d['resources']=[resource('shared',0,1,1,0)]
        for a in d['activities']:
            if a['kind']=='ASSEMBLY':a['resources']={'shared':{'0':1}}
        d['scenarios']=[nominal(d)];m=build_direct(d);v=replay(m,*reference_witness(dict(instance=d,expected={'feasible':True,'service':2})))
        self.assertTrue(any('resource|POST|NR|shared|1'==x for x in m.audit(v)))

    def test_total_preparation_quota_not_daily_capacity(self):
        d=deepcopy(self.cases['nonzero_exposure']['instance']);d['resources'][0]['total_pre']=0
        m=build_direct(d);v=replay(m,{('PRE','','purchase',-1):1},{})
        self.assertTrue(any(x.startswith('quota') for x in m.audit(v)))

    def test_resource_tail_missing_rejected(self):
        d=simple();d['resources']=[resource('r',0,1,2,0)]
        d['activities'][0]['resources']={'r':{'1':1}};self.bad(d)

    def test_fixed_history_arrives_once_and_late_lot_remains(self):
        m,v=self.witness('history');self.assertEqual(m.context['pipelines']['NR']['historical'],['lot2'])
        self.assertEqual(v['F|NR|raw|0'],1)

    def test_history_duplicate_and_initial_overlap_rejected(self):
        d=self.cases['history']['instance'];d['history']*=2;self.bad(d)
        d=deepcopy(self.cases['history']['instance']);d['history'][0]['in_initial']=True;self.bad(d)

    def test_history_delay_not_departure_damage(self):
        d=deepcopy(self.cases['history']['instance']);d['scenarios'][0]['history_delay']['lot1']=2
        m=build_direct(d);v=replay(m,{},{});self.assertEqual(m.audit(v),[])
        self.assertEqual(set(m.context['pipelines']['NR']['historical']),{'lot1','lot2'})

    def test_history_continuous_occupation(self):
        d=simple();d['resources']=[resource('r',0,1,1,0)]
        d['history']=[dict(id='past',state='raw',quantity=1,dispatch=0,arrival=2,in_initial=False,occupation={'r':1})]
        d['activities'][0]['resources']={'r':{'0':1}};d['scenarios']=[nominal(d)]
        m=build_direct(d);v=replay(m,{('POST','NR','assemble',1):1},{('NR','o',1):1})
        self.assertIn('resource|POST|NR|r|1',m.audit(v))

    def test_fixed_plan_conflict_preserved(self):
        m=build_case(self.cases['plan_FIXED']);v=replay(m,{},{});self.assertIn('plan|NR|0',m.audit(v))
        m,v=self.witness('plan_UPPER');self.assertEqual(m.audit(v),[])

    def test_invalid_plan_mode_rejected(self):
        d=simple();d['plan_mode']='AUTO_REPAIR';self.bad(d)

    def test_positive_lead_no_early_output(self):
        m,v=self.witness('B0_map_Cell')
        self.assertNotIn('q|PRE||buykit|0',m.variables)
        q={('PRE','','buykit',-20):1,('POST','NR','postpack',1):1,('POST','NR','postship',1):1}
        bad=replay(m,q,{})
        self.assertTrue(any(x.startswith('F|') for x in m.audit(bad)))

    def test_post_horizon_start_preserved_for_FIXED(self):
        d=simple();d['activities'][0]['lead']=1
        d['zero_event_order']['POST']=[]
        m=build_direct(d);self.assertIn('q|POST|NR|assemble|1',m.variables)
        v=replay(m,{('POST','NR','assemble',1):1},{})
        self.assertEqual(m.audit(v),[]);self.assertEqual(m.context['pipelines']['NR']['new'].value(v),1)

    def test_nonanticipativity_one_preparation_block(self):
        m,v=self.witness('T1_base')
        self.assertTrue(all('|R1|' not in k and '|R2|' not in k for k in m.variables if m.variables[k]['stage']=='PRE'))
        self.assertEqual(sum(k.startswith('q|PRE|') for k in m.variables),3)

    def test_budget_incremental_cost_and_no_terminal_value(self):
        m,v=self.witness('T1_base');self.assertEqual(m.context['cost'].value(v),4)
        v['q|PRE||purchase|0']+=1;self.assertIn('budget',m.audit(v))

    def test_legal_JIT_exposure_zero(self):
        m,v=self.witness('legal_JIT');self.assertEqual(m.context['exposure']['raw'].value(v),0)

    def test_nonzero_inventory_exposure_and_pipeline_exclusion(self):
        m,v=self.witness('nonzero_exposure');self.assertEqual(m.context['exposure']['raw'].value(v),1)
        m,v=self.witness('pipeline_cost');self.assertEqual(m.context['exposure']['raw'].value(v),0)

    def test_order_backlog_and_pipeline_derived_accounting(self):
        from prefab_b1_p1.replay import operational_accounting
        m,v=self.witness('pipeline_cost');a=operational_accounting(m,v)
        self.assertEqual(a['orders']['NR']['o']['unmet'],0)
        self.assertEqual(a['pre_pipeline_batches']['purchase']['-1'],1)
        self.assertEqual(a['pre_pipeline_batches']['purchase']['0'],0)

    def test_new_scenario_changes_recourse_not_X(self):
        m,v=self.witness('T1_base');self.assertEqual(m.context['services']['R1'].value(v),1)
        self.assertEqual(m.context['services']['R2'].value(v),1)

    def test_risk_ranking_flip_mask_and_third_cap(self):
        for name,expected in [('T3_flip_left',[2,3]),('T3_flip_right',[3,2]),('T3_shared_mask',[1,1]),('T3_third_cap',[2,2])]:
            m,v=self.witness(name);self.assertEqual([e.value(v) for e in m.context['services'].values()],expected)

    def test_T1_closed_form_general_domain(self):
        for da,db,h,k,ca,cb,cc in product(range(1,4),range(1,4),range(3),range(5),(1,2),(1,2,3),(1,2)):
            if cc>cb:continue
            for target in range(min(da,db)+1):
                rows=[]
                for a,b,x in product(range(da+1),range(db+1),range(4)):
                    if a+b<=k and min(a,b+min(x,h))>=target:rows.append(ca*a+cb*b+cc*x)
                actual=min(rows) if rows else None
                expected=ca*target+cc*min(target,h)+cb*max(0,target-h) if k>=target+max(0,target-h) else None
                self.assertEqual(actual,expected)

    def test_T1_general_resource_interval(self):
        for v,h,k in product(range(4),range(4),range(7)):
            low=max(0,2*v-k);high=min(v,h)
            feasible=[(a,b,x) for a,b,x in product(range(4),repeat=3) if a+b<=k and a+b+x<=4 and min(a,b+min(x,h))>=v]
            self.assertEqual(bool(feasible),low<=high and 2*v<=4)

    def test_T1_counterexample_lack_common_supply(self):
        rows=t1_reference(1,1,1,1,2,1,2,1,1);self.assertEqual(rows['service'],0)

    def test_T1_star_no_duplication_of_shared_input(self):
        for x in range(3):
            deficits=[max(0,1-min(x,h)) for h in (0,1,2)]
            self.assertGreaterEqual(sum(deficits),1)
        m,v=self.witness('T1_star');self.assertEqual(m.audit(v),[])

    def test_T2_triangle_exact_integer_and_fractional_reference(self):
        feasible=[p for p in product((0,1),repeat=3) if p[0]+p[1]<=1 and p[1]+p[2]<=1 and p[0]+p[2]<=1]
        self.assertEqual(max(map(sum,feasible)),1);self.assertEqual(sum([F(1,2)]*3),F(3,2))

    def test_multiple_optima_kept(self):
        expected=self.cases['T1_equal_cost_multiopt']['expected'];self.assertGreater(len(expected['optimal_policies']),1)

    def test_risk_exact_dedup_ignores_names_not_release_functions(self):
        d=self.cases['locked_release']['instance'];a=deepcopy(d['scenarios'][0]);b=deepcopy(a);b['id']='alias'
        representatives,aliases=deduplicate([a,b]);self.assertEqual(len(representatives),1)
        b['release']['raw']['0']='1/3';self.assertEqual(len(deduplicate([a,b])[0]),2)

    def test_dedup_normalizes_exact_rational_notation(self):
        d=self.cases['locked_release']['instance'];a=deepcopy(d['scenarios'][0]);b=deepcopy(a);b['id']='alias'
        b['release']['raw']['0']='2/4';self.assertEqual(len(deduplicate([a,b])[0]),1)

    def risk_design(self,d):
        return dict(events=[dict(id='e',source='common',onset=1,duration=1,severity='1',recovery=['1/2','1'],weight=1,interfaces='SPDHL')],
                    incidence={r['id']:{'common':1} for r in d['resources']},Gamma=1,incompatible_pairs=[],
                    nominal_release={s['id']:{str(t):'1' for t in range(d['H']+1)} for s in d['states'] if s['locked']},
                    lock_delay={},history_delay={})

    def test_risk_profile_onset_duration_recovery(self):
        event=self.risk_design(simple())['events'][0]
        self.assertEqual([damage(event,t) for t in range(5)],[0,1,F(1,2),0,0])

    def test_common_source_resource_coupling(self):
        d=self.cases['T1_base']['instance'];design=self.risk_design(d)
        scenarios,aliases=generate_scenarios(d,design)
        self.assertEqual(len(scenarios),2)
        shocked=next(s for s in scenarios if s['id']=='e')
        self.assertTrue(all(profile['1']==0 for profile in shocked['capacity'].values()))

    def test_optional_event_budget_not_probability(self):
        d=self.cases['T1_base']['instance'];design=self.risk_design(d);design['Gamma']=0
        self.assertEqual(len(generate_scenarios(d,design)[0]),1)

    def test_risk_lock_delay_preserves_cumulative_order(self):
        d=deepcopy(self.cases['locked_release']['instance']);d['resources']=[resource('lock',0,2,1,0)]
        design=self.risk_design(d);design['lock_delay']={'raw':dict(resource='lock',by_event={'e':2})}
        scenarios,aliases=generate_scenarios(d,design)
        for omega in scenarios:
            values=list(map(F,omega['release']['raw'].values()));self.assertEqual(values,sorted(values))

    def test_explicit_history_delay_preserves_quantity(self):
        d=self.cases['history']['instance'];d['resources']=[resource('route',0,2,1,0,'D')]
        design=self.risk_design(d);design['history_delay']={'lot1':dict(resource='route',by_event={'e':2})}
        scenarios,aliases=generate_scenarios(d,design);w=next(s for s in scenarios if s['id']=='e')
        self.assertEqual(w['history_delay']['lot1'],2);self.assertEqual(d['history'][0]['quantity'],1)

    def test_departure_only_risk_keeps_historical_arrival(self):
        d=self.cases['history']['instance'];d['resources']=[resource('route',0,2,1,0,'D')]
        design=self.risk_design(d);design['events'][0]['interfaces']='D'
        design['history_delay']={'lot1':dict(resource='route',by_event={'e':2})}
        scenarios,aliases=generate_scenarios(d,design)
        self.assertTrue(all(s['history_delay']['lot1']==0 for s in scenarios))

    def test_false_authorization_gate_precedes_SDK_import(self):
        with tempfile.TemporaryDirectory() as folder:
            a=Path(folder)/'auth.json';p=Path(folder)/'protocol.json'
            a.write_text('{"execution_authorized":false}');p.write_text('{}')
            with patch('prefab_b1_p1.execution.importlib.import_module',side_effect=AssertionError('SDK imported')):
                with self.assertRaises(PermissionError):execute_authorized(build_direct(simple()),a,Path(folder)/'out',p)
            self.assertFalse((Path(folder)/'out').exists())

    def record(self,m,v,expr,status='OPTIMAL'):
        value=expr.value(v)*scaled(expr)['scale']
        return dict(status=status,objective=float(value),bound=float(value),gap=0,values=v)

    def test_exact_certificate_checks_all_original_rows(self):
        m,v=self.witness('no_risk');r=self.record(m,v,m.objectives[0][1]);self.assertEqual(certify(m,r,m.objectives[0][1])[0],1)
        r['values']=v.copy();r['values']['eta']=2
        with self.assertRaises(ValueError):certify(m,r,m.objectives[0][1])

    def test_bound_gap_or_status_not_certified(self):
        m,v=self.witness('no_risk')
        for key,value in [('bound',2),('gap',0.1),('status','SUBOPTIMAL')]:
            r=self.record(m,v,m.objectives[0][1]);r[key]=value
            with self.assertRaises(ValueError):certify(m,r,m.objectives[0][1])

    def test_timeout_no_secondary_or_zero_service(self):
        class Session:
            calls=0
            def solve(self,*args):self.calls+=1;return dict(status='TIME_LIMIT',values={})
        session=Session();records=[];result=execute_layers(build_direct(simple()),session,lambda i,r:records.append(r))
        self.assertEqual(session.calls,1);self.assertIsNone(result['service']);self.assertIsNone(result['cost']);self.assertEqual(len(records),1)

    def test_infeasible_is_not_zero(self):
        class Session:
            def solve(self,*args):return dict(status='INFEASIBLE',values={})
        result=execute_layers(build_direct(simple()),Session(),lambda *args:None)
        self.assertEqual(result['status'],'ROBUST_INFEASIBLE');self.assertIsNone(result['service'])

    def test_fixed_policy_infeasibility_status(self):
        m=fix_terminal_policy(build_direct(simple()),{'raw':0,'car':0})
        class Session:
            def solve(self,*args):return dict(status='INFEASIBLE',values={})
        result=execute_layers(m,Session(),lambda *args:None);self.assertEqual(result['status'],'FIXED_POLICY_INFEASIBLE')

    def test_secondary_requires_primary_exact_certification(self):
        m,v=self.witness('no_risk');records=[]
        class Session:
            def solve(inner,sense,raw):
                expr=m.objectives[len(records)][1];return self.record(m,v,expr)
            def fix(inner,expr,value):pass
        result=execute_layers(m,Session(),lambda i,r:records.append(r))
        self.assertEqual(result['status'],'LEXICOGRAPHIC_OPTIMAL_CERTIFIED');self.assertEqual(len(records),2)

    def test_bad_primary_never_enters_secondary(self):
        m,v=self.witness('no_risk');records=[]
        class Session:
            def solve(inner,*args):
                r=self.record(m,v,m.objectives[0][1]);r['bound']=2;return r
            def fix(inner,*args):raise AssertionError('uncertified primary fixed')
        r=execute_layers(m,Session(),lambda i,r:records.append(r));self.assertEqual(len(records),1);self.assertEqual(r['status'],'CERTIFICATION_FAILED')

    def test_reference_mismatch_stops_before_next_layer(self):
        m,v=self.witness('no_risk');records=[]
        class Session:
            def solve(inner,*args):return self.record(m,v,m.objectives[0][1])
            def fix(inner,*args):raise AssertionError('reference mismatch continued')
        result=execute_layers(m,Session(),lambda i,r:records.append(r),dict(feasible=True,service=2,cost=0))
        self.assertEqual(result['status'],'CERTIFIED_REFERENCE_MISMATCH');self.assertEqual(len(records),1)

    def test_terminal_policy_ranges_and_joint_membership_protocol(self):
        m,v=self.witness('legal_JIT');result=dict(status='LEXICOGRAPHIC_OPTIMAL_CERTIFIED',service='1',cost='1')
        class Session:
            def solve(inner,sense,raw):return self.record(m,v,m.context['terminal']['raw'])
            def membership(inner,p):return self.record(m,v,Expr())
        records=[];analysis=policy_set_queries(m,Session(),lambda i,r:records.append(r),result)
        self.assertEqual(analysis['cohort_ranges'],{'raw':[1,1]})
        self.assertEqual(analysis['joint_terminal_policies'],[{'raw':1}]);self.assertEqual(len(records),3)

    def test_policy_ranges_not_misrepresented_as_joint_set(self):
        m,v=self.witness('no_risk')
        class Session:
            def membership(inner,policy):return self.record(m,v,Expr())
        result=policy_set_queries(m,Session(),lambda *args:None,dict(status='LEXICOGRAPHIC_OPTIMAL_CERTIFIED',service='1',cost='0'))
        self.assertEqual(result['joint_terminal_policies'],[{}])

    def test_module_import_does_not_load_Gurobi(self):
        self.assertNotIn('gurobipy',sys.modules)

    def test_model_identity_stable_across_Python_hash_seeds(self):
        root=Path(__file__).resolve().parents[1]
        code="from prefab_b1_p1.synthetic import catalog,build_case;print([build_case(c).fingerprint() for c in catalog()])"
        outputs=[]
        for seed in ('1','17'):
            env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONHASHSEED=seed,PYTHONDONTWRITEBYTECODE='1')
            outputs.append(subprocess.check_output([sys.executable,'-c',code],cwd=root,env=env,text=True))
        self.assertEqual(outputs[0],outputs[1])

    def test_W_is_elapsed_time_not_count_of_resource_dates(self):
        m=build_case(self.cases['window_1'])
        self.assertEqual(sorted({day for day,kind,a in m.context['pre_events']}),[-1,0])

    def test_B0_structural_thresholds_and_complete_kit_cost(self):
        for name,cost in [('B0_map_Cell',1),('B0_map_T1',2),('B0_map_OEM',3)]:
            m,v=self.witness(name);self.assertEqual(m.context['cost'].value(v),cost)
        self.assertEqual(self.cases['B0_map_Cell']['instance']['activities'][0]['outputs'],{'c1':10,'c2':6,'c3':4})

    def test_actual_case_compile_file_preserves_normal_resources(self):
        p=Path(__file__).resolve().parents[1]/'docs/b1_p1_prototype/automotive_source_compilation.json'
        if not p.exists():self.skipTest('static compilation not generated yet')
        d=json.loads(p.read_text(encoding='utf-8'));self.assertEqual((len(d['nodes']),len(d['arcs']),len(d['materials'])),(12,11,49))
        self.assertEqual(sum(g['demand'] for g in d['conditional_order_groups']),28000)
        self.assertTrue(any(s['material']=='BEV' and s['quantity']>0 for s in d['normal_inventory']))
        self.assertEqual(len(d['history']),117);self.assertTrue(d['compilation_gaps'])


if __name__=='__main__':unittest.main()
