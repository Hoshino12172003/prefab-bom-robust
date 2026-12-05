"""Static pilot freeze. No solver import, model construction, training, or execution entrypoint."""
from collections import defaultdict,Counter
from fractions import Fraction as F
from hashlib import sha256
import argparse,json,re
from pathlib import Path
import numpy as np

from .intervention_aligned import check,read,digest,write_csv,write_json

P='docs/scenario_agent_v1/phase32p_label_recovery_diagnostic'
A='docs/scenario_agent_v1/policy_risk_coverage_diagnostic'
SOLVER=dict(version='13.0.1',Threads=1,Seed=20261110,MIPGap=0,MIPGapAbs=0,
            FeasibilityTol=1e-9,IntFeasTol=1e-9,OptimalityTol=1e-9,TimeLimit=180,
            SoftMemLimit=3.0,MemLimit=4.0,concurrent_workers=1,automatic_retries=0)


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False)


def make_policies():
    costs=(F(1),F(27,19),F(297,190));rows=[]
    for K in (215,644):
        budget=K*costs[1]
        for support in ('C','T','O','CT','CO','TO','CTO'):
            policy=tuple(int(budget/len(support)/costs[i]) if position in support else 0 for i,position in enumerate('CTO'))
            investment=sum(c*x for c,x in zip(costs,policy))
            check(investment<=budget,'Infeasible pilot policy')
            rows.append(dict(policy_id=f'K{K}_{support}',K=K,x_C=policy[0],x_T=policy[1],x_O=policy[2],
                budget=str(budget),investment=str(investment),budget_utilization=float(investment/budget),budget_feasible=True,
                support=support,fixed_policy=json.dumps(policy),costs_json=json.dumps(list(map(str,costs))),
                selection_basis='two original design budget levels, equal capital split across declared support then integer floor; no Q selection',
                source_file='artifacts/v3_phase31r_20261111_202237/design.py',status='FROZEN_NOT_AUTHORIZED'))
    check(len({r['fixed_policy'] for r in rows})==14,'Policy duplicates')
    return rows


def reuse_status(candidates,target_model):
    exact=[r for r in candidates if r['model_instance_id']==target_model and r['exact_certified']]
    if exact:
        check(len({r['Q_exact'] for r in exact})==1,'Conflicting exact target-model labels')
        return 'REUSE_CERTIFIED',exact[0]
    return ('COMPATIBILITY_BLOCKED' if candidates else 'NEW_ORACLE_REQUIRED'),None


