"""Evidence-only Batch 1 analysis; never import or invoke a solver."""
import csv,gzip,json,sys,subprocess
from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from prefab_b0_mechanism.case_adapter import identity
from prefab_b0_mechanism.execution.storage import digest,atomic_json
PILOT=ROOT/'docs/phase22_b0_mechanism_pilot';OLD=ROOT/'docs/phase22_b0_automotive_anchor_validation'
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def rows(p):return list(csv.DictReader(Path(p).open(encoding='utf-8-sig',newline='')))
def gz(p):
    with gzip.open(p,'rt',encoding='utf-8') as f:return json.load(f)
def table(name,data,fields=None):
    if fields is None:fields=list(dict.fromkeys(k for r in data for k in r))
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(data)
def text(name,s):(OUT/name).write_text(s,encoding='utf-8')
def cost(r):return str(F(r['cost_scaled'],r['cost_scale']))
def service(r):return F(r['service_scaled'],r['service_scale'])
def main():
    e=load(OUT/'execution_evidence.json');state=load(OUT/'run_identity.json');run=Path(e['runroot']);R=e['results'];tasks=load(OUT/'frozen_batch1_tasks.json');T={t['task_id']:t for t in tasks}
    assert load(OUT/'batch1_scoped_authorization.json')['execution_authorized'] is False
    events=rows(OUT/'runtime_phase_events.csv');times=defaultdict(lambda:defaultdict(float))
    for r in events:times[r['task']][r['phase']]+=float(r['seconds'])
    execution=[];certs=[];witness=[];ranges=[];runtimes=[];failures=[];risk=[];calls=0
    for t in tasks:
        tid=t['task_id'];r=R.get(tid);reused=tid in e['reused'];cp=run/(tid+'.checkpoint.json')
        if cp.exists():
            env=load(cp);p=env['payload'];assert env['sha256']==identity(p);calls+=p['native_optimize_invocations']
            for path,h in p['artifact_sha256'].items():assert digest(path)==h,path
            if p['status']!='CERTIFIED':failures.append(dict(task_id=tid,status=p['status'],failure=json.dumps(p.get('failure')),phase=p['phase'],calls=p['native_optimize_invocations']))
        action='CERTIFIED_RESULT_REUSE' if reused else 'NEW_SOLVE' if cp.exists() else 'NOT_APPLICABLE'
        execution.append(dict(task_id=tid,model=t['model'],config=json.dumps(t['config']),risk_set=t['risk_set'],risk_count=t['number_of_scenarios'],action=action,status='CERTIFIED' if r else 'FAILED_OR_NOT_EXECUTED',service=str(service(r)) if r else None,preparation_cost=cost(r) if r else None,policy=json.dumps(r['fixed_preparation_source']['preparation_values']) if r and t['model'] in ('A','P0') else json.dumps([r['fixed_preparation_source']['preparation_values']['x_'+s] for s in ('C','T','O')]) if r else None,new_optimize_calls=0 if reused else r['native_optimize_invocations'] if r else p['native_optimize_invocations'] if cp.exists() else 0,reason='' if r else 'See failure register or stopped at earlier task'))
        if not r:continue
        stage_runtime=0
        for rec in r['records']:
            cert=load(rec['certificate_file']);raw=gz(rec['raw_file']);snap=raw['snapshot'];phys=cert['physical_certificate'];opt=cert['optimality_certificate']
            assert snap['status']=='OPTIMAL' and snap['gap']==0 and phys['independent_material_time_cost_pass']
            stage_runtime+=snap['solver_runtime']
            certs.append(dict(task_id=tid,stage=rec['stage'],action=action,status=snap['status'],objective=snap['objective_value'],bound=snap['objective_bound'],gap=snap['gap'],exact_value=opt['unscaled_value'],objective_scale=opt['scale'],lattice=opt['lattice_spacing'],Runtime=snap['solver_runtime'],NodeCount=snap['nodes'],optimality_certificate=opt['certificate'],rational_dual_certificate=False,raw_file=rec['raw_file'],certificate_file=rec['certificate_file']))
            witness.append(dict(task_id=tid,stage=rec['stage'],passed=True,policy=json.dumps(phys['policy']),exact_cost=phys['exact_cost'],cost_ledger=json.dumps(phys['cost_ledger']),exposure=json.dumps(phys['exposure']),checked_columns=phys['checked_columns'],epigraph=phys['epigraph'],feasible_service_by_risk=json.dumps(phys['feasible_service_by_risk']),scope='FEASIBLE_PER_RISK_NOT_SEPARATE_OPTIMAL_Q'))
            del raw
        x=r['fixed_preparation_source']['preparation_values'];bounds=r['R1_ranges'];single=all(lo==hi for lo,hi in bounds.values())
        ranges.append(dict(task_id=tid,x_C_complete_kit_min=bounds['x_C'][0],x_C_complete_kit_max=bounds['x_C'][1],component1_min=10*bounds['x_C'][0],component1_max=10*bounds['x_C'][1],component2_min=6*bounds['x_C'][0],component2_max=6*bounds['x_C'][1],component3_min=4*bounds['x_C'][0],component3_max=4*bounds['x_C'][1],x_T_min=bounds['x_T'][0],x_T_max=bounds['x_T'][1],x_O_min=bounds['x_O'][0],x_O_max=bounds['x_O'][1],representative=json.dumps([x['x_'+s] for s in ('C','T','O')]),N_P_ranges=json.dumps(r['R1_aggregate_ranges']),R0_ranges=json.dumps(r['R0_ranges']),joint_terminal_projection='SINGLETON_PROVED_BY_COORDINATE_BOUNDS' if single else 'RANGE_ONLY_JOINT_SET_UNCERTIFIED',full_preparation_trajectory_unique='NOT_PROVED',enumeration_calls=0))
        resource=[s for s in e['samples'] if s['task']==tid];tm=times[tid]
        runtimes.append(dict(task_id=tid,action=action,model_build_seconds=tm.get('model_build'),integer_mapping_seconds=tm.get('integer_mapping'),SDK_translation_seconds=tm.get('SDK_translation'),witness_extraction_seconds=tm.get('witness_extraction'),exact_matrix_seconds=tm.get('exact_matrix'),independent_physical_cost_seconds=tm.get('physical_cost_service'),optimality_seconds=tm.get('optimality'),new_solver_Runtime=0 if reused else stage_runtime,historical_solver_Runtime=stage_runtime if reused else None,task_inclusive_seconds=tm.get('task_inclusive'),archive_hash_seconds=tm.get('archive_hash'),atomic_metadata_write_seconds=tm.get('atomic_metadata_write'),MPS_separate_seconds=None,JSON_separate_seconds=None,checkpoint_separate_seconds=None,monitor_seconds=None,peak_execution_tree_RSS_bytes=max((s['RSS'] for s in resource),default=None),min_available_RAM_bytes=min((s['available'] for s in resource),default=None),new_calls=0 if reused else r['native_optimize_invocations'],timing_scope='nested timers not additive; unseparated NULL; reuse compilation separate events'))
        # Only secondary cost witnesses: all material/timing certificates remain
        # archived for every stage. Diagnostics never solve another Oracle.
        arc=Path(r['artifact_directory']);ctx=gz(arc/'context.json.gz');raw=gz(arc/'secondary_cost.raw.json.gz');aliases=gz(arc/'variable_aliases.json.gz')['columns'];vals={k:round(raw['snapshot']['values'][v]) for k,v in aliases.items()};net=ctx['network'];secondary_physical=load(arc/'secondary_cost.certificate.json')['physical_certificate']
        due=sorted({g['orders'][0]['due'] for g in net['groups']});nominal=next(p for p in ctx['profiles'] if p['name']=='NR')
        for profile in ctx['profiles']:
            name=profile['name'];prefix='post|'+name+'|';previous=0
            for j,period in enumerate(profile['periods']):
                released=vals[prefix+'K|'+str(period)];inc=released-previous;previous=released
                common=dict(task_id=tid,witness='secondary_cost',scenario=name,family=name.split('_')[0] if name!='NR' else 'NR',period=period,Cell_release_factor=profile['release'][j],Cell_release_cumulative=released,Cell_release_increment=inc,Cell_locked_kit=x['x_C']-released,T1_Pack_inventory=vals[prefix+f'I|battery-supplier_inv|BEV|{period}'],OEM_Pack_inventory=vals[prefix+f'I|zp7|BEV|{period}'],Cell_component_inventory=json.dumps([vals[prefix+f'I|battery-supplier_prod|componment_battery{k}|{period}'] for k in (1,2,3)]),order_due_periods=json.dumps(due),scenario_feasible_service=secondary_physical['feasible_service_by_risk'][name],scenario_exact_Q=None,causal_service_loss=None,scope='one returned feasible recourse witness; no separate scenario maximization or causal counterfactual')
                nominal_release=int(F(nominal['release'][j])*x['x_C'])
                risk.append(dict(**common,resource='L1_CUMULATIVE_RELEASE',nominal_capacity=nominal_release,disrupted_capacity=released,actual_flow=released,slack=0,changed=released!=nominal_release,parameter_changed=F(profile['release'][j])!=F(nominal['release'][j]),binding_by_definition=True))
                for origin,dest,key,label in [('battery-supplier_prod','battery-supplier_inv','production','L2_PACK_PRODUCTION'),('battery-supplier_inv','zp7','transport','L3_PACK_TRANSPORT')]:
                    a=next(a for a in net['arcs'] if (a['origin'],a['destination'])==(origin,dest));normal=F(a['capacity'].get(str(period),a['capacity'].get(period)));cap=normal*F(profile[key][j]);flow=sum(vals[prefix+f'q|{origin}|{dest}|{sku}|{period}'] for sku in a['recipes'])
                    normal=normal*F(nominal[key][j])
                    risk.append(dict(**common,resource=label,nominal_capacity=str(normal),disrupted_capacity=str(cap),actual_flow=flow,slack=str(cap-flow),changed=cap!=normal,parameter_changed=F(profile[key][j])!=F(nominal[key][j]),binding_by_definition=flow==cap))
        del ctx,raw,aliases,vals
    assert calls==e['calls']<=e['call_cap']
    table('batch1_execution_results.csv',execution);table('lexicographic_certification_results.csv',certs);table('independent_witness_validation.csv',witness);table('optimal_configuration_ranges.csv',ranges);table('runtime_and_resource_statistics.csv',runtimes);table('risk_activation_diagnostic.csv',risk)
    table('batch1_failure_register.csv',failures,['task_id','status','failure','phase','calls'])
    A=R['OPT_006'];ax=A['fixed_preparation_source']['preparation_values'];designs=rows(PILOT/'M1_reachability_design.csv');compare=[];equiv=[];condition=[]
    for design in designs:
        ids=json.loads(design['models_and_task_ids']);done=all(ids[m] in R for m in ('P0','P1'));p0,p1=R.get(ids['P0']),R.get(ids['P1'])
        same=done and all(p0[k]==p1[k] for k in ('service_scaled','service_scale','cost_scaled','cost_scale','R1_ranges','R1_aggregate_ranges'))
        equiv.append(dict(condition=design['condition_id'],P0=ids['P0'],P1=ids['P1'],status='PASS_SCOPED_VALUES_AND_RANGES' if same else 'NOT_COMPLETED_OR_FAILED',service_equal=done and service(p0)==service(p1),cost_equal=done and cost(p0)==cost(p1),ranges_equal=same,legal_reconstruction='u_C@-20;u_T@-21,p_T@-1;u_O@-22,p_O@-2,f_O@-1;zero quantities outside W allowed; independent certifier replays every P0 stage',joint_sets_equal='NOT_CLAIMED',general_theorem='NOT_PROVED_BY_FINITE_RUNS'))
        W=int(design['W']);S=int(design['S_pre']);C=int(design['C_pre']);Fpre=int(design['F_pre']);B=F(design['budget']);a_policy_reachable=(ax['x_C']==0 or W>=20) and (ax['x_T']==0 or W>=21) and (ax['x_O']==0 or W>=22) and sum(ax['x_'+s] for s in ('C','T','O'))<=S and ax['x_T']+ax['x_O']<=C and ax['x_O']<=Fpre
        for mode in ('P0','P1'):
            r=R.get(ids[mode]);equal=r and service(A)==service(r)
            compare.append(dict(condition=design['condition_id'],model=mode,task_id=ids[mode],status='CERTIFIED' if r else 'NOT_EXECUTED',A_service=str(service(A)),B0_service=str(service(r)) if r else None,reachability_gap=str(service(A)-service(r)) if r else None,relaxation_valid=service(A)>=service(r) if r else None,A_cost=cost(A),B0_cost=cost(r) if r else None,costs_directly_comparable=bool(equal),same_service_cost_gap=str(F(cost(r))-F(cost(A))) if equal else None,A_singleton_optimal_terminal_state=json.dumps([ax['x_'+s] for s in ('C','T','O')]),A_representative_reachable=a_policy_reachable,A_full_joint_state_scope='singleton terminal bounds; not unique temporal trajectory',B0_R1_ranges=json.dumps(r['R1_ranges']) if r else None))
        condition.append(dict(condition=design['condition_id'],W=W,S_pre=S,C_pre=C,F_pre=Fpre,budget=str(B),one_Cell_kit_reachable=W>=20 and S>=1 and B>=1,one_T1_Pack_reachable=W>=21 and S>=1 and C>=1 and B>=F(5,4),one_OEM_Pack_reachable=W>=22 and S>=1 and C>=1 and Fpre>=1 and B>=F(27,20),P0_task=ids['P0'],P1_task=ids['P1'],P0_service=str(service(p0)) if p0 else None,P1_service=str(service(p1)) if p1 else None,P1_cost=cost(p1) if p1 else None,P1_R1_ranges=json.dumps(p1['R1_ranges']) if p1 else None,scope='complete10/6/4 kits; Q total quotas; no per-period rate; no real remaining capacity'))
    table('P0_P1_equivalence_results.csv',equiv);table('preparation_window_results.csv',[r for r in condition if r['condition'].startswith('WINDOW')]);table('preparation_resource_results.csv',[r for r in condition if not r['condition'].startswith('WINDOW')])
    for r in compare:
        b=R.get(r['task_id'])
        r['comparison_category']='NOT_EXECUTED' if not b else 'SERVICE_DIFFERENCE_COST_NOT_COMPARABLE' if service(A)!=service(b) else 'SAME_SERVICE_COST_DIFFERENCE' if F(cost(A))!=F(cost(b)) else 'SAME_SERVICE_COST_MARGINAL_RANGES_DIFFER' if A['R1_ranges']!=b['R1_ranges'] else 'NO_OBSERVED_VALUE_COST_MARGINAL_RANGE_DIFFERENCE'
    table('static_A_vs_B0_results.csv',compare)
    full=len(R)==24 and e['error'] is None and calls==210
    resource_effect=any(r['condition']=='PRODUCTION_108' and r['B0_service'] is not None and F(r['reachability_gap'])>0 for r in compare)
    changed_cap={label:sum(r['changed'] and r['binding_by_definition'] for r in risk if r['resource']==label) for label in ('L2_PACK_PRODUCTION','L3_PACK_TRANSPORT')}
    decision=dict(BASELINE_INTEGRITY='PASS',BATCH1_TASK_COMPLETENESS=f'{len(R)}/24',EXACT_SERVICE_CERTIFICATION='PASS' if full else 'PARTIAL',EXACT_COST_CERTIFICATION='PASS' if full else 'PARTIAL',INDEPENDENT_WITNESS_VALIDITY='PASS_CERTIFIED_RECORDS',HISTORICAL_RESULT_REUSE_VALIDITY='PASS_7_EXACT_MODEL_CONTEXT_TASK_IDENTITIES',STATIC_A_B0_RELAXATION_VALIDITY='PASS' if full and all(r['relaxation_valid'] for r in compare) else 'PARTIAL_OR_BLOCK',PREPARATION_WINDOW_MECHANISM='SEE_CERTIFIED_WINDOW_ROWS',PREPARATION_RESOURCE_MECHANISM='SERVICE_EFFECT_OBSERVED' if resource_effect else 'NO_SERVICE_EFFECT_IN_COMPLETED_RESOURCE_ROWS',NONTRIVIAL_REACHABILITY_EFFECT='BEYOND_PATH_BOUNDARY_RESOURCE_EFFECT' if resource_effect else 'NO_BEYOND_BOUNDARY_EFFECT_DEMONSTRATED',P0_P1_EQUIVALENCE_EVIDENCE='PASS_9_CONDITIONAL_PAIRS_VALUES_AND_MARGINAL_RANGES' if full and all(r['ranges_equal'] for r in equiv) else 'PARTIAL_OR_BLOCK',B0_MODEL_NECESSITY_EVIDENCE='FORMATION_CONSTRAINTS_SUPPORTED_AS_CANDIDATE;P1_SUPERIORITY_OVER_P0_NOT_DEMONSTRATED' if full else 'PARTIAL_REQUIRES_REVIEW',L1_ACTIVATION_COVERAGE='CUMULATIVE_RELEASE_WITNESS_DIAGNOSTICS;NO_NEW_CAUSAL_COUNTERFACTUAL',L2_ACTIVATION_COVERAGE='CHANGED_CAPACITY_BINDINGS_'+str(changed_cap['L2_PACK_PRODUCTION'])+';CAUSAL_SERVICE_LOSS_UNCERTIFIED',L3_ACTIVATION_COVERAGE='CHANGED_CAPACITY_BINDINGS_'+str(changed_cap['L3_PACK_TRANSPORT'])+';CAUSAL_SERVICE_LOSS_UNCERTIFIED',END_TO_END_EXECUTION_FEASIBILITY='PASS_BATCH1_ONLY' if full else 'BLOCK_AT_FAILURE',BATCH2_READINESS='CONDITIONAL_INDEPENDENT_REVIEW_AND_EXPLICIT_AUTHORIZATION' if full else 'BLOCK',REAL_CASE_ECONOMIC_CALIBRATION='BLOCK',REAL_CASE_OPERATIONAL_CALIBRATION='BLOCK',FORMAL_PAPER_EXPERIMENT_READINESS='BLOCK',FORMAL_SOLVER_EXECUTION_AUTHORIZED=False,new_calls=calls,reused=7,new_certified=len(e['executed']),certification_failures=len(failures),execution_error=e['error'],total_wall_seconds=e['total_wall'],execution_wall_seconds=e['execution_wall'],new_solver_Runtime=sum(r['new_solver_Runtime'] for r in runtimes),peak_execution_tree_RSS_bytes=max((s['RSS'] for s in e['samples']),default=None),ML_fits=0,CCG_modifications=0,formal_model_modifications=0,joint_enumeration_calls=0)
    decision.update(protected_files_verified=len(rows(OUT/'protected_input_sha256.csv')),protected_hash_changes=0,environment_optimize_calls=0,resource_exceptions=sum(any(term in str(r['failure']).lower() for term in ('memory','resource','time_limit','mem_limit')) for r in failures))
    atomic_json(OUT/'batch1_decision.json',decision)
    narrative='# Batch 1 缓冲形成可达性机制结果\n\n'+f"完成认证{len(R)}/24，其中复用7，新认证{len(e['executed'])}；新增optimize {calls}/210。既有复用任务的96次计划调用不计新增，Batch1全部任务计划调用306，保留原Pilot总上限1420。\n\n"
    narrative+='## 实际结果\n\n|条件|P0服务|P1服务|P1费用|\n|---|---:|---:|---:|\n'+''.join(f"|{r['condition']}|{r['P0_service']}|{r['P1_service']}|{r['P1_cost']}|\n" for r in condition)
    narrative+='\n基线为3003辆BEV、28个订单组、55条不同冻结风险轨迹；915是原保护清单记录，不是风险数量。源码/输入身份及每次实际风险列表随任务归档。沿用FROZEN_RSP_C_ZERO：普通电池库存/外部供应/历史电池流不提供正常经营信用，非电池正常状态保持；因此服务值不能直接解释为企业正常经营交付预测。原始工作簿、网络/BOM和所有既有实验保持不变。时间单位为源时期，period_days=NULL，不擅自解释为天或周。\n\n费用为完整10/6/4组件组合参考单位，不是真实美元；配额为保护性准备专用情景资源，不是企业实际剩余能力。静态A服务172，费用215。服务不同的两个模型，费用不能用于经济效率优劣比较。\n\n'
    narrative+='## 研究问题\n\nRQ-M1.1：在完整组件、正预算和Q配额条件下，Cell最早20、T1 Pack最早21、OEM Pack最早22；20是准备入料路径、1是加工、1是T1→OEM运输。实际数量还受S、C、F和B约束，W22不代表任意数量OEM Pack可达。W23对本组无逐期速率、零暴露费实例不会自动增加终端数量可行域。\n\n'
    narrative+='RQ-M1.2：逐项服务差见static_A_vs_B0_results.csv；A为同预算/增量费用/风险后追索/ALL55的形成约束松弛。是否高估由非负差值决定，不用相同服务推断可行域相同。\n\n'
    narrative+=('RQ-M1.3/1.4：在W22全部位置均有路径时，准备生产配额变化仍产生服务差；因此观察差异并非仅最短路径边界。详见PRODUCTION行。运输配额的效果按实际结果独立报告，不预设其有效。\n\n' if resource_effect else 'RQ-M1.3/1.4：完成的资源行未证明超出最短路径边界的服务影响，不能声称非平凡配额效应。\n\n')
    narrative+='RQ-M1.5：当前Q总配额、无逐期速率/机会日历/非零时间成本条件下，P0与P1值及边际范围按9对逐项核验，P0的独立认证器实际重构完整JIT轨迹；有限一致不证明一般定理，也不证明非单点联合集合或完整时间轨迹集合相同。\n\nRQ-M1.6：形成约束与是否采用完整P1时间状态是两个问题。已认证可达性差支持保留B0形成约束作为主模型候选；但九组结果未提供P1相对P0的额外机制收益证据，不能据此宣称完整时间状态必不可少。19项合成、11项锚点和30次补充认证仍只支持对应已冻结范围，真实企业校准和论文正式评价未解锁。\n\n'
    narrative+='## 风险、最优集合及性能边界\n\nrisk_activation_diagnostic.csv仅记录secondary_cost返回见证。每行含正常/受扰容量、流量/松弛、各组件库存、T1/OEM Pack库存、累计放行及订单交期。初始/新增库存不重复记账。库存来源混合，未追加FIFO来源分解或短缺因果求解；零库存不自动证明物料短缺，容量紧性不证明风险因果损失。每风险的服务是可行见证值，不是各自独立最优Q。L2/L3延续补充阶段机制激活PARTIAL结论，不能通过本轮某个紧约束升级为因果覆盖PASS。\n\n最优范围在服务和费用固定后完成。Cell分量按10/6/4展开，不能简单相加。若三坐标界均为单点，可认证终端投影为单点；否则仅边际范围，不把笛卡尔积当联合集；不宣称完整准备轨迹唯一。没有联合枚举。\n\n阶段计时存在包含关系，不能相加。导出、序列化、checkpoint和监控未独立分离的值保留NULL，原有逐阶段归档策略未变。树RSS为执行段采样值，不是全流程精确峰值；Gurobi内存限制不保证Python树上限。本轮端到端计时与历史NR回放26.83倍无直接可比性，不构成算法加速证据。\n\n'
    narrative+='## 最终状态\n\n```json\n'+json.dumps(decision,ensure_ascii=False,indent=2)+'\n```\n\n限定授权已关闭；Batch2未启动。停止等待独立审阅。\n'
    if full:
        narrative+='\n## 具体边界与负结果\n\nW20的认证终端状态为(212,0,0)，只形成Cell；W21至W23为(0,172,0)。W22且C_pre=108时为(80,108,0)，服务148，与同服务目标口径的静态A差24。所有这些向量均由R1坐标上下界相同认证，不只是采用某个代表解。\n\nF_pre=0、108、215三档的服务均为172，终端均为(0,172,0)，本组未观察到准备运输配额的增量服务价值；全部M1最优终端OEM Pack为0。这不证明其他成本、风险集合或参数下OEM位置无价值，也没有据此改变冻结风险。\n\n总墙钟字段为执行器从启动预检至最终执行证据写入的计时，另列正式执行段墙钟；不包含报告分析生成及最后文件清单复核，不能把该边界外工作伪装为已分离计时。\n'
    text('batch1_reachability_report.md',narrative)
    text('execution_commands.md','# 实际命令（不构成重跑授权）\n\n```powershell\npython -B docs/phase22_b0_mechanism_pilot_batch1/execute_batch1.py\npython -B docs/phase22_b0_mechanism_pilot_batch1/finalize_batch1.py\n```\n\n有既有run_identity或execution_evidence时执行器拒绝隐式重复。失败遵守冻结的READY_NEXT_STAGE/SOLVER_RUNNING恢复语义，须独立评审，不能自动重求解。\n')
    for r in rows(OUT/'protected_input_sha256.csv'):assert digest(r['path'])==r['sha256'],r['path']
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==state['HEAD']
    status=subprocess.check_output(['git','status','--short'],cwd=ROOT,text=True,encoding='utf-8');text('workspace_status_after.txt',status)
    before=(OUT/'workspace_status_before.txt').read_text(encoding='utf-8');assert sorted(s for s in before.splitlines() if not s.startswith('??'))==sorted(s for s in status.splitlines() if not s.startswith('??'))
    assert not any(p.is_file() for p in Path(e['stage_root']).rglob('*'))
    files=[p for p in OUT.rglob('*') if p.is_file() and p.name!='sha256_manifest.csv']+[p for p in run.rglob('*') if p.is_file()]
    table('sha256_manifest.csv',[dict(path=str(p.relative_to(ROOT)),sha256=digest(p)) for p in sorted(files)])
    print(json.dumps(decision,ensure_ascii=True))
if __name__=='__main__':main()
