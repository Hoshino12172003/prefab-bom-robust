"""Read certified evidence; generate integrated research reports, no solver."""
import csv,gzip,json,sys,hashlib,subprocess
from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from prefab_b0_mechanism.execution.storage import digest,atomic_json
from prefab_b0_mechanism.case_adapter import identity
A=ROOT/'docs/phase22_b0_mechanism_pilot_batch2';B=ROOT/'docs/phase22_b0_risk_exposure_pilot';C=ROOT/'docs/phase22_b0_real_event_evidence';D=Path(__file__).resolve().parent
OLD=ROOT/'docs/phase22_b0_automotive_anchor_validation';PILOT=ROOT/'docs/phase22_b0_mechanism_pilot'
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def rows(p):return list(csv.DictReader(Path(p).open(encoding='utf-8-sig',newline='')))
def gz(p):
    with gzip.open(p,'rt',encoding='utf-8') as f:return json.load(f)
def table(folder,name,data,fields=None):
    fields=fields or list(dict.fromkeys(k for r in data for k in r))
    with (folder/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(data)
def text(folder,name,s):(folder/name).write_text(s,encoding='utf-8')
def cost(r):return str(F(r['cost_scaled'],r['cost_scale']))
def scalar(r):return F(r['service_scaled'],r['service_scale'])
def getresult(run,tid):
    envelope=load(Path(run)/(tid+'.checkpoint.json'));p=envelope['payload'];assert envelope['sha256']==identity(p) and p['status']=='CERTIFIED'
    for path,h in p['artifact_sha256'].items():assert digest(path)==h,path
    return load(p['result_file'])
def main():
    ba=load(A/'execution_evidence.json');rb=load(B/'execution_evidence.json');assert ba['error'] is None and rb['error'] is None
    assert ba['calls']==36 and rb['calls']<=60
    assert not load(A/'batch2_scoped_authorization.json')['execution_authorized'] and not load(B/'risk_exposure_authorization.json')['execution_authorized']
    oldrun=Path(load(OLD/'run_identity.json')['run_root']);full=getresult(oldrun,'OPT_014');ap=getresult(oldrun,'OPT_006');R=ba['results'];Q=rb['results'];allpol=dict(No_buffer=R['OPT_025'],Cell=R['OPT_026'],T1=R['OPT_027'],OEM=R['OPT_028'],Full=full)
    policy=[];ranges=[];stage=[];bounds=[];diagnostic=[];failure=[];runtime=[]
    def archive_summary(label,r,scope,reused=False):
        original=gz(Path(r['artifact_directory'])/'original_spec.json.gz');statistics=dict(variables=len(original['variables']),constraints=len(original['rows']),nonzeros=sum(len(x['expression']['terms']) for x in original['rows']));del original
        total=0
        for rec in r['records']:
            cert=load(rec['certificate_file']);raw=gz(rec['raw_file']);s=raw['snapshot'];p=cert['physical_certificate'];assert s['status']=='OPTIMAL' and s['gap']==0 and p['independent_material_time_cost_pass']
            total+=s['solver_runtime'];stage.append(dict(task=label,scope=scope,stage=rec['stage'],status=s['status'],objective=s['objective_value'],bound=s['objective_bound'],gap=s['gap'],exact_value=cert['optimality_certificate']['unscaled_value'],lattice=cert['optimality_certificate']['lattice_spacing'],solver_Runtime=s['solver_runtime'],NodeCount=s['nodes'],independent_pass=True,raw_file=rec['raw_file'],certificate_file=rec['certificate_file']))
        runtime.append(dict(task=label,scope=scope,reused=reused,new_calls=0 if reused else r['native_optimize_invocations'],new_solver_Runtime=0 if reused else total,historical_solver_Runtime=total if reused else None,**statistics,integer_variables=statistics['variables'],task_wall=None,model_export_separate=None,serialization_separate=None,checkpoint_separate=None,monitor_separate=None,scope_note='NULL unseparated phases; function timing in runtime_phase_events.csv, nested not additive'))
    for p,r in allpol.items():
        x=r['fixed_preparation_source']['preparation_values'];n=x['x_C']+x['x_T']+x['x_O'];policy.append(dict(policy=p,task=r['task_id'],worst_service=str(scalar(r)),cost=cost(r),terminal_state=[x['x_C'],x['x_T'],x['x_O']],total_pack_equivalent=n,acquisition=n,processing_increment=str(F(1,4)*(x['x_T']+x['x_O'])),transport_increment=str(F(1,10)*x['x_O']),reference_cost_unit='COMPLETE_10_6_4_KIT_NOT_DOLLARS',support_restricts_terminal_only=True,source_hash=r['fixed_preparation_source_sha256']))
        b=r['R1_ranges'];ranges.append(dict(policy=p,C_kit_min=b['x_C'][0],C_kit_max=b['x_C'][1],component1_range=[10*b['x_C'][0],10*b['x_C'][1]],component2_range=[6*b['x_C'][0],6*b['x_C'][1]],component3_range=[4*b['x_C'][0],4*b['x_C'][1]],T_range=b['x_T'],O_range=b['x_O'],N_P_ranges=r['R1_aggregate_ranges'],joint_terminal_projection='SINGLETON_PROVED' if all(a==z for a,z in b.values()) else 'UNIDENTIFIED_JOINT_SET',unique_temporal_trajectory=False))
        archive_summary(r['task_id'],r,'BATCH2' if p!='Full' else 'REFERENCE_BATCH1',p in ('No_buffer','Full'))
    for tid,r in Q.items():archive_summary(tid,r,'RISK_EXPOSURE',tid=='Full__NR')
    table(A,'buffer_policy_comparison.csv',policy);table(A,'optimal_configuration_ranges.csv',ranges)
    actual=[dict(task=t['task_id'],action='CERTIFIED_RESULT_REUSE' if t['task_id'] in ba['reused'] else 'NEW_SOLVE',status='CERTIFIED',Q=str(scalar(R[t['task_id']])),cost=cost(R[t['task_id']]),new_calls=0 if t['task_id'] in ba['reused'] else R[t['task_id']]['native_optimize_invocations']) for t in load(A/'frozen_batch2_tasks.json')]
    table(A,'batch2_execution_results.csv',actual)
    v={r['policy']:F(r['worst_service']) for r in policy};g={r['policy']:F(r['cost']) for r in policy};joint=v['Full']-max(v[s] for s in ('Cell','T1','OEM'));assert joint>=0 and all(v['Full']>=v[s]>=v['No_buffer'] for s in ('Cell','T1','OEM'))
    table(A,'joint_configuration_value.csv',[dict(condition='CENTER_C215',Full_service=str(v['Full']),best_single=str(max(v[s] for s in ('Cell','T1','OEM'))),Delta_joint=str(joint),Full_cost=str(g['Full']),best_single_equal_service_cost=str(min(g[s] for s in ('Cell','T1','OEM') if v[s]==v['Full'])),strict_service_or_cost_gain=False),dict(condition='BATCH1_C108_DERIVED_BOUND',Full_service='148',best_single_upper_bound='108',joint_gain_lower_bound='40',certificate='Cell-only C quota redundant because p=xT+xO=0; old Cell-only upper104; T/O N<=C108 gives service<=108; certified mixed148',scope='MATCHED_C108_NOT_CENTER;EXACT_SINGLE_OPTIMA_NOT_SOLVED')])
    table(A,'matched_service_cost_comparison.csv',[dict(Full=p['policy'],single=s,service_equal=F(p['worst_service'])==v[s],cost_difference=str(F(p['cost'])-g[s]) if F(p['worst_service'])==v[s] else None,interpretation='ONLY_COMPARE_COST_AT_EQUAL_SERVICE') for p in policy if p['policy']=='Full' for s in ('Cell','T1','OEM')])
    sources=load(B/'frozen_policy_sources.json');taskdefs={t['task_id']:t for t in load(B/'frozen_diagnostic_tasks.json')}
    match=[];outage=[];activation=[];relax=[];equal=[];threshold=[];duration=[];budget=[];certificate_sources={}
    for pol in ('Cell','T1','OEM','Full','Mixed','Equal_Cell','Equal_T1'):
        nr=Q.get(pol+'__NR')
        if nr is None:continue
        for layer,lname in [('production','L2'),('transport','L3')]:
            for tag in ('FULL_'+layer,'U0_'+lname):
                tid=pol+'__'+tag;r=Q.get(tid)
                if r is None:continue
                loss=scalar(nr)-scalar(r);assert loss>=0
                row=dict(policy=pol,layer=lname,task=tid,restored=pol+'__NR',Q_disturbed=str(scalar(r)),Q_restored=str(scalar(nr)),D=str(loss),scope='STRUCTURAL_STRESS_TEST_ONLY' if tag.startswith('FULL') else 'U0_ORIGINAL',status='EXACT_CERTIFIED',activation_level='LEVEL_3' if loss else 'LEVEL_1_NO_SERVICE_LOSS',fixed_PRE_sha256=identity(sources[pol]),raw_certificate=next(rec['certificate_file'] for rec in r['records'] if rec['stage']=='primary_service'),restored_certificate=nr['records'][0]['certificate_file'])
                match.append(row);activation.append(row)
                if tag.startswith('FULL'):outage.append(row)
    # No-buffer analytical certificates were independently checked, no native calls.
    zeros=load(B/'analytic_zero_buffer_certificates.json')
    for z in zeros:budget.append(dict(task=z['task_id'],category='ANALYTIC_CERTIFICATE',actual_calls=0,status=z['certificate']))
    for z in zeros:
        if z['task_id'].endswith('__NR'):continue
        layer='L2' if 'production' in z['task_id'] or 'L2' in z['task_id'] else 'L3'
        row=dict(policy='No_buffer',layer=layer,task=z['task_id'],restored='No_buffer__NR',Q_disturbed='0',Q_restored='0',D='0',scope='STRUCTURAL_STRESS_TEST_ONLY' if 'FULL' in z['task_id'] else 'U0_ORIGINAL',status='EXACT_ANALYTIC_NOT_NEW_NATIVE_SOLVE',activation_level='LEVEL_1_NO_SERVICE_LOSS',fixed_PRE_sha256=identity(sources['No_buffer']),raw_certificate='analytic_zero_buffer_certificates.json',restored_certificate='analytic_zero_buffer_certificates.json')
        match.append(row);activation.append(row)
        if 'FULL' in z['task_id']:outage.append(row)
    for row in match:
        row.update(disturbed_certified_lower=row['Q_disturbed'],disturbed_certified_upper=row['Q_disturbed'],restored_certified_lower=row['Q_restored'],restored_certified_upper=row['Q_restored'])
        for key in ('raw_certificate','restored_certificate'):
            path=Path(row[key]);path=path if path.is_absolute() else B/path
            row[key+'_sha256']=digest(path)
    table(B,'matched_counterfactual_results.csv',match);table(B,'full_outage_test_results.csv',outage);table(B,'policy_risk_activation_matrix.csv',activation)
    for tag in ('R1','R2','R3','R4','R1_L2','R1_L3'):
        r=Q.get('Cell__'+tag)
        if r:relax.append(dict(task='Cell__'+tag,Q=str(scalar(r)),baseline='Cell__NR' if tag in ('R1','R2','R3','R4') else 'Cell__R1',baseline_Q=str(scalar(Q['Cell__NR' if tag in ('R1','R2','R3','R4') else 'Cell__R1'])),difference=str(scalar(r)-scalar(Q['Cell__NR' if tag in ('R1','R2','R3','R4') else 'Cell__R1'])),scope='DIAGNOSTIC_RESOURCE_RELAXATION_ONLY',not_preparation_policy=True))
    table(B,'resource_relaxation_results.csv',relax)
    for row in relax:
        risky=row['task'].endswith(('_L2','_L3'))
        row['comparison_type']='RISK_EFFECT_WITHIN_R1' if risky else 'RESOURCE_EFFECT_WITHIN_NR'
        row['matched_risk_loss']=str(-F(row['difference'])) if risky else None
        row['same_risk_supply_gain']=str(F(row['Q'])-scalar(Q['Cell__U0_'+row['task'][-2:]])) if risky else None
    table(B,'resource_relaxation_results.csv',relax)
    table(B,'resource_relaxation_design.csv',[dict(task=tid,variant=json.dumps(t['variant']),quantity_basis='3003 total demand; addition=3003-212=2791 kits',unchanged='orders,BOM,leads,other product/group caps,inventory bounds,complete PRE,cost') for tid,t in taskdefs.items() if t['priority']==3])
    table(B,'structural_stress_scenarios.csv',[dict(task_id=tid,policy=t['policy'],variant=json.dumps(t['variant'],sort_keys=True),source_task_sha256=identity(t),scope='U1_STRUCTURAL_STRESS_TEST_ONLY',periods=list(range(61,75)),period_days=None,altered_layer=t['variant'].get('layer'),unchanged='full fixed PRE,orders,BOM,leads,ordinary battery credits remain frozen RSP-C zero;other risk layers nominal',status='EXACT_CERTIFIED' if tid in Q else 'NOT_EXECUTED') for tid,t in taskdefs.items() if t['variant']['kind'] in ('OUTAGE','SEVERITY','DURATION')])
    for pol,layer in [('Cell','production'),('T1','transport')]:
        nr=scalar(Q[pol+'__NR']);records=[]
        for tid,t in taskdefs.items():
            if t['policy']==pol and t['variant']['kind']=='SEVERITY' and tid in Q:records.append((F(t['variant']['severity']),scalar(Q[tid])))
        records=sorted([(F(0),nr),*records,(F(1),scalar(Q[pol+'__FULL_'+layer]))])
        assert all(a[1]>=b[1] for a,b in zip(records,records[1:]))
        no=[d for d,q in records if q==nr];yes=[d for d,q in records if q<nr]
        threshold.append(dict(policy=pol,layer=layer,normal_Q=str(nr),largest_tested_no_loss=str(max(no)),smallest_tested_loss=str(min(yes)) if yes else None,critical_interval=[str(max(no)),str(min(yes))] if yes else None,status='CERTIFIED_THRESHOLD_INTERVAL' if yes else 'NO_ACTIVATION_IN_TESTED_DOMAIN',onset=61,duration=14,recovery='NONE_WITHIN_HORIZON',grid_results=[(str(d),str(q)) for d,q in records],scope='U1;not a continuous exact threshold;not transferable to U0 different recovery'))
        ds=sorted([(0,nr),*[(t['variant']['duration'],scalar(Q[tid])) for tid,t in taskdefs.items() if t['policy']==pol and t['variant']['kind']=='DURATION' and tid in Q],(14,scalar(Q[pol+'__FULL_'+layer]))]);assert all(a[1]>=b[1] for a,b in zip(ds,ds[1:]));no=[d for d,q in ds if q==nr];yes=[d for d,q in ds if q<nr]
        duration.append(dict(policy=pol,layer=layer,maximum_tested_no_loss=max(no),minimum_tested_loss=min(yes) if yes else None,tolerance_integer_lower=max(no),tolerance_integer_upper=min(yes)-1 if yes else None,status='CERTIFIED_GRID_INTERVAL' if yes else 'RIGHT_CENSORED',onset=61,severity=1,recovery='ABRUPT_AFTER_FIXED_DURATION',grid_results=[(d,str(q)) for d,q in ds],time_unit='SOURCE_PERIOD;days=NULL'))
    table(B,'critical_severity_intervals.csv',threshold);table(B,'critical_duration_intervals.csv',duration)
    censored=[dict(policy=r['policy'],layer=r['layer'],lower_bound_periods=14,status='RIGHT_CENSORED',scope='only fixed policy,full-outage family,onset61;not infinite tolerance') for r in outage if r['D']=='0']
    table(B,'risk_tolerance_results.csv',[*duration,*censored])
    for layer in ('production','transport'):
        for pol in ('Equal_Cell','Equal_T1','OEM'):
            nr=Q[pol+'__NR'];r=Q[pol+'__FULL_'+layer];s=sources[pol];x=s['preparation_values'];N=sum(x['x_'+k] for k in ('C','T','O'));assert N==159
            equal.append(dict(policy=pol,N_complete_kit=159,components_equivalent=[1590,954,636],terminal=[x['x_C'],x['x_T'],x['x_O']],exact_cost=s.get('exact_cost') or cost(allpol[pol]),acquisition=159,processing=str(F(1,4)*(x['x_T']+x['x_O'])),transport=str(F(1,10)*x['x_O']),node_holding=0,pipeline_charge=0,within_original_B215=True,layer=layer,normal_Q=str(scalar(nr)),outage_Q=str(scalar(r)),loss=str(scalar(nr)-scalar(r)),preparation_certificate='full independent physical/cost certificate in each solved NR/outage',scope='equal physical amount;not equal expenditure'))
    table(B,'equal_material_comparison.csv',equal);table(B,'equal_budget_comparison.csv',policy)
    # Per-period diagnostics use exact fixed-policy optimal recourse witnesses.
    for tid,r in Q.items():
        arc=Path(r['artifact_directory']);ctx=gz(arc/'context.json.gz');raw=gz(arc/'primary_service.raw.json.gz');alias=gz(arc/'variable_aliases.json.gz')['columns'];values={k:round(raw['snapshot']['values'][a]) for k,a in alias.items()};p=ctx['profiles'][0];net=ctx['network'];pre='post|'+p['name']+'|';x=[values['x_'+s] for s in ('C','T','O')]
        for j,t in enumerate(p['periods']):
            common=dict(task=tid,policy=tid.split('__')[0],risk=p['name'],period=t,release_factor=p['release'][j],cumulative_release=values[pre+'K|'+str(t)],Cell_inventory=[values[pre+f'I|battery-supplier_prod|componment_battery{k}|{t}'] for k in (1,2,3)],T1_inventory=values[pre+f'I|battery-supplier_inv|BEV|{t}'],OEM_inventory=values[pre+f'I|zp7|BEV|{t}'],last_production_start=72,last_transport_dispatch=73,risk_end=74,Q_exact=str(scalar(r)),order_deadlines=sorted({g['orders'][0]['due'] for g in net['groups']}))
            for origin,dest,key in [('battery-supplier_prod','battery-supplier_inv','production'),('battery-supplier_inv','zp7','transport')]:
                a=next(a for a in net['arcs'] if (a['origin'],a['destination'])==(origin,dest));normal=F(a['capacity'].get(str(t),a['capacity'].get(t)));cap=normal*F(p[key][j]);flow=sum(values[pre+f'q|{origin}|{dest}|{sku}|{t}'] for sku in a['recipes']);diagnostic.append(dict(**common,resource=key,normal_capacity=str(normal),disrupted_capacity=str(cap),effective_integer_capacity=cap.__floor__(),actual_flow=flow,slack=str(cap-flow),parameter_changed=F(p[key][j])!=1,binding=flow==cap,scope='one optimal recourse witness;binding does not prove unavoidable bottleneck'))
        del raw,values,alias
    table(B,'capacity_slack_by_period.csv',diagnostic);table(B,'bom_material_availability.csv',[{k:v for k,v in r.items() if k not in ('normal_capacity','disrupted_capacity','effective_integer_capacity','actual_flow','slack','binding')} for r in diagnostic if r['resource']=='production']);table(B,'temporal_risk_overlap.csv',diagnostic)
    # Mathematical raw service scope, not enterprise historical service rates.
    net=gz(Path(full['artifact_directory'])/'context.json.gz')['network'];assert all(o['weight']==1 for g in net['groups'] for o in g['orders'])
    orderrows=[dict(group=g['id'],vehicle_count=len(g['orders']),demand=len(g['orders']),order_release_time=None,due=g['orders'][0]['due'],reveal=60,post_window=[61,74],requires_Pack=1,BOM=g['orders'][0]['bom'],in_service_objective=True,Cell_path_deadline_eligible=g['orders'][0]['due']>=63,T1_path_deadline_eligible=g['orders'][0]['due']>=62,OEM_path_deadline_eligible=g['orders'][0]['due']>=61,pre_reveal_completed_observed='UNKNOWN',source='src/prefab_v25/source.py:demands->Order;Order has no release timestamp') for g in net['groups']]
    table(B,'order_group_service_scope.csv',orderrows)
    eligible={k:sum(r['demand'] for r in orderrows if r[k+'_path_deadline_eligible']) for k in ('Cell','T1','OEM')};assert eligible==dict(Cell=2658,T1=2951,OEM=3003)
    from prefab_v25.source import load_tables,compile_network
    rawnet,rawaudit=compile_network(load_tables(ROOT.parent/'2020_dataset_OfAutomotiveProductionNetwork.xlsb'))
    battery={'BEV','componment_battery1','componment_battery2','componment_battery3'};rawdata=[]
    for (node,item),q in rawnet.initial.items():
        if item in battery:rawdata.append(dict(layer='RAW_ORIGINAL_CASE_DATA',kind='initial_inventory',node=node,item=item,quantity=q,source='XLSB initial_inventories',RSP_C_value=0,empirical_enterprise_service='UNKNOWN'))
    leads={a.key:a.lead for a in rawnet.arcs}
    for origin,dest,item,depart,q in rawnet.historical:
        if item in battery:rawdata.append(dict(layer='RAW_ORIGINAL_CASE_DATA',kind='historical_pipeline',origin=origin,destination=dest,item=item,dispatch=depart,arrival=depart+leads[origin,dest],quantity=q,source='XLSB initial_flows',retained_in_RSP_C=False))
    for node,item in rawnet.external:
        if item in battery:rawdata.append(dict(layer='RAW_ORIGINAL_CASE_DATA',kind='external_supply_eligibility',node=node,item=item,quantity=None,source='XLSB nodes_inflow',retained_in_RSP_C=False,note='eligibility is not a measured finite available supply volume'))
    table(B,'raw_operational_data_audit.csv',rawdata)
    for pol,s in sources.items():
        x=s['preparation_values'];n=sum(x['x_'+k] for k in ('C','T','O'));bounds.append(dict(policy=pol,complete_component_kit_bound=x['x_C'],T1_Pack=x['x_T'],OEM_Pack=x['x_O'],total_battery_cut_upper=n,Cell_path_deadline_upper=2658,T1_path_deadline_upper=2951,OEM_path_deadline_upper=3003,formula='Q<=xC+xT+xO; no ordinary battery credit; upstream arc lead20>14post horizon; one Pack per BEV',exact=False,initial_and_pipeline='RSP-C zero battery; nonbattery retained',alternative_path='frozen network only',scope='fixed prepared policy; not raw enterprise normal capacity'))
        for deadline in sorted({o['due'] for gg in net['groups'] for o in gg['orders']}):
            pc=sum(int(F(a['capacity'].get(str(t),a['capacity'].get(t)))) for a in net['arcs'] if (a['origin'],a['destination'])==('battery-supplier_prod','battery-supplier_inv') for t in net['periods'] if t<=deadline-2)
            fc=sum(int(F(a['capacity'].get(str(t),a['capacity'].get(t)))) for a in net['arcs'] if (a['origin'],a['destination'])==('battery-supplier_inv','zp7') for t in net['periods'] if t<=deadline-1)
            demand=sum(len(gg['orders']) for gg in net['groups'] if gg['orders'][0]['due']<=deadline)
            delivered=min(demand,n,x['x_O']+min(x['x_T']+min(x['x_C'],pc),fc))
            bounds.append(dict(policy=pol,deadline=deadline,demand_due=demand,post_production_completion_bound=pc,post_transport_arrival_bound=fc,OEM_Pack_and_on_time_service_upper=delivered,formula='min(D_due,N,xO+min(xT+min(xC,P_until_d-2),F_until_d-1))',exact=False,scope='NR source-period cutoff-aware necessary bound; nonbattery constraints may tighten; no raw enterprise claim'))
    table(B,'normal_capacity_bounds.csv',bounds)
    text(B,'operational_service_scope.md',f"# 服务口径\n\nnominal_total_demand=3003 BEV，raw VIN=28000；risk_exposed_demand=3003（模型潜在暴露订单，非实际事件归因）；eligible_service_demand=3003（全部28组进入风险后服务目标）。certified_normal_service：各固定政策NR见matched_counterfactual_results.csv；真实企业正常服务UNKNOWN。\n\n风险揭示tau=60，风险后61..74，28组due全部位于窗口；模型不计风险前订单完成，原始数据也未提供实际完成日期，不能推断企业已提前完成0辆。订单释放时间NULL，demands只有node_n/product_p/demand_d_npt/period_t，Order映射due，不将其当作release。Cell/T1/OEM电池路径必要截止期可达订单上界分别{eligible}，这些不是考虑所有非电池资源后的精确可交付量。\n\n20为准备入料路径，1为加工，1为T1-OEM运输；准备窗20/21/22是研究临界点，period_days=NULL。原915为文件保护清单条目，不是915条独立风险观察；U0只有55条不同轨迹。\n\nRSP-C_ZERO移除了普通电池信用而保留非电池正常库存/历史流，不能用172/3003或215/3003作为企业实际服务率。0是No-buffer风险准备基线；104是Cell-only及W20；148为C_pre108混合；172为Full/T1中心ALL55；215来自NR下Cell215政策，风险目录、资源与状态不同，不能混为同一实验。所有真实经济/运营校准保持BLOCK。\n")
    # Catalog coverage by elementwise nesting, never cumulative-loss matching.
    context=gz(Path(full['artifact_directory'])/'context.json.gz');profiles={p['name']:p for p in context['profiles']};catalog=rows(ROOT/'artifacts/v25_phase22_20261110_222857/formal_managerial_scenario_grid.csv');coverage=[];worst=[]
    for pol in ('No_buffer','Cell','T1','OEM','Full','Mixed'):
        nr=0 if pol=='No_buffer' else scalar(Q[pol+'__NR']);rob=0 if pol=='No_buffer' else scalar((allpol|{'Mixed':getresult(Path(load(ROOT/'docs/phase22_b0_mechanism_pilot_batch1/run_identity.json')['runroot']),'OPT_020')})[pol])
        for row in catalog:
            family=row['layers'] or 'NR';p=profiles[row['scenario_id']];known=None;proof='WORST_SCENARIO_CERTIFICATION_PENDING'
            if pol=='No_buffer':known=F(0);proof='ANALYTIC_ZERO_MATERIAL_CUT'
            elif rob==nr:known=nr;proof='robust feasible witness for every s gives lower NR; matched optimal NR is upper for each disrupted s'
            elif family=='NR':known=nr;proof='MATCHED_NR_NATIVE_CERTIFICATE'
            elif family in ('L2','L3'):
                key='production' if family=='L2' else 'transport';selected=profiles[family+'_S3_LONG_GRADUAL'];sameothers=all(p[k]==selected[k] for k in ('release','production','transport') if k!=key);weaker=sameothers and all(F(a)>=F(b) for a,b in zip(p[key],selected[key]))
                if weaker and scalar(Q[pol+'__U0_'+family])==nr:known=nr;proof='ELEMENTWISE_CAPACITY_DOMINANCE_PLUS_MATCHED_NR_UPPER'
            coverage.append(dict(policy=pol,scenario=row['scenario_id'],family=family,severity_L1=row['severity_L1'],severity_L2=row['severity_L2'],severity_L3=row['severity_L3'],onset=row['shock_start'],duration=row['duration_periods'],recovery=row['recovery'],factor_paths=row['factor_paths'],certified_Q=str(known) if known is not None else None,status=proof,U1_threshold_transfer='NOT_COMPARABLE_RECOVERY_WINDOW;only vectorwise proof allowed',unit_warning='legacy field says day1; actual period_days=NULL'))
            worst.append(dict(policy=pol,scenario=row['scenario_id'],certified_Q=str(known) if known is not None else None,robust_value=str(rob),is_worst=(known==rob) if known is not None else None,status='COMPLETE_WORST_TIE_SET_CERTIFIED' if rob==nr else 'PARTIAL_Q;L1_FAMILY_WORST_EXISTS_BY_ROBUST_BOUND' if family=='L1' else proof))
    table(B,'risk_catalog_exposure_mapping.csv',coverage);table(A,'worst_scenario_identity.csv',worst)
    # M3 remains an unexecuted, independently authorized future stage.
    frozen=load(PILOT/'frozen_pilot_task_specifications.json');m3=[]
    for t in frozen:
        if t['kind']!='FIXED_PREPARATION_EVALUATION':continue
        source=t['first_stage_source'].split('::')[0];risk=t['scenario_ids'][0];candidate='Full__NR' if source=='OPT_014' and risk=='NR' else 'Full__U0_L2' if source=='OPT_014' and risk=='L2_S3_LONG_GRADUAL' else 'Full__U0_L3' if source=='OPT_014' and risk=='L3_S3_LONG_GRADUAL' else None
        m3.append(dict(task_id=t['task_id'],source=source,risk=risk,candidate_evidence=candidate,status='MODEL_CONTEXT_SOURCE_EQUIVALENCE_REVIEW_REQUIRED' if candidate else 'NOT_EXECUTED',authoritative_original_task_sha256=identity(t),rule='task ID/config differ: no automatic reuse by Q; verify full PRE/model+context before future grant'))
    assert len(m3)==220;table(B,'M3_task_mapping_and_reuse.csv',m3)
    gap=[dict(topic='full per-policy 55-scenario ranking',status='NOT_EXECUTED',reason='Only pre-frozen worst-U0 representative + valid dominance bounds; no Batch3 grant'),dict(topic='L1-only/L2-only/L3-only first-stage optimization',status='NOT_EXECUTED',reason='Frozen future M3 tasks; not part of diagnostic authorization'),dict(topic='2D extra grids and unique bottleneck identity',status='NOT_EXECUTED',reason='No uncontrolled grid; R1/R4 cannot isolate unique downstream cap'),dict(topic='continuous thresholds',status='NOT_IDENTIFIED',reason='Only pre-frozen severity/duration grids; no extra calls'),dict(topic='raw enterprise normal-operation certification',status='NOT_EXECUTED',reason='RSP-C instance is not restored raw operating model')]
    table(B,'counterfactual_task_gap.csv',gap)
    table(A,'counterfactual_evaluation_gap.csv',gap)
    for tid,t in taskdefs.items():budget.append(dict(task=tid,category='RISK_EXPOSURE',actual_calls=0 if tid=='Full__NR' or tid not in Q else 1,status='CERTIFIED_RESULT_REUSE' if tid=='Full__NR' else 'CERTIFIED' if tid in Q else 'NOT_EXECUTED_CONDITION_FALSE'))
    assert sum(r['actual_calls'] for r in budget)==rb['calls']
    table(B,'optimization_budget_accounting.csv',budget)
    table(A,'runtime_and_resource_statistics.csv',[r for r in runtime if r['scope']!='RISK_EXPOSURE']);table(B,'runtime_and_resource_statistics.csv',[r for r in runtime if r['scope']=='RISK_EXPOSURE'])
    table(B,'exact_stage_certification.csv',[r for r in stage if r['scope']=='RISK_EXPOSURE']);table(A,'exact_stage_certification.csv',[r for r in stage if r['scope']!='RISK_EXPOSURE'])
    table(A,'batch2_failure_register.csv',failure,['task','status','reason']);table(B,'failure_register.csv',failure,['task','status','reason'])
    table(A,'capacity_slack_by_period.csv',[r for r in diagnostic if r['policy'] in allpol]);table(A,'risk_activation_diagnostic.csv',activation)
    self_science=dict(center_joint_gain=str(joint),diagnostic_calls=rb['calls'],batch2_new_calls=ba['calls'],normal_capacity_RSP_C=294,material_masking='MATCHED_LOSS_0_TO_1524_L2_AND_1450_L3',independent_service_scope='NO_RAW_ENTERPRISE_SERVICE_RATE',formal_authorized=False)
    write_sources();write_documents(ba,rb,policy,match,relax,threshold,duration,self_science)
    resource_summary={}
    for name,evidence,scope in [('Batch2',ba,'SAMPLED_ROOT_PLUS_CHILDREN_RSS'),('RiskExposure',rb,'SAMPLED_ROOT_RSS_ONLY')]:
        subset=[r for r in runtime if (r['scope']=='RISK_EXPOSURE')==(name=='RiskExposure')]
        resource_summary[name]=dict(new_calls=evidence['calls'],wall_seconds=evidence.get('total_wall',evidence.get('wall_seconds')),execution_wall_seconds=evidence.get('execution_wall'),new_solver_Runtime_seconds=sum(r['new_solver_Runtime'] for r in subset),peak_observed_RSS_bytes=max(s['RSS'] for s in evidence['samples']),memory_measurement=scope,minimum_observed_available_RAM_bytes=min(s['available'] for s in evidence['samples']),sampling_interval_seconds=.1,individual_task_wall_seconds=None,log_export_checkpoint_times='NOT_SEPARATELY_MEASURED',memory_limit_semantics='Gurobi environment SoftMemLimit=1GB and MemLimit=2GB;not OS process-tree absolute guarantees')
    atomic_json(D/'execution_and_resource_summary.json',resource_summary)
    text(D,'execution_commands.md',"# 实际执行记录（已完成，禁止直接重跑）\n\n工作目录：`<REPOSITORY_ROOT>`。以下为本轮实际执行的独立入口，当前两类授权均已关闭；它们记录历史过程，不构成新的授权或恢复命令。\n\n```powershell\npython -B docs/phase22_b0_mechanism_pilot_batch2/execute_batch2.py\npython -B docs/phase22_b0_risk_exposure_pilot/run_risk_exposure.py\n```\n\n只读交付核验（无求解器）：\n\n```powershell\npython -B docs/phase22_b0_integrated_mechanism_review/verify_delivery.py\n```\n\n结果汇总脚本不调用求解器，只从既有精确证书生成本轮新报告。任何新求解必须另行冻结、独立验收并授权，不得自动重跑上述历史入口。\n")
    # Independent final integrity of all prior scientific artifacts.
    for row in rows(A/'protected_input_sha256.csv'):assert digest(row['path'])==row['sha256']
    for row in rows(B/'protected_batch2_execution_sha256.csv'):assert digest(row['path'])==row['sha256']
    for folder,statefile in ((A,'run_identity.json'),(B,'run_identity.json')):
        state=load(folder/statefile);code=state.get('code',state.get('engineering_code',{}))
        for p,h in code.items():assert digest(ROOT/p)==h
        assert not any(p.is_file() for p in Path(state['stage_root']).rglob('*'))
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()=='02143f46cab6e6a173a0f495e21b20d21311096f'
    files=[p for folder in (A,B,C,D) for p in folder.rglob('*') if p.is_file() and p.name!='sha256_manifest.csv']
    files.extend(p for run in (Path(ba['runroot']),Path(rb['runroot'])) for p in run.rglob('*') if p.is_file())
    files.extend((ROOT/'src/prefab_b0_risk_exposure').glob('*.py'));files.append(ROOT/'tests/test_b0_risk_exposure.py')
    table(D,'sha256_manifest.csv',[dict(path=str(p.relative_to(ROOT)),sha256=digest(p)) for p in sorted(files)])
    print(json.dumps(self_science))

def write_sources():
    literature=[
        ('LIT01','Identifying Risks and Mitigating Disruptions in the Automotive Supply Chain','Simchi-Levi; Schmidt; Wei; Peter Yun Zhang; Combs; Ge; Gusikhin; Sanders; Don Zhang',2015,'Interfaces 45(5):375–390','10.1287/inte.2015.0804','https://pubsonline.informs.org/doi/10.1287/inte.2015.0804','PUBLISHER_ABSTRACT_VERIFIED','风险暴露先于概率估计；Ford案例','本文使用固定政策反事实，不能把TTR/TTS作为原创'),
        ('LIT02','Increasing Supply Chain Robustness through Process Flexibility and Inventory','David Simchi-Levi; He Wang; Yehua Wei',2018,'Production and Operations Management 27(8):1476–1491','10.1111/poms.12887','https://onlinelibrary.wiley.com/doi/10.1111/poms.12887','PUBLISHER_ABSTRACT_VERIFIED','两阶段鲁棒库存与生产柔性交互、TTS扩展','我们的分层缓冲形成和固定场景成本口径需独立说明'),
        ('LIT03','A quantitative analysis of disruption risk in a multi-echelon supply chain','Amanda J. Schmitt; Mahender Singh',2012,'International Journal of Production Economics 139(1):22–32','10.1016/j.ijpe.2012.01.004','https://www.sciencedirect.com/science/article/pii/S0925527312000059','PUBLISHER_ABSTRACT_VERIFIED','网络整体库存位置、利用率及备份的仿真研究','消费品案例，不是当前汽车两阶段MILP证据'),
        ('LIT04','Mitigating Product Shortage Due to Disruptions in Multi-Stage Supply Chains','Florian Lücker; Sunil Chopra; Ralf W. Seifert',2021,'Production and Operations Management 30(4):941–964','10.1111/poms.13286','https://openaccess.city.ac.uk/id/eprint/25072/','AUTHOR_REPOSITORY_METADATA_INDEX_VERIFIED_FULL_TEXT_ACCESS_DENIED','RMI/备用能力为用户建议借鉴概念；本轮未取得完整正文定理','索引封面支持元数据；不虚构其数学式或转化定理'),
        ('LIT05','Data-driven diagnosis framework for platform product supply chains under disruptions','Mingxing Li; Yiji Cai; Daqiang Guo; Ting Qu; George Q. Huang',2025,'International Journal of Production Research 63(7):2599–2621','10.1080/00207543.2024.2407915','https://www.tandfonline.com/doi/abs/10.1080/00207543.2024.2407915','PUBLISHER_FULL_TEXT_SECTIONS_VERIFIED','GBOM、节点/跨节点动态、FMEA及库存位置诊断','在线2024-10-02，卷期2025；案例为ICT，不是汽车Pack，不能声称BOM位置诊断本身原创'),
        ('LIT06','The resilience of on-time delivery to capacity and material shortages: An empirical investigation in the automotive supply chain','Helena Carvalho; Bardia Naghshineh; Kannan Govindan; Virgílio Cruz-Machado',2022,'Computers & Industrial Engineering 171:108375','10.1016/j.cie.2022.108375','https://www.sciencedirect.com/science/article/pii/S0360835222004223','PUBLISHER_ABSTRACT_AND_AUTHOR_PDF_SECTIONS_VERIFIED','按期交付、产能短缺与物料短缺的区分','指数/探索性汽车供应链研究，不能当作当前MILP因果证明'),
        ('LIT07','Optimal scenario reduction for one- and two-stage robust optimization with discrete uncertainty in the objective','Marc Goerigk; Mohammad Khosravi',2023,'European Journal of Operational Research 310(2):529–551','10.1016/j.ejor.2023.03.019','https://www.sciencedirect.com/science/article/pii/S0377221723002266','PUBLISHER_ABSTRACT_VERIFIED','最坏情景主导与带保证场景缩减','本文不削减55场景；该论文不直接证明RHS风险的支配'),
        ('LIT08','Resilient transportation network design with disruption uncertainty and lead times','Daniel Müllerklein; Pirmin Fontaine',2025,'European Journal of Operational Research 322(3):827–840','10.1016/j.ejor.2024.11.021','https://www.sciencedirect.com/science/article/pii/S0377221724008907','PUBLISHER_INDEXED_ABSTRACT_VERIFIED_DIRECT_OPEN_FAILED','带提前期的运输中断与库存/重路由策略','两阶段随机规划，与本文固定网络鲁棒模型不同'),
        ('LIT09','Material-feasible and dependence-informed distributionally robust lot-sizing for multi-level BOM planning','Jiayu Shen; Kai Zhu',2026,'Journal of Industrial and Management Optimization 22(12):6638–6667','10.3934/jimo.2026222','https://www.aimspress.com/article/doi/10.3934/jimo.2026222','PUBLISHER_ABSTRACT_VERIFIED','多级BOM硬物料可行约束与需求—良率相关性DRO','发表2026-11-18；不把一般BOM守恒或鲁棒批量规划宣称原创'),
        ('LIT10','Plant-wide master production scheduling in the automotive industry under component blockings: an MILP-approach and a simulation study','Thorben Krueger; Achim Koberstein',2026,'Journal of Business Economics 96:717–760','10.1007/s11573-026-01264-z','https://link.springer.com/article/10.1007/s11573-026-01264-z','PUBLISHER_ABSTRACT_AND_INTRO_VERIFIED','组件阻断、库存与提前期在汽车生产中的交互','生产主计划与排序，与缓冲配置研究区分，不扩展为排程')]
    lr=[dict(source_id=i,title=t,authors=a,year=y,journal=j,DOI=d,URL=u,verified_scope=v,supported_concept=c,transfer_limitation=l,access_date='2026-12-03') for i,t,a,y,j,d,u,v,c,l in literature]
    table(B,'literature_source_register.csv',lr)
    text(B,'literature_method_mapping.md','# 文献方法映射\n\n以下严格区分元数据、公开摘要/正文、本文借鉴设计与独立假设。\n\n|来源|核验层级|可借鉴内容|适用限制|\n|---|---|---|---|\n'+''.join(f"|[{r['source_id']}]({r['URL']})|{r['verified_scope']}|{r['supported_concept']}|{r['transfer_limitation']}|\n" for r in lr)+'\n近期检索命中2025运输韧性、2026 BOM-DRO及汽车组件阻断生产计划。未找到与当前完整预算—形态—位置—分层风险设计完全相同的直接对应工作，但这不是不存在文献或原创优先权的证明。LIT04正文被访问防护拒绝，只保留已核验元数据及待阅读概念，不推导其定理。\n')
    events=[
        dict(event_id='EV01',event_date='2023-03-10 recall bulletin',publication_date='2023-03-10',enterprise='Ford/SK On',link='battery cell manufacturing quality / vehicle production',material='high-voltage battery pack',geography='United States',facility='Rouge Electric Vehicle Center / supplier cells',cause='battery cell manufacturing defect',start=None,partial_recovery=None,recovery=None,normal_capacity=None,disrupted_capacity=None,loss_quantity=None,affected_delivered_recall_units=18,route=None,risk_type='L2_PROXY_QUALITY_NOT_CAPACITY',URL='https://static.nhtsa.gov/odi/rcl/2023/RCMN-23V168-3872.pdf',locator='p1 affected vehicles and reason',evidence_original_text='battery cell manufacturing defect',extracted_parameter='18 delivered units; manufacturing defect over four-week period; not a capacity loss rate',unit='vehicles / calendar manufacturing interval',mapping_condition='plant/material identity differs; cannot substitute recall count for Pack capacity severity',grade='OFFICIAL_REGULATORY_NONCASE',quant_model_mapping=False,classification='EVENT_EXISTENCE_EVIDENCE_ONLY'),
        dict(event_id='EV02',event_date='2024-Q1',publication_date='2024-04-02',enterprise='Tesla',link='shipping / assembly',material='components unspecified',geography='Europe',facility='factory shutdown(s) linked to shipping diversions',cause='Red Sea conflict',start=None,partial_recovery=None,recovery=None,normal_capacity=None,disrupted_capacity=None,loss_quantity=None,route='Red Sea diversion; exact T1-OEM Pack lane UNKNOWN',risk_type='L3_PROXY',URL='https://ir.tesla.com/press-release/tesla-vehicle-production-deliveries-and-date-financial-results-webcast-first-quarter-2024',locator='opening paragraph on volume decline',evidence_original_text='shipping diversions caused by the Red Sea conflict',extracted_parameter=None,unit=None,mapping_condition='no Pack lane throughput denominator or isolated duration',grade='OFFICIAL_COMPANY_NONCASE',quant_model_mapping=False,classification='EVENT_EXISTENCE_EVIDENCE_ONLY'),
        dict(event_id='EV03',event_date='2024-Q1',publication_date='2024-04-02',enterprise='Tesla',link='vehicle factory energy / production',material='assembled vehicles; Pack process UNKNOWN',geography='Berlin',facility='Gigafactory Berlin',cause='arson attack',start=None,partial_recovery=None,recovery=None,normal_capacity=None,disrupted_capacity=None,loss_quantity=None,route=None,risk_type='L2_PROXY_NOT_PACK_IDENTIFIED',URL='https://ir.tesla.com/press-release/tesla-vehicle-production-deliveries-and-date-financial-results-webcast-first-quarter-2024',locator='same opening paragraph, separate incident',evidence_original_text='an arson attack at Gigafactory Berlin',extracted_parameter=None,unit=None,mapping_condition='quarter production decline has multiple simultaneous causes; no isolated severity',grade='OFFICIAL_COMPANY_NONCASE',quant_model_mapping=False,classification='EVENT_EXISTENCE_EVIDENCE_ONLY'),
        dict(event_id='EV04',event_date='2024-03-26',publication_date='2024-06-10',enterprise='Port of Baltimore / USACE',link='navigation infrastructure',material='commercial freight; Pack cargo UNKNOWN',geography='Baltimore',facility='Fort McHenry Federal Channel',cause='Key Bridge collapse / channel obstruction',start='2024-03-26',partial_recovery='2024-05-21 limited channel widened to 400ft',recovery='2024-06-10 original 700ft width / 50ft depth',normal_capacity=None,disrupted_capacity=None,loss_quantity=None,route='port channel, not identified T1-OEM lane',risk_type='L3_PROXY',URL='https://www.nab.usace.army.mil/Media/News-Releases/Article/3802402/us-army-corps-of-engineers-announces-full-restoration-of-baltimores-fort-mchenr/',locator='opening and paragraph on May21 channel',evidence_original_text='fully operational channel',extracted_parameter='calendar restoration dates; width is geometry, not throughput fraction',unit='calendar dates / feet',mapping_condition='partial reopening prevents flat full-outage interpretation; days per model period UNKNOWN',grade='OFFICIAL_GOVERNMENT_NONCASE',quant_model_mapping=False,classification='DATES_OBSERVED_NO_CASE_PARAMETER_MAPPING'),
        dict(event_id='EV05',event_date='2023, exact onset UNKNOWN in inspected official source',publication_date='2023-11-01',enterprise='Toyota / Chuo Spring',link='automotive spring supplier / assembly',material='springs, not Pack',geography='Japan',facility='Chuo Spring accident, individual facility unspecified in cited paragraph',cause='supplier accident',start=None,partial_recovery=None,recovery='resumed by publication; exact date NULL',normal_capacity=None,disrupted_capacity=None,loss_quantity=None,route=None,risk_type='L2_INDIRECT_NONBATTERY',URL='https://global.toyota/pages/news/images/2023/11/financial_results/20231101_financial_results_01_en.pdf',locator='Q11/A11',evidence_original_text='Production has already resumed',extracted_parameter=None,unit=None,mapping_condition='nonbattery plant and no quantitative process capacity',grade='OFFICIAL_COMPANY_NONCASE',quant_model_mapping=False,classification='EVENT_EXISTENCE_EVIDENCE_ONLY'),
        dict(event_id='EV06',event_date='2023-08-01 restart',publication_date='2023-08-01',enterprise='Ford',link='planned factory retooling',material='F-150 Lightning vehicles',geography='Dearborn',facility='Rouge Electric Vehicle Center',cause='planned expansion/retooling, not random failure',start=None,partial_recovery=None,recovery='2023-08-01',normal_capacity=None,disrupted_capacity=None,loss_quantity=None,route=None,risk_type='PLANNED_SHUTDOWN_NEGATIVE_SCREEN',URL='https://www.fromtheroad.ford.com/us/en/articles/2023/ford-restarts-expanded-rouge-electric-vehicle-center--f-150-ligh',locator='opening paragraph',evidence_original_text='six-week shutdown',extracted_parameter='six weeks planned shutdown; 150000 target annual run rate not baseline capacity',unit='weeks / future annual target',mapping_condition='excluded from unplanned U2 severity calibration; retained as negative/control evidence',grade='OFFICIAL_COMPANY_NONCASE',quant_model_mapping=False,classification='PLANNED_NOT_UNPLANNED_RISK')]
    table(C,'event_evidence_register.csv',events)
    table(C,'event_source_register.csv',[dict(source_id=r['event_id'],institution=r['grade'],URL=r['URL'],publication_date=r['publication_date'],locator=r['locator'],access_date='2026-12-03',verification='PRIMARY_SOURCE_READ',content_sha256=None,note='URL/pages verified via web; no fabricated local PDF hash') for r in events])
    table(C,'event_to_model_mapping.csv',[dict(event_id=r['event_id'],model_layer=r['risk_type'],status=r['classification'],case_quantitative_mapping=False,source=r['URL'],condition=r['mapping_condition']) for r in events])
    table(C,'risk_parameter_evidence_ranges.csv',[dict(parameter=p,low=None,central=None,high=None,classification='UNKNOWN',reason='No current-case Pack/process/lane denominator; period_days=NULL',available_external_evidence='event existence or calendar restoration only',scope='DO_NOT_REPLACE_U0') for p in ('L2_severity','L3_severity','L2_duration_source_periods','L3_duration_source_periods','recovery_shape','onset_relative_to_case_orders')])
    queries=['seven named literature DOI/title checks','battery pack production shutdown restart 2020-2026','Ford 2023 battery stop restart NHTSA 23V168','Toyota Chuo Spring accident financial briefing 2023','Tesla Red Sea arson 2024 quarterly disclosure','USACE Baltimore channel closure reopening 2024','multi-stage risk mitigation inventory 2024 2025','inventory positioning EJOR 2024 2025','BOM robust inventory 2025 2026','bottleneck migration supply chain disruption']
    table(C,'event_search_log.csv',[dict(query=q,date='2026-12-03',inclusion='official source priority; dates/denominators explicit; no filtering by solver result',result='see source registers; negative planned-shutdown retained',scope='targeted search, not exhaustive systematic review') for q in queries])
    text(C,'event_coverage_and_limitations.md','# 现实证据覆盖\n\n核验6条事件记录，其中5条非计划事件、1条计划停产负向筛选；Tesla两事件共享一份季度披露，不作为两个独立估计样本。当前案例企业A级直接证据0，可定量转成当前模型参数的事件0。EV04有日历恢复及部分开放日期，其他来源支持事件存在或质量问题；不能把18辆召回量、工厂产量变化、航道宽度比当作T1 Pack容量下降比例。\n\n[监管召回原文](https://static.nhtsa.gov/odi/rcl/2023/RCMN-23V168-3872.pdf)识别制造缺陷而非当前案例产能率。[USACE原文](https://www.nab.usace.army.mil/Media/News-Releases/Article/3802402/us-army-corps-of-engineers-announces-full-restoration-of-baltimores-fort-mchenr/)记录分阶段通航恢复，不能映射成整段持续零运力。[Tesla披露](https://ir.tesla.com/press-release/tesla-vehicle-production-deliveries-and-date-financial-results-webcast-first-quarter-2024)混合物流和纵火等因素，无法独立分摊损失。全部外部资料不是当前汽车企业的直接运营校准，真实经济/运营BLOCK不解除。\n')
    text(C,'U0_U1_U2_risk_set_comparison.md','# 风险版本\n\nU0：原55条、永不改写、原始source SHA冻结。U1：全中断及固定格点，STRUCTURAL_STRESS_TEST_ONLY，无概率解释。资源松弛：独立DIAGNOSTIC_RESOURCE_RELAXATION_ONLY，不混入U1目录。U2：外部证据候选，本轮未实施；缺少case期长、Pack厂/运输lane基准及恢复数据，参数保持NULL。\n')
    text(C,'candidate_U2_design.md','# U2候选设计\n\n先补齐当前案例时期—日历映射、Pack工序和T1-OEM运输路线、正常能力分母，再从独立事件登记提取严重度/持续期/恢复曲线区间。保留当前U0和所有负结果，禁止按U1激活边界反向筛事件。当前证据支持存在相应类型中断，不能证明U0数值错误或应采用某个更强值。U2数值冻结和求解需后续独立协议。\n')
    atomic_json(C/'real_event_evidence_decision.json',dict(records_verified=6,unplanned_events=5,planned_negative_screen=1,current_case_direct_events=0,quantitative_case_parameter_mappings=0,L2='EVENT_EXISTENCE_PROXY_ONLY',L3='EVENT_EXISTENCE_AND_CALENDAR_PROXY_ONLY',U2='CONDITIONAL_SYMBOLIC_DESIGN;NUMERIC_CALIBRATION_BLOCK',event_probability='NOT_ESTIMATED'))
def write_documents(*args):
    ba,rb,policy,match,relax,threshold,duration,science=args
    v={r['policy']:F(r['worst_service']) for r in policy};p={r['policy']:r for r in policy}
    fullnr=next(r for r in match if r['policy']=='Full' and r['task']=='Full__U0_L2')
    coverage=rows(B/'risk_catalog_exposure_mapping.csv');covered={l:all(r['certified_Q']!='' for r in coverage if r['family']==l) for l in ('L2','L3')}
    counts={};claims=[]
    def claim(key,status,evidence,scope='THIS_FROZEN_CASE_AND_TESTED_POLICY_SET',limitation='No raw enterprise calibration or cross-network generalization',counterexample='See preserved zero/negative results',next_task='Independent review before any new solver grant'):
        counts[key]=dict(judgment=status,evidence_source=evidence,scope=scope,limitations=limitation,counterexample=counterexample,next_required_task=next_task)
    claim('BASELINE_INTEGRITY','PASS','protected_input_sha256.csv + prior SHA registers; current code hashes and HEAD')
    claim('BATCH2_TASK_COMPLETENESS','4_OF_4_CERTIFIED_1_REUSED_3_NEW','batch2_execution_results.csv')
    for key in ('BATCH2_EXACT_SERVICE_CERTIFICATION','BATCH2_EXACT_COST_CERTIFICATION','INDEPENDENT_WITNESS_VALIDITY'):claim(key,'PASS_CERTIFIED_TESTED_TASKS','exact_stage_certification.csv;270 baseline +3 diagnostic tests;unchanged rational checks')
    claim('SERVICE_SCOPE_IDENTIFIED','MODEL_SCOPE_IDENTIFIED_RAW_NORMAL_SERVICE_UNKNOWN','operational_service_scope.md + order_group_service_scope.csv',limitation='3003 model objective orders; empirical exposed/completed statuses and release timestamps UNKNOWN')
    claim('NORMAL_OPERATIONAL_CAPACITY_BOUNDS','SUPPORTED_FOR_RSP_C_NOT_RAW_ENTERPRISE','normal_capacity_bounds.csv',limitation='Normal cut N<=215<294; cutoff bounds necessary, not exact production forecasts')
    claim('BUFFER_PROTECTION_VALUE','SUPPORTED_IN_TESTED_DOMAIN','No=0,Cell=104,T1=172,OEM=159,Full=172 at same U0/B215')
    claim('BUFFER_FORM_MECHANISM','JOINT_BUFFER_STATE_EFFECT_SUPPORTED','equal_material_comparison.csv;full_outage_test_results.csv',limitation='Cell/T1 differ in form,location,time and processing; not a pure form-only causal decomposition')
    claim('BUFFER_POSITION_MECHANISM','U1_PHYSICAL_PROTECTION_SUPPORTED_U0_ECONOMIC_ADVANTAGE_NOT_OBSERVED','T1/OEM159 same material: L3 outage0 vs159;U0 center172 vs159')
    claim('JOINT_CONFIGURATION_VALUE','NO_STRICT_CENTER_GAIN;DERIVED_POSITIVE_C108_BOUND','joint_configuration_value.csv',scope='Center Delta0;separate C108 joint gain>=40 upper-bound proof',limitation='No exact single-state C108 MILPs were added;do not mix center and C108')
    claim('ECONOMIC_SUBSTITUTION_EVIDENCE','PARTIALLY_SUPPORTED','U0 T1=172 vs OEM=159;equal159 physical comparison costs795/4 vs4293/20')
    claim('FORM_POSITION_IDENTIFIABILITY','PARTIALLY_SUPPORTED_WITH_MATCHED_CONTROLS','optimal_configuration_ranges.csv;equal_material_comparison.csv')
    claim('MULTIPLE_OPTIMA_DIAGNOSTIC','SINGLETON_TERMINAL_PROJECTIONS;TEMPORAL_RECOURSE_MULTIPLICITY_NOT_RESOLVED','certified coordinate ranges',limitation='No full trajectory enumeration;no arbitrary epsilon or representative-based position claim')
    claim('L1_ACTIVATION_COVERAGE','HISTORICAL_SERVICE_AND_CURRENT_FAMILY_BOUND_EVIDENCE','prior Cell215 NR215 vs L1 104;current Cell212 robust104 vs matchedNR212',limitation='No new L1 Oracle tasks;Cell/Mixed exact worst identity remains partially uncertified')
    for layer in ('L2','L3'):
        claim(layer+'_ACTIVATION_COVERAGE','LEVEL3_U1_AND_DIAGNOSTIC_SUPPORTED;U0_NO_LOSS_IN_TESTED_POLICIES','matched_counterfactual_results.csv')
        claim(layer+'_MATCHED_SERVICE_LOSS','SUPPORTED_IN_U1_AND_DIAGNOSTIC_DOMAIN','matched_counterfactual_results.csv;resource_relaxation_results.csv')
        claim(layer+'_FULL_OUTAGE_EXPOSURE','POLICY_DEPENDENT_SUPPORTED','full_outage_test_results.csv',counterexample='OEM159 survives both;T1 survives L2')
        claim(layer+'_ORIGINAL_CATALOG_EXPOSURE','NO_EFFECT_OBSERVED_CERTIFIED_VECTOR_DOMAIN' if covered[layer] else 'PARTIAL_COVERAGE_ONLY','risk_catalog_exposure_mapping.csv',limitation='Only six historical policies; dominance proof requires same layer/normal context and elementwise vector ordering')
        claim(layer+'_CRITICAL_SEVERITY_IDENTIFIED','CERTIFIED_THRESHOLD_INTERVAL_NOT_CONTINUOUS_POINT','critical_severity_intervals.csv',scope='Cell-L2 or T1-L3;flat full14period U1 only')
        claim(layer+'_CRITICAL_DURATION_IDENTIFIED','CERTIFIED_GRID_INTERVAL','critical_duration_intervals.csv',scope='Cell-L2 or T1-L3;severity1 onset61 abrupt recovery')
    claim('RISK_TOLERANCE_EVIDENCE','PARTIALLY_SUPPORTED_GRID_AND_RIGHT_CENSORED','risk_tolerance_results.csv',limitation='Not original TTS theory;OEM lower bound14 does not mean infinity')
    claim('UPSTREAM_MATERIAL_MASKING','SUPPORTED_IN_DIAGNOSTIC_DOMAIN','fixed Cell212:base D_L2=D_L3=0;added2791kits NR2378,L2=854,L3=928',scope='Exogenous supply relaxation;fixed PRE and cost remain212',limitation='Free diagnostic components are not an implementable preparation strategy')
    claim('BOM_COMPONENT_IMBALANCE','NOT_IDENTIFIED_STRUCTURALLY_BALANCED','exact 10/6/4 kits and per-period material certificates',limitation='Do not infer real enterprise balanced component stocks')
    claim('NORMAL_CAPACITY_REDUNDANCY','SUPPORTED_FOR_BATTERY_CAP_ROWS_IN_BOUNDED_RSP_C','N<=215 and each nominal P/T cap294;R2/R3 alone Q212 unchanged',limitation='Does not extend to raw enterprise operating inventory or added3003kit diagnostic')
    for key in ('NORMAL_INVENTORY_ABSORPTION','PIPELINE_ARRIVAL_ABSORPTION'):claim(key,'NOT_APPLICABLE_TO_BATTERY_CREDITS_IN_FROZEN_RSP_C','adapter removes ordinary battery credits;nonbattery retained',limitation='Raw case stock/pipeline exist but were not restored or calibrated;cannot claim enterprise has none')
    claim('TEMPORAL_MISMATCH_EVIDENCE','PARTIALLY_SUPPORTED_BY_WINDOWS_AND_GRID','last production72,transport73;duration tests',limitation='No independently shifted-onset sweep;no unique attribution from one witness')
    claim('JOINT_RESOURCE_BOTTLENECK','PARTIALLY_SUPPORTED','R1 Q2378,R2/R3 Q212,R4 Q2658',limitation='R1+P-only and R1+T-only not solved,unique downstream bottleneck not identified')
    claim('ROBUST_OBJECTIVE_MASKING','L1_FAMILY_DOMINANCE_IDENTIFIED_BUT_U0_L2_L3_INDEPENDENT_LOSS_NOT_OBSERVED','worst_scenario_identity.csv',limitation='Do not claim hidden positive U0 loss when matched loss is0;Full/T1/OEM all55 tied by valid lower/NR-upper proof')
    claim('BOTTLENECK_MIGRATION_EVIDENCE','SUPPORTED_AS_CONDITIONAL_RESOURCE_INTERACTION','R1 material addition exposes original L2/L3 losses1524/1450',limitation='Not a unique bottleneck theorem,not first-stage policy reoptimization')
    claim('WORST_SCENARIO_SWITCH_EVIDENCE','COMPLETE_TIE_SETS_FOR_NR_BOUND_EQUAL_POLICIES;CELL_MIXED_PENDING','worst_scenario_identity.csv',limitation='No invented complete ranking or dictionary tie split')
    claim('BUDGET_COVERAGE_ADEQUACY','NORMALIZED_RESEARCH_BUDGET_ONLY','B215,material acquisition min1 implies N<=215',limitation='No real enterprise budget or service-rate interpretation')
    claim('RISK_CATALOG_COVERAGE','U0_NO_EXPOSURE_FOR_TESTED_L2_L3_POLICIES;U1_EXPOSES_POTENTIAL','catalog vector mapping and matched endpoints',limitation='Not proof U0 is wrongly calibrated; U1 severity/time not current-case empirical distribution')
    for k in ('L2_REAL_EVENT_EVIDENCE','L3_REAL_EVENT_EVIDENCE'):claim(k,'EVENT_EXISTENCE_PROXY_ONLY','event_evidence_register.csv;official source links',scope='Noncase companies/routes;5 unplanned +1 planned negative screen',limitation='No direct current-case Pack capacity or lane denominator')
    claim('REAL_EVENT_PARAMETER_MAPPING','INSUFFICIENT_EVIDENCE','event_to_model_mapping.csv',limitation='period_days NULL;do not map channel width,recall18units or assembly shutdown to Pack severity')
    claim('U2_CANDIDATE_DESIGN_READINESS','SYMBOLIC_CONDITIONAL_NUMERIC_BLOCK','candidate_U2_design.md')
    claim('RISK_SET_REVISION_REQUIRED','NOT_ESTABLISHED_PRESERVE_U0','risk_catalog_revision_recommendation.md',next_task='Obtain independent case time/lane/Pack-process evidence then separately freeze U2')
    claim('P0_PRIMARY_MODEL_CANDIDATE','SUPPORTED_IN_CURRENT_Q_ZERO_TIME_COST_DOMAIN','Batch1 nine exact conditional P0/P1 pairs')
    claim('P1_INDEPENDENT_MECHANISM_VALUE','NOT_DEMONSTRATED_IN_CURRENT_DOMAIN','same nine pairs and current ablation')
    claim('P2_ECONOMIC_EXTENSION_NECESSITY','NOT_IDENTIFIED_CURRENT_REAL_HOLDING_AND_PIPELINE_COSTS_UNKNOWN','prior economic ledger and no new calibration')
    claim('BUFFER_FORM_INNOVATION_EVIDENCE','CONDITIONAL_MECHANISM_CANDIDATE_NOT_GENERIC_ORIGINALITY','Batch1 formation constraints + equal-material U1; literature map')
    claim('BUFFER_POSITION_INNOVATION_EVIDENCE','U1_PHYSICAL_ONLY_CURRENT_U0_ECONOMIC_INCREMENT_NOT_SUPPORTED','T1/OEM matched material and budget')
    claim('RISK_MATCHING_INNOVATION_EVIDENCE','PARTIALLY_SUPPORTED_UNDER_STRUCTURAL_STRESS','different fixed policies survive different fully blocked layers;future M3 needed')
    claim('BOTTLENECK_MIGRATION_INNOVATION','CASE_EVIDENCE_SUPPORTED_ORIGINAL_THEORY_NOT_CLAIMED','matched material-relax interaction; literature method mapping')
    claim('RISK_TOLERANCE_CONTRIBUTION','CONDITIONAL_APPLICATION_NOT_NEW_TTS_THEORY','frozen grid intervals;Simchi-Levi2015/2018 prior art')
    claim('CCG_DEVELOPMENT_NECESSITY','NOT_JUSTIFIED_BY_CURRENT_NATIVE_SOLVER_RUNTIME','runtime_and_resource_statistics.csv',limitation='Current Direct benchmarks small native Runtime;full future pilot not run;Python checks/I/O are separate')
    claim('BATCH3_READINESS','CONDITIONAL_REVIEW_AND_SEPARATE_AUTHORIZATION','M3_task_mapping_and_reuse.csv;counterfactual_task_gap.csv',next_task='Prioritize U0 subset-policy differences,full fixed-policy matrix and reviewed reuse')
    for key in ('REAL_CASE_ECONOMIC_CALIBRATION','REAL_CASE_OPERATIONAL_CALIBRATION','FORMAL_PAPER_EXPERIMENT_READINESS'):claim(key,'BLOCK','prior calibration decisions unchanged;current experiment is exploratory')
    claim('FORMAL_SOLVER_EXECUTION_AUTHORIZED','FALSE','both independent grant files closed;Batch3 not executed')
    atomic_json(D/'integrated_mechanism_decision.json',counts)
    batchdecision={k:v for k,v in counts.items() if k.startswith('BATCH2') or k in ('BASELINE_INTEGRITY','BUFFER_PROTECTION_VALUE','BUFFER_FORM_MECHANISM','BUFFER_POSITION_MECHANISM','JOINT_CONFIGURATION_VALUE','ECONOMIC_SUBSTITUTION_EVIDENCE','MULTIPLE_OPTIMA_DIAGNOSTIC','BATCH3_READINESS','FORMAL_SOLVER_EXECUTION_AUTHORIZED')}
    batchdecision['execution_counts']=dict(planned=4,reused=1,new_tasks=3,new_optimize_calls=ba['calls'],certified=4,failures=0,resource_exceptions=0,Full_reference='OPT_014 separately certified,not additional Batch2 task')
    atomic_json(A/'batch2_decision.json',batchdecision)
    exposure=dict(counts,execution_counts=dict(hard_cap=60,actual_calls=rb['calls'],unused_calls=60-rb['calls'],certified_native_new_tasks=rb['calls'],historical_native_reuse=1,analytic_zero_policy_certificates=5,full_outage_new_calls=14,original_U0_new_calls=10,resource_relax_new_calls=6,grid_search_new_calls=20,equal_material_new_calls=6,nominal_new_calls=6,failures=0,resource_exceptions=0))
    # Actual task categories from frozen definitions, not relabelled to hide calls.
    ts={t['task_id']:t for t in load(B/'frozen_diagnostic_tasks.json')};actual=[t for tid,t in ts.items() if tid in rb['results'] and tid!='Full__NR'];category=defaultdict(int)
    for t in actual:category[t['variant']['kind']]+=1
    exposure['execution_counts']['actual_categories']=dict(category)
    exposure['execution_counts']['category_accounting']='actual_categories mutually exclusive and sum to56; equal_material_new_calls=6 is an overlapping subset of NR2+OUTAGE4,not an additional category'
    exposure['execution_counts']['full_outage_new_calls']=category['OUTAGE']
    exposure['execution_counts']['nominal_new_calls']=category['NR']
    atomic_json(B/'risk_exposure_pilot_decision.json',exposure)
    table(D,'innovation_evidence_matrix.csv',[dict(claim=k,**v) for k,v in counts.items()])
    bottlenecks=[dict(mechanism='UPSTREAM_MATERIAL_LIMIT',evidence='Normal Q=N for sampled policies;material cut N<=215',status='SUPPORTED_IN_RSP_C',counterexample='R1 adds2791kits Q2378',causal=True),dict(mechanism='POST_CAPACITY_REDUNDANCY',evidence='Normal cap294>N<=215;R2/R3 no gain',status='SUPPORTED_BOUNDED_ORIGINAL_POLICY_DOMAIN',counterexample='R1 makes downstream capacity and L2/L3 consequential',causal=True),dict(mechanism='UPSTREAM_MASKING_L2',evidence='D_L2 base0 vsR1 1524 under identical fixed Cell212',status='MATCHED_INTERACTION_SUPPORTED',counterexample='T1/OEM buffer avoids post production exposure',causal=True),dict(mechanism='UPSTREAM_MASKING_L3',evidence='D_L3 base0 vsR1 1450',status='MATCHED_INTERACTION_SUPPORTED',counterexample='OEM159 survives full transportation block',causal=True),dict(mechanism='JOINT_RESOURCE_BOTTLENECK',evidence='R1 alone2378 vsR42658',status='PARTIAL_NO_UNIQUE_RESOURCE_SET',counterexample='R1+P andR1+T individual tests not run',causal='PARTIAL'),dict(mechanism='BOM_COMPONENT_IMBALANCE',evidence='all new supply and buffering use complete10/6/4 kits',status='NOT_IDENTIFIED',counterexample='Not a raw-enterprise balance proof',causal=False),dict(mechanism='TEMPORAL_MISMATCH',evidence='lead cutoffs72/73 and duration grid',status='PARTIAL',counterexample='No onset re-timing control',causal=False)]
    table(B,'bottleneck_identification.csv',bottlenecks)
    text(B,'bottleneck_root_cause_report.md','# 瓶颈根因\n\n原RSP-C所有准备政策受B215约束且每套组件基础费1，N<=215；无普通电池库存/在途信用，后续20期上游提前期超过14期履约窗，任一电池生产或运输时期的流量都不超过总N，正常容量294因此在该域内冗余。不是根据单一最优见证推断上界。\n\n固定Cell212在NR、原L2、原L3下Q均212。供给诊断R1增加2791完整套组件，不改变原PRE及费用；R1-NR2378、R1-L2854、R1-L3928，匹配风险损失分别1524、1450。这是该诊断域内的物料遮蔽交互证据；免费供给不能当真实保护政策。R2/R3单独松弛无改善，R4达到2658电池路径截止期上界；尚未分离R1+P和R1+T，不能指定唯一瓶颈。\n')
    text(A,'bottleneck_migration_evidence.md',(B/'bottleneck_root_cause_report.md').read_text(encoding='utf-8'))
    text(B,'capacity_risk_interaction_design.md','# 二维机制设计（仅预注册，不运行额外笛卡尔积）\n\n现有固定状态：Cell212、T172、OEM159、混合80/108、诊断可用组件3003套。能力取U0逐期原值、预冻结格点、完全中断；不用任意无穷容量。H1组件增加暴露L2、H2加工形成T降低生产依赖、H3增T可能暴露L3、H4OEM降低运输依赖、H5预算/配额改变切换、H6是否改第一阶段最优集均独立假设。当前只验证固定政策和小组匹配反事实，不将其升级为风险下第一阶段政策再优化证据。剩余4次不用于事后扩网格；未来最小补充为R1+P、R1+T分别2个NR对照，再审阅是否需要风险下控制。\n')
    text(B,'risk_catalog_revision_recommendation.md','# 风险目录建议\n\nU0在本组固定政策L2/L3没有服务损失，并不表示风险约束未实现；U1完全中断及供给松弛后损失已经认证。保留U0全部55条及历史。可提出U2独立设计，但现有外部证据未给出当前Pack工序/运输线路能力分母或期长，不能认定U0定量设置错误。严重度临界区间来自平坦14期U1，不自动移植至持续11期渐进恢复的U0。\n')
    text(A,'form_position_identifiability.md','# 形态与位置识别\n\n中心Full与最佳单状态T1同为172、费用215，无严格联合增益；Cell104、OEM159，无独立控制时统称JOINT_BUFFER_STATE_EFFECT。相同159套物料的U1反事实：Cell在L2全中断为0、T1/OEM为159；L3全中断T1为0、OEM159。这是同物理数量下的防护差异，但各状态费用不同（Cell159、T1795/4、OEM4293/20）。同预算U0下OEM少于T1，物理保护价值不等于当前目录下经济最优位置优势。\n\nBatch1 C108混合服务148；该资源域内Cell-only与中心Cell-only投影相同，p=xT+xO=0使C限额冗余，故单Cell上界104；单T/O受N<=C108约束，服务上界108。因此该域联合增益至少40，非中心Delta_joint，不伪造未求解的单状态精确最优。\n')
    common='\n\n授权A与B分别关闭，不借用调用数。正式模型、U0、C&CG、原始数据及旧结果不改；ML/GNN0，正式论文实验0，Batch3未启动。所有结论仅本案例和已冻结设计域；真实校准仍BLOCK。'
    text(A,'batch2_buffer_ablation_report.md','# Batch 2 终端缓冲消融\n\n原计划4任务，No-buffer复用1，新解Cell/T1/OEM共3，36/36新增调用，4/4精确认证。Full为已认证OPT014参照，不计新增Batch2任务。270项测试重新通过。\n\n|政策|最坏服务|标准化费用|\n|---|---:|---:|\n'+''.join(f"|{r['policy']}|{r['worst_service']}|{r['cost']}|\n" for r in policy)+'\nFull相对最佳单状态增益0，同服务费用也没有严格改善。全部相关终端坐标范围为单点，但不证明时间轨迹或追索轨迹唯一。风险中单一可行追索见证不能当逐情景Q；完整最坏集/待认证状态见worst_scenario_identity.csv。No/T/O/Full的U0逐情景值可用鲁棒见证下界及匹配NR上界相等证明；Cell/Mixed的完整L1最坏身份仍待后续授权。\n\n性能：执行器总墙钟'+str(ba['total_wall'])+'秒；新增solver Runtime见runtime表；不解释为算法提速。'+common)
    text(B,'integrated_risk_exposure_report.md','# 综合风险暴露结果\n\n'+json.dumps(science,ensure_ascii=False,indent=2)+'\n\n完全中断证明潜在防护机制：Cell212在L2/L3均降至0；T1172在L2保持172、L3降0；OEM159两类均保持159；Mixed188在L2降108、L3降0。No-buffer由物料割及精确可行见证无求解器认证0。\n\nU0选定最限制S3_LONG_GRADUAL在各政策下无独立L2/L3损失，其他同层轨迹仅在逐期容量向量支配关系通过时才继承零损失证据。不得用累计能力损失相同推断等效。\n\nCell-L2和T1-L3的14期平坦严重度临界区间均位于已测15/16无损与31/32有损之间；这是格点区间，不是连续精确阈值。完全中断持续期已测10期无损、13期有损，耐受整数区间[10,12]；不能指定未测11/12的精确边界。OEM全14期仍无损为右删失下界，不是无限耐受。\n\n上游诊断证据、模型差异、独立证书和资源CSV均保留。U1与资源松弛不混入U0；U2未实施。\n\n外部事件6条、当前案例直接证据0、能量化映射当前模型参数0，不能反向选择事件配合U1结果。文献映射纠正了2024在线/2025卷期等差异，明确既有TTS、BOM诊断、库存柔性与多级库存并非本文原创。'+common)
    text(D,'integrated_mechanism_review.md','# 综合机制评审\n\nDetected axes: task_type=optimization; evidence_type=ablation/robustness/real-world/reproducibility; failure_mode=overclaimed-results/unfair-comparison; stage=audit。使用ieee-experiment技能组织证据矩阵，未增加其未授权实验。\n\n程序验收与科学结论分开：Batch2四任务全部认证；专项56次新增原生调用、1个历史NR复用、5个无求解器零物料证书；60次中4次未用，不为了填额度追加试验。\n\n保留的候选贡献：有限预算/准备配额与BOM形态形成的可达性；同物料量与同预算防护收益分离；在固定政策和明确资源反事实下的上游物料遮蔽/瓶颈交互解释。收缩：中心条件联合配置严格优越、U0下OEM经济优势、完整P1必需、通用TTS原创、求解工程提速等于算法创新。\n\n原U0下L2/L3独立损失在所测政策中为0，不应声称只是正损失被L1全局最坏目标掩盖。Cell/Mixed最坏族可由其他族排除为L1，但完整最坏身份仍待证；T1/Full/OEM全部55条可证明并列，不选择字典序代表。\n\n外部证据仅支持中断机制存在，当前期长与Pack/路线能力映射不完整；不能将极端U1潜在价值包装为当前案例典型风险。逐字段状态、证据、限制、反例及后续任务见integrated_mechanism_decision.json和innovation_evidence_matrix.csv。'+common)
    text(D,'model_selection_implications.md','# 模型选择\n\n优先保留P0作为Q总准备配额、零时间成本域的主模型候选；九组P0/P1值/范围一致，当前没有独立P1增益证据。P1保留作物料/时间机制正确性基准；P2需先冻结可解释时间成本和现实/参数化范围后另行验证，不能因为公式存在自动必要。Direct原生求解目前较快，主要工程耗时是精确检查/导出/输入验证，不据此启动新的正式C&CG。一般多级库存、TTS、BOM守恒及库存前置均有明确先行文献，创新表述须限定到当前组合条件及有证据的交互。\n')
    text(D,'next_stage_recommendation.md','# 下一阶段建议\n\n1. 先独立验收本轮证书与U1/资源松弛范围，保留全部负结果。\n2. 如继续原Batch3，先审阅220格M3映射、NR/风险恢复对照缺口、全PRE源身份和可复用模型/上下文证明，再单独授权；本轮未执行。\n3. 最小瓶颈补充可为固定Cell供给R1后分别仅增加生产或仅增加运输能力，不能把R4直接解释为唯一环节瓶颈。\n4. U2需要独立案例期长、Pack工序和T1-OEM线路分母、恢复过程证据；本轮不修订U0，不用U1结果反向选数。\n5. 优先简洁P0，保留P1验证与P2条件性扩展；除非出现真实原生求解瓶颈，暂不研发正式C&CG。\n')
if __name__=='__main__':main()