def run(root,output=None):
    root=Path(root).resolve();out=Path(output) if output else root/'docs/scenario_agent_v1/oracle_pilot_protocol'
    check(not out.exists(),'Refuse overwrite of frozen protocol')
    protected=[p for base in (root/'experiments/scenario_agent_v1/data',root/'experiments/scenario_agent_v1/training/v1',root/'docs/scenario_agent_v1') for p in base.rglob('*') if p.is_file()]
    protected+=list((root/'src').glob('prefab*/**/*.py'));before={p:digest(p) for p in protected};sources={}
    def record(rel):
        p=root/rel;sources[rel]=digest(p);return p
    def table(rel):return read(record(rel))
    def proof_dir(folder):
        for r in table(folder+'/sha256_manifest.csv'):check(digest(record(folder+'/'+r['path']))==r['sha256'],'Prior diagnostic output hash conflict')
    proof_dir(P);proof_dir(A)
    previous=json.loads(record(P+'/audit.json').read_text(encoding='utf-8'))
    target_model=previous['common_recourse_identity']
    # Exact target instance is the archived Phase32P fixed-x recourse template, not a new equivalence waiver.
    for rel,h in previous['source_sha256'].items():check(digest(record(Path(rel).as_posix()))==h,'Phase32P input version changed')
    policies=make_policies();raw_catalog=table(P+'/battery_risk_catalog.csv');catalog_by_name={r['scenario_id']:r for r in raw_catalog}
    names=['NR']+[f'R{i}_S{s}_D7_ABRUPT' for i in (1,2,3) for s in (25,75)]
    risks=[]
    for name in names:
        row=catalog_by_name[name];details=json.loads(row['nominal_and_disrupted_rhs_json'])
        changes=sorted([(v['key'],v['disrupted']) for v in details])
        check(sha256(json.dumps(changes,separators=(',',':')).encode()).hexdigest()==row['effective_rhs_id'],'Pilot RHS hash conflict')
        risks.append(dict(scenario_id=name,effective_rhs_id=row['effective_rhs_id'],risk_family=row['risk_family'],affected_resource=row['affected_resource'],
            onset=row['onset'],duration=row['duration'],severity=row['severity'],recovery='ABRUPT',effective_periods=row['effective_periods'],
            nominal_and_disrupted_rhs_json=row['nominal_and_disrupted_rhs_json'],cumulative_reduction_by_resource_unit_json=row['cumulative_reduction_by_resource_unit_json'],
            valid_finite_uncertainty_member=True,legal_scope='explicit seven-vector diagnostic catalog; not a claim of membership in historical Gamma=2/4/6 menus',
            selection_basis='NR plus three resources at frozen severity endpoints, onset64 duration7; activation not an inclusion criterion',
            parameter_source='artifacts/v3_phase32p_20261111_224834/frozen_policy_grid.json',status='FROZEN_NOT_AUTHORIZED'))
    check(len({r['effective_rhs_id'] for r in risks})==7,'Effective RHS duplicate')
    pool=[]
    def log_check(rel,Q,h=None):
        p=record(rel)
        if h:check(digest(p)==h,'Historical solver log hash conflict')
        text=p.read_text(encoding='utf-8',errors='replace')
        m=re.findall(r'Best objective ([\deE+.\-]+), best bound ([\deE+.\-]+), gap ([\d.]+)%',text)
        check(m and F(m[-1][0])==Q and F(m[-1][1])==Q and F(m[-1][2])==0 and 'Optimal solution found' in text,'Historical exact log conflict')
    phase_rows=table(P+'/exact_label_provenance.csv')
    for r in phase_rows:
        check(digest(record(r['source_file']))==r['source_sha256'],'Phase32P JSON changed')
        d=json.loads((root/r['source_file']).read_text(encoding='utf-8'));_,_,index=r['json_pointer'].split('/');call=d['solver_calls'][int(index)]
        Q=int(r['Q_exact']);check(call['status']==2 and call['objective']==call['bound']==Q and call['gap']==0 and call['residual']<=1e-7 and call['integers']==75810,'Nonexact target-instance certificate')
        pointer=r['fixed_policy_pointer'].split('/')[1:];value=d
        for key in pointer:value=value[int(key)] if isinstance(value,list) else value[key]
        check(value==json.loads(r['fixed_policy']),'Historical fixed policy pointer mismatch')
        log_check(r['source_log'],Q,r['source_log_sha256'])
        pool.append(dict(source_set='PHASE32P',category=r['category'],model_instance_id=r['model_instance_id'],objective_version=r['objective_version'],
            fixed_policy=canonical(json.loads(r['fixed_policy'])),effective_rhs_id=r['effective_rhs_id'],Q_exact=Q,exact_certified=True,
            source_file=r['source_file'],source_pointer=r['json_pointer'],source_log=r['source_log']))
    legacy_policy={r['policy_id']:[int(r['x_'+k]) for k in 'CTO'] for r in table(A+'/historical_policy_manifest.csv')}
    for r in table(A+'/historical_exact_label_inventory.csv'):
        Q=int(r['Q_exact']);check(r['solver_status']=='OPTIMAL' and F(r['bound'])==Q and F(r['gap'])==0 and F(r['exact_matrix_residual'])==0,'Legacy exact certificate conflict')
        check(digest(record(r['source_file']))==r['source_file_sha256'],'Legacy table changed');log_check(r['log_file'],Q,r['log_sha256'])
        pool.append(dict(source_set='PHASE31R',category='A',model_instance_id=r['model_instance_id'],objective_version=r['objective_version'],
            fixed_policy=canonical(legacy_policy[r['policy_id']]),effective_rhs_id=r['effective_rhs_id'],Q_exact=Q,exact_certified=True,
            source_file=r['source_file'],source_pointer='CSV_ROW_'+r['source_row'],source_log=r['log_file']))
    prefix='experiments/scenario_agent_v1/data/v3/'
    groups={r['group_key']:json.loads(r['policy_json']) for r in table(prefix+'group_manifest_v1.csv')}
    calls={r['oracle_call_id']:r for r in table(prefix+'oracle_calls_v3.csv')}
    for r in table(prefix+'y_labels_v1.csv'):
        c=calls[r['oracle_call_id']];Q=int(r['Q_exact'])
        check(c['solver_status']=='OPTIMAL' and int(c['best_bound'])==Q and F(c['mip_gap'])==0,'V1 exact certificate conflict')
        check(digest(record(r['source_file']))==r['source_file_sha256'],'V1 original JSON changed');log_check(c['log_path'],Q)
        pool.append(dict(source_set='V1_576',category='B',model_instance_id=r['model_instance_id'],objective_version=r['objective_version'],
            fixed_policy=canonical(groups[r['group_key']]),effective_rhs_id=r['effective_rhs_id'],Q_exact=Q,exact_certified=True,
            source_file=r['source_file'],source_pointer=r['json_pointer'],source_log=c['log_path']))
    check(Counter(r['source_set'] for r in pool)==Counter(PHASE32P=756,PHASE31R=480,V1_576=576),'Source pool counts conflict')
    indexed=defaultdict(list)
    for r in pool:indexed[r['fixed_policy'],r['effective_rhs_id']].append(r)
    reuse_audit=[];queries=[];nominals=[]
    phase_policies={r['fixed_policy'] for r in pool if r['source_set']=='PHASE32P'};v1_policies={r['fixed_policy'] for r in pool if r['source_set']=='V1_576'}
    for p in policies:
        pk=canonical(json.loads(p['fixed_policy']))
        p['origin']='HISTORICAL_ENDOGENOUS_AND_PRESET' if pk in phase_policies else 'PRESET_EXPERIMENTAL'
        p['historical_v1_master_policy']=pk in v1_policies
        p['historical_phase32p_master_policy']=pk in phase_policies
        p['historical_source_files']=json.dumps(sorted({r['source_file'] for r in pool if r['fixed_policy']==pk}))
        for risk in risks:
            rhs=risk['effective_rhs_id'];candidates=indexed.get((pk,rhs),[])
            candidates=[r for r in candidates if r['objective_version']=='V3_on_time_count']
            status,selected=reuse_status(candidates,target_model)
            if not candidates:
                blank={k:'' for k in pool[0]}
                blank.update(source_set='NONE',fixed_policy=pk,effective_rhs_id=rhs,objective_version='V3_on_time_count',Q_exact=None,exact_certified=False)
                reuse_audit.append(dict(policy_id=p['policy_id'],scenario_id=risk['scenario_id'],target_model_instance_id=target_model,
                    **blank,reuse_status='NEW_ORACLE_REQUIRED',reason='No matching historical policy/RHS source record',status='FROZEN_NOT_AUTHORIZED'))
            for candidate in candidates:
                same=candidate['model_instance_id']==target_model
                reuse_audit.append(dict(policy_id=p['policy_id'],scenario_id=risk['scenario_id'],target_model_instance_id=target_model,
                    **candidate,reuse_status='REUSE_CERTIFIED' if same else 'COMPATIBILITY_BLOCKED',
                    reason='same declared fixed-recourse instance, objective, policy and RHS; exact source/log certified' if same else
                           'different original instance identity/construction; mathematical recourse equivalence or agreeing Q does not satisfy this strict reuse rule',status='FROZEN_NOT_AUTHORIZED'))
            cell=dict(query_id='pilot-'+sha256(canonical([target_model,pk,rhs,'V3_on_time_count']).encode()).hexdigest(),
                policy_id=p['policy_id'],fixed_policy=p['fixed_policy'],scenario_id=risk['scenario_id'],effective_rhs_id=rhs,
                model_instance_id=target_model,objective_version='V3_on_time_count',cell_status=status,
                execution_action='REUSE_EXACT_CERTIFICATE' if selected else 'NEW_EXACT_SOLVE',
                planned_new_oracle=selected is None,is_nominal=risk['scenario_id']=='NR',historical_candidate_count=len(candidates),
                Q_reused=selected['Q_exact'] if selected else None,reuse_source_file=selected['source_file'] if selected else '',
                reuse_source_pointer=selected['source_pointer'] if selected else '',reuse_log=selected['source_log'] if selected else '',
                execution_authorized=False,status='FROZEN_NOT_AUTHORIZED')
            queries.append(cell)
            if cell['is_nominal']:nominals.append(cell)
    final_status={(r['policy_id'],r['scenario_id']):r['cell_status'] for r in queries}
    for row in reuse_audit:row['final_cell_status']=final_status[row['policy_id'],row['scenario_id']]
    # Freeze a policy-excluding static catalog, using only existing Phase32P exact labels.
    historical={}
    for r in pool:
        if r['source_set']=='PHASE32P' and r['model_instance_id']==target_model:
            key=r['fixed_policy'],r['effective_rhs_id']
            if key in historical:check(historical[key]==r['Q_exact'],'Conflicting catalog history')
            historical[key]=r['Q_exact']
    static=[];risk_ids={r['effective_rhs_id'] for r in risks if r['scenario_id']!='NR'}
    for p in policies:
        pk=canonical(json.loads(p['fixed_policy']));train={(q,rhs):v for (q,rhs),v in historical.items() if q!=pk and rhs in risk_ids}
        check(train,'No non-test-policy catalog history')
        fallback=float(np.mean(list(train.values())));scores=[]
        for risk in risks:
            if risk['scenario_id']=='NR':continue
            vals=[Q for (q,rhs),Q in train.items() if rhs==risk['effective_rhs_id']]
            scores.append(dict(policy_id=p['policy_id'],scenario_id=risk['scenario_id'],effective_rhs_id=risk['effective_rhs_id'],
                predicted_Q_from_history=float(np.mean(vals)) if vals else fallback,training_policy_rhs_count=len(vals),
                fallback_used=not bool(vals),training_source='Phase32P existing exact unique policy/RHS only; exclude entire target policy',status='FROZEN_NOT_AUTHORIZED'))
        ordered=sorted(scores,key=lambda r:(r['predicted_Q_from_history'],r['effective_rhs_id']))
        for rank,row in enumerate(ordered,1):row['catalog_rank']=rank;row['recommended']=rank==1
        static.extend(ordered)
    counts=dict(policies=14,effective_rhs=7,matrix_cells=98,reuse_certified=sum(r['cell_status']=='REUSE_CERTIFIED' for r in queries),
        compatibility_blocked_reuse=sum(r['cell_status']=='COMPATIBILITY_BLOCKED' for r in queries),
        new_risk_oracles=sum(r['planned_new_oracle'] and not r['is_nominal'] for r in queries),
        new_NR_oracles=sum(r['planned_new_oracle'] and r['is_nominal'] for r in queries),
        total_new_solves=sum(r['planned_new_oracle'] for r in queries))
    check(counts['reuse_certified']+counts['total_new_solves']==98,'Unresolved pilot dispositions')
    timing={}
    for source in ('PHASE31R','PHASE32P'):
        if source=='PHASE31R':values=[float(r['solver_seconds']) for r in table(A+'/historical_exact_label_inventory.csv')]
        else:values=[float(r['runtime_seconds']) for r in phase_rows]
        timing[source]=dict(n=len(values),median=float(np.median(values)),p90=float(np.quantile(values,.9)),max=max(values))
    decisions=dict(POLICY_DESIGN='PASS',RISK_DESIGN='PASS',NOMINAL_REFERENCE_COVERAGE='NEED_ADDITIONAL_QUERIES' if counts['new_NR_oracles'] else 'PASS',
        LABEL_REUSE_COMPATIBILITY='PARTIAL' if counts['compatibility_blocked_reuse'] else 'PASS',PILOT_PROTOCOL='READY',EXECUTION_AUTHORIZED=False)
    out.mkdir(parents=True)
    for name,rows in [('frozen_policy_manifest.csv',policies),('frozen_risk_catalog.csv',risks),('historical_label_reuse_audit.csv',reuse_audit),
        ('frozen_oracle_query_manifest.csv',queries),('policy_rhs_coverage_matrix.csv',queries),('nominal_reference_audit.csv',nominals),('frozen_catalog_baseline.csv',static)]:write_csv(out/name,rows)
    schema=dict(query_identity=['protocol_id','query_id','model_instance_id','objective_version','policy_id','fixed_policy','effective_rhs_id'],
        result_fields=['attempt_id','solver_version','solver_parameters','status','SolCount','ObjVal','ObjBound','MIPGap','NodeCount','Runtime','wall_seconds','peak_RSS_bytes','model_fingerprint','source_hashes','exact_matrix_residual','integer_residual','certificate_valid','failure_reason','log_sha256','primal_sha256'],
        nullable='ObjVal/Gap/primal NULL if no incumbent; never zero-fill; every failed attempt retained')
    write_json(out/'frozen_solver_protocol.json',dict(parameters=SOLVER,result_schema=schema,
        target_builder='src/prefab_v3/plain_ccg.py:add_recourse_block; fixed integer policy, no stage-one variables, zero cost weights, max on_time',
        target_model_instance_id=target_model,expected_integer_variables=75810,
        uncertainty_set='explicit finite 7-vector catalog; no alteration of formal C&CG uncertainty set',
        memory_units='decimal GB (10^9 bytes)',process_RSS_guard_GB=6,minimum_available_RAM_GB=8,minimum_free_disk_GB=10))
    eval_text,resource,protocol=render(decisions,counts,policies,risks,timing)
    for name,text in [('pilot_evaluation_protocol.md',eval_text),('pilot_resource_estimate.md',resource),('oracle_pilot_protocol.md',protocol)]:
        (out/name).write_text(text,encoding='utf-8')
    core={p.name:digest(p) for p in out.iterdir() if p.is_file()}
    protocol_id='oracle-pilot-v11-'+sha256(canonical(core).encode()).hexdigest()
    write_json(out/'execution_authorization.json',dict(protocol_id=protocol_id,execution_authorized=False,authorized_queries=[],authorizer=None,
        authorized_at=None,reason='Protocol freeze only. No pilot runner supplied. Future execution requires a separately recorded explicit user authorization for this exact frozen protocol.'))
    audit=dict(status='FROZEN_NOT_AUTHORIZED',protocol_id=protocol_id,decisions=decisions,counts=counts,solver=SOLVER,
        protocol_core_sha256=core,source_sha256=sources,protected_sha256={str(p.relative_to(root)):h for p,h in before.items()},
        implementation_sha256=digest(Path(__file__)),Gurobi_calls=0,ML_fits=0,formal_ccg_modifications=0,existing_V1_modifications=0,
        compatibility_resolution='Blocked historical reuse is rejected, not promoted; those cells are explicitly budgeted for a new exact solve. Hence static protocol is READY, not execution-authorized.')
    write_json(out/'audit.json',audit)
    check(before=={p:digest(p) for p in before},'Protected files changed')
    write_csv(out/'sha256_manifest.csv',[dict(path=p.name,sha256=digest(p),status='FROZEN_NOT_AUTHORIZED') for p in sorted(out.iterdir()) if p.is_file()])
    return audit


def render(decisions,c,policies,risks,timing):
    evaluation='''# Pilot评价协议（冻结，未授权执行）

Pilot只诊断配置敏感性，不以Agent获胜、风险激活或出现翻转为成功条件。完整证书覆盖率是运行质量指标，不能据Q删掉风险或policy。原始policy与7RHS全矩阵保留；NR作为参考，6个风险构成推荐目录。由于风险限制只会削减资源，精确NR应不低于任何风险Q；违反时停止兼容性审查，不修补标签。Regret对全部7RHS取min与六风险min相同；若单调性核验失败，不进行该等价替换。

1. Activation：对每个risk family、severity、budget、support报告Loss=同policy NR-Q的零/正/负值及缺失数，激活率分母只含有效NR配对。报告分布、范围、max和每个原始值；28000-Q仅为服务缺口。
2. Rank：按同一六风险全目录及同severity三族子目录分别评估；policy pair严格逆序定义为Q差乘积<0，tie-to-strict/strict-to-tie单列。两侧均严格的场景对作为逆序率分母，分母0则NA；tau-b未定义为NA。保留全部真实worst ties，不按名称拆分。报告worst-set diversity、change、disjoint switch、Jaccard、族切换；主要worst margin取排序后前两个Q之差（最坏并列时为0），另报next-distinct margin为首个更大Q与最小Q之差（全同分时NA），避免混淆。逐条报告实际差，不以“显著”替代数值，不设置事后有利阈值。
3. 固定K与成本比较七种support；资本整数取整造成spend差异必须同时报告，不能等同于严格等投入因果实验。固定policy比较两个severity（同onset64/duration7）；同百分比不代表三个物理资源同损失。同配置跨两个K单列。配对重用政策，不视为独立统计试验。
4. Catalog：frozen_catalog_baseline.csv在求解前固定每个policy的推荐场景与历史分数。只用现有Phase32P、同target instance的去重(policy,RHS)Q，排除当前目标policy全部历史标签；同RHS历史均值升序，缺失RHS仅用其他政策的六风险历史总均值作为预测fallback，绝不补造Q标签。并列预测按RHS hash稳定排序；真实并列不拆。不得将本轮pilot结果用于重算该baseline。
5. Regret(x)=Q(x,推荐场景)-min_s Q(x,s)，vehicle单位；记录推荐是否属于真实最坏tie set、命中频率、regret分布/max，按policy、K/support报告。它评估静态排序错误的服务目标差，不证明实际Oracle调用数或C&CG墙钟收益。不得仅按翻转次数判定有求解价值。
6. 超时/缺失/不精确格保留状态。只有同policy六风险及NR全部认证后，才计算完整目录指标；两个policy均有相同完整目录才配对。不得通过删困难格生成完整组。局部可认证子目录只能单独描述，不作为全目录评估。没有ML拟合或模型选择。
'''
    resource='# 计算资源预算（估计，不执行）\n\n'
    resource+=f"最终{c['policies']}政策×{c['effective_rhs']}RHS={c['matrix_cells']}格；复用{c['reuse_certified']}，新增风险{c['new_risk_oracles']}、NR {c['new_NR_oracles']}，合计{c['total_new_solves']}次。COMPATIBILITY_BLOCKED复用候选不被接收，其对应格已计入NEW_EXACT_SOLVE，不是免费标签。\n\n"
    for source,t in timing.items():
        resource+=f"{source}历史n={t['n']}，solver中位数={t['median']:.3f}s、P90={t['p90']:.3f}s、max={t['max']:.3f}s；按{c['total_new_solves']}次线性估算分别为{t['median']*c['total_new_solves']/60:.2f}/{t['p90']*c['total_new_solves']/60:.2f} solver-min。\n\n"
    resource+=f"单次180秒、串行单worker、无自动retry，总solver时间上限{c['total_new_solves']*180/3600:.2f}小时；不含构建、验证、日志和调度。每cell另设60秒构建/证书监控预算，超出保留失败等待审查；阶段墙钟规划上限{c['total_new_solves']*240/3600:.2f}小时，不承诺一定完成精确认证。历史中位数只能用于预算，不能保证新冲击耗时。\n\n"
    resource+='Gurobi SoftMemLimit=3 GB、MemLimit=4 GB（十进制10^9 bytes），仅一个env/模型/worker；进程RSS外部guard为6 GB，启动前要求可用RAM≥8 GB、空闲磁盘≥10 GB。SoftMemLimit为温和退出，hard MemLimit可能抛OUT_OF_MEMORY且无法取得解，因此checkpoint须在solve之前落盘；soft检查间隙可越限，不能当进程RSS硬限制。见[Gurobi参数文档](https://docs.gurobi.com/projects/optimizer/en/current/reference/parameters.html#parameter:SoftMemLimit)与[MemLimit](https://docs.gurobi.com/projects/optimizer/en/current/reference/parameters.html#parameter:MemLimit)。内存不足暂停，不自动提高限制。\n\n'
    resource+='本机本次只读观察约31.5 GiB总RAM、14.9 GiB空闲，非资源预留；执行时须重查。日志/模型/稀疏矩阵/整数见证按每格20 MB规划约2 GB，另留≥8 GB磁盘用于临时文件。硬件不足时不得并行或切换求解器以绕过协议。没有启动Gurobi或测试license。\n'
    protocol='# Scenario Agent V1.1 Oracle Pilot Protocol Freeze\n\n'
    for key,value in decisions.items():protocol+=f'- {key}: **{value}**\n'
    protocol+='\nREADY表示静态规格、预算和所有单元格处置已明确，绝不表示获准执行。execution_authorization.json默认false；没有pilot执行程序、调度器或自动触发器。\n\n## 政策逐项定义\n\n|policy|C|T|O|budget|investment|utilization|origin|\n|---|---:|---:|---:|---|---|---:|---|\n'
    for p in policies:protocol+=f"|{p['policy_id']}|{p['x_C']}|{p['x_T']}|{p['x_O']}|{p['budget']}|{p['investment']}|{p['budget_utilization']:.6f}|{p['origin']}|\n"
    protocol+='\nK=215/644原design预算，成本(1,27/19,297/190)。C为完整10/6/4电芯kit，T/O为Pack。单support全资本、双support资本对分、三support资本三分，再逐位置向下取整，投资与可行性用Fraction精确核验。覆盖C/T/O/CT/CO/TO/CTO及两预算；C915为实际V1历史Master，T644为Phase32P受约束/消融内生政策，其余包括预设或其他历史policy。未要求代表全部原5政策，缺少其余V1点是局限，不在首轮增加接近K1073_C的样本；没有利用Q挑policy。\n\n## 风险逐项定义\n\n|scenario|family|onset|duration|severity|effective periods|RHS hash|\n|---|---|---|---|---|---|---|\n'
    for r in risks:protocol+=f"|{r['scenario_id']}|{r['risk_family']}|{r['onset']}|{r['duration']}|{r['severity']}|{r['effective_periods']}|{r['effective_rhs_id']}|\n"
    protocol+='\n完整nominal/disrupted逐键RHS及单位分资源累计损失见frozen_risk_catalog.csv。三族分别两严重度、同onset64/duration7/ABRUPT，NR为空向量；7个有效RHS无重复。L1实际受影响receipt时期可少于声明7天，不能按日历时长假定等物理冲击。所有场景来自已冻结Phase32P，资源、窗口与V3物理结构合法。pilot声明有限七向量不确定集，不声称D7属于原Gamma=2/4/6目录；不改变正式C&CG不确定集。激活/翻转是待检验结果，不是入选条件。\n\n单duration、单onset、单severity之外的两个端点和没有纯battery联合风险限制了外推；本轮是最小单族对照pilot，因此不增加联合场景。后续联合/时序扩展需独立预注册，不能在看过本轮Q后补进同一测试目录。\n\n## 三来源复用与目标实例\n\n'
    protocol+=f"480历史fixed-policy、Phase32P全部756调用（170去重）及V1 576调用均参与逐格查找。目标实例固定为Phase32P的fixed-policy add_recourse_block/on_time构建链；只有model_instance_id完全相同且objective/policy/RHS及精确证书一致才复用。复用{c['reuse_certified']}，受阻复用格{c['compatibility_blocked_reuse']}。不同模型构造/实例ID的历史结果即使Q一致也不直接复用。逐来源拒绝原因见historical_label_reuse_audit.csv。\n\n"
    protocol+='COMPATIBILITY_BLOCKED指旧标签复用受阻；这些格的最终执行处置已冻结为NEW_EXACT_SOLVE，旧Q不进入pilot结果。故不留待执行时临时降低标准，也不因复用疑问改变数学模型。原有三套数据及其诊断ID均不改名、不重写。每政策NR单独审计，没有NR证书的损失保持NULL。\n\n## 精确执行与证书协议（仅为未来规范）\n\n'
    protocol+=json.dumps(SOLVER,indent=2)+'\n\n'
    protocol+='版本固定13.0.1（只读安装元数据，不启动license）；新版本须重新审查。固定policy作为数值输入，不重优化x；预期75810 general integer变量、单个完整recourse模型。构建后记录LP/MPS、变量/行/非零数、bounds和参数、代码/网络/固定库存/到货/实际RHS指纹；与冻结source链不符即停。模型逻辑仍为Phase32P，不能改成聚合流、LP、前缀递推或代理目标。\n\n证书要求：status=OPTIMAL，存在incumbent，ObjVal=ObjBound、MIPGap=0，原始bound差记录不得掩盖；整数向量在1e-7内可恢复整数且满足变量bounds，按保存的整数系数/rhs对全部约束逐行精确验证，exact_matrix_residual=0，整数on_time与Q完全一致。须同时保存原始浮点残差；没有完整整数见证不得仅凭日志“optimal”接收。历史复用沿用原已认证证书并记录来源链，不伪造新的solver结果或runtime。\n\n超时、MEM_LIMIT、OUT_OF_MEMORY、INFEASIBLE、数值异常、进程异常和无incumbent均保留attempt记录；未认证Q不作为精确标签或Catalog更新数据，不静默删除困难格。不得放松gap/tolerance追求通过。每新格首次仅一次180秒尝试，无自动retry；进一步尝试必须另行审查预算。\n\ncheckpoint：solve前原子保存query intent（protocol/query/model/policy/RHS/source hashes）与attempt UUID，solve后以temp+fsync+atomic replace写结果，append-only attempts ledger；保留solver log、matrix、完整整数primal及SHA。错误退出即使没有解也写状态与错误。\n\nresume：每次启动/worker领取任务前重验独立授权记录、冻结协议/源文件哈希和query清单；只跳过身份及全部证书/文件哈希均有效的已完成格。partial/失败格保持pending，不自动以旧incumbent接续或覆盖attempt；任何重试需明确授权新的attempt预算。还应重查版本、可用RAM和磁盘。授权必须是未来独立的显式用户批准记录，不能自行把本目录false改为true。\n\nresult字段及NULL规则见frozen_solver_protocol.json。未来新Oracle数、NR数及预算见pilot_resource_estimate.md。所有结果仍为诊断，训练NO_GO_PENDING_PROTOCOL，不把翻转或静态regret当成ML/C&CG提速证据。\n'
    resource=resource.replace('/en/current/','/en/13.0/')
    return evaluation,resource,protocol


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[3]);args=parser.parse_args()
    result=run(args.root);print(json.dumps(dict(decisions=result['decisions'],counts=result['counts']),indent=2))
