"""Read-only baseline audit and immutable 54-call design; no solver import."""
import csv,json,sys,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from prefab_b0_mechanism.case_adapter import load_automotive_case,identity
from prefab_b0_mechanism.execution.storage import digest,atomic_json
from prefab_b0_operating_regime.design import tasks_and_policies,preparation_source,build
from prefab_v25.source import compile_network,load_tables
from prefab_v25.data import CELL,PACK,PROD
A=ROOT/'docs/phase22_b0_operating_regime_pilot'


def table(path,data,fields=None):
    fields=fields or list(dict.fromkeys(k for row in data for k in row))
    with path.open('w',encoding='utf-8-sig',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=fields);w.writeheader();w.writerows(data)


def main():
    assert not (A/'frozen_tasks.json').exists(),'Existing scope: do not reset/repeat'
    for name in ('phase22_b0_operating_regime_pilot','phase22_b0_structural_properties','phase22_b0_parametric_research_strategy','phase22_b0_research_route_review'):
        (ROOT/'docs'/name).mkdir(exist_ok=True)
    atomic_json(A/'scoped_solver_authorization.json',dict(execution_authorized=False,scope='OPERATING_REGIME_AND_BUDGET_COVERAGE_PILOT_ONLY',maximum_total_optimizer_calls=60))
    prior=ROOT/'docs/phase22_b0_integrated_mechanism_review'
    check=subprocess.run([sys.executable,'-B',str(prior/'verify_delivery.py')],cwd=ROOT,capture_output=True,text=True,encoding='utf-8');(A/'historical_delivery_verification.txt').write_text(check.stdout+check.stderr,encoding='utf-8');assert check.returncode==0
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()=='02143f46cab6e6a173a0f495e21b20d21311096f'
    protected={}
    for file in (ROOT/'docs/phase22_b0_mechanism_pilot_batch2/protected_input_sha256.csv',ROOT/'docs/phase22_b0_risk_exposure_pilot/protected_batch2_execution_sha256.csv',prior/'sha256_manifest.csv'):
        for row in csv.DictReader(file.open(encoding='utf-8-sig')):
            p=Path(row['path']);p=p if p.is_absolute() else ROOT/p
            assert digest(p)==row['sha256'],str(p);protected[str(p)]=row['sha256']
        protected[str(file)]=digest(file)
    table(A/'protected_input_sha256.csv',[dict(path=p,sha256=h) for p,h in sorted(protected.items())])
    tests=['tests/test_b0_efficiency.py','tests/test_b0_parametric.py','tests/test_b0_backend.py','tests/test_b0_mechanism_adapter.py','tests/test_b0_automotive_execution.py','tests/test_b0_risk_exposure.py','tests/test_b0_operating_regime.py']
    check=subprocess.run([sys.executable,'-B','-m','pytest','-p','no:cacheprovider','-q',*tests],cwd=ROOT,capture_output=True,text=True,encoding='utf-8');(A/'preflight_test_results.txt').write_text(check.stdout+check.stderr,encoding='utf-8');assert check.returncode==0,check.stdout+check.stderr
    case=load_automotive_case(ROOT,ROOT.parent/'2020_dataset_OfAutomotiveProductionNetwork.xlsb')
    raw,rawaudit=compile_network(load_tables(ROOT.parent/'2020_dataset_OfAutomotiveProductionNetwork.xlsb'))
    atomic_json(A/'case_facts.json',case.facts)
    battery={*CELL,PACK};ledger=[]
    for (node,item),q in raw.initial.items():
        if item in battery:ledger.append(dict(category='NORMAL_INITIAL_INVENTORY',source='XLSB initial_inventories',node=node,item=item,source_quantity=q,D0_quantity=0,dispatch=60,arrival=60,unit='component' if item in CELL else 'Pack',rule='EXCLUDED_BY_FROZEN_RSP_C_PROTOCOL;NOT_MISSING_SOURCE_DATA'))
    leads={a.key:a.lead for a in raw.arcs}
    for i,j,item,t,q in raw.historical:
        if item in battery:ledger.append(dict(category='HISTORICAL_PIPELINE',source='XLSB initial_flows',node=j,origin=i,item=item,source_quantity=q,D0_quantity=0,dispatch=t,arrival=t+leads[i,j],unit='component' if item in CELL else 'Pack',rule='EXCLUDED_BY_FROZEN_RSP_C_PROTOCOL'))
    for node,item in raw.external:
        if item in battery:ledger.append(dict(category='NORMAL_SUPPLY',source='XLSB nodes_inflow',node=node,item=item,source_quantity=None,D0_quantity=0,unit='component',rule='ELIGIBILITY_ONLY_NOT_QUANTITY;D0_EXCLUDED;20_PERIOD_TRANSIT_ARRIVES_AFTER_WINDOW'))
    table(A/'normal_supply_source_audit.csv',ledger)
    table(A/'normal_vs_protective_material_ledger.csv',ledger+[dict(category='PROTECTIVE_BUFFER',source='B0 PRE equations',node=PROD,item='complete10/6/4kit',source_quantity=None,D0_quantity=215,unit='kit quota,not ordinary supply',rule='n<=S;purchase once;L1 only affects xC cumulative release'),dict(category='DIAGNOSTIC_SUPPLY_RELAXATION',source='prior Cell__R1 contexts',node=PROD,item='complete10/6/4kit',source_quantity=2791,D0_quantity=0,arrival=60,unit='kit',rule='DIAG_ONLY;initial credit;not charged;not subject to xC release')])
    atomic_json(A/'normal_operating_regime_classification.json',dict(primary='REGIME_B',secondary='REGIME_C',normal_battery_credit_in_D0=0,nonbattery_background_retained=True,no_buffer_NR=0,no_buffer_NR_certificate='../phase22_b0_risk_exposure_pilot/analytic_zero_buffer_certificates.json',original_model_mapping_error_found=False,scope='Protective battery coverage subsystem;raw workbook has positive stock/pipeline deliberately excluded;not REGIME_A enterprise operations'))
    template=next(t for t in json.loads((ROOT/'docs/phase22_b0_mechanism_pilot/frozen_pilot_task_specifications.json').read_text(encoding='utf-8')) if t['task_id']=='OPT_014')
    tasks,definitions=tasks_and_policies(template,case.network.demand_weight)
    sources={k:preparation_source(case,template,k,v) for k,v in definitions.items()}
    contexts={}
    for task in tasks:
        source=sources.get(task['first_stage_source'].split('::')[0]) if task['first_stage_source'] else None
        model,context=build(case,task,source)
        contexts[task['task_id']]=identity({k:v for k,v in context.items() if k not in ('fixed_source_sha256','fixed_policy','fixed_preparation_exposure')})
        del model,context
    atomic_json(A/'frozen_tasks.json',tasks);atomic_json(A/'frozen_policy_sources.json',sources);atomic_json(A/'frozen_design.json',definitions)
    config=json.loads((ROOT/'docs/phase22_b0_automotive_execution/automotive_execution_config.json').read_text(encoding='utf-8'))
    config.update(anchor_order=[t['task_id'] for t in tasks],anchor_maximum_optimizer_calls=60,context_sha256_by_task=contexts)
    atomic_json(A/'execution_config.json',config)
    table(A/'operating_regime_task_manifest.csv',[dict(task_id=t['task_id'],environment=t['environment_id'],priority=t['priority'],kind=t['kind'],config=json.dumps(t['config']),scenario_ids=json.dumps(t['scenario_ids']),maximum_calls=t['maximum_optimizer_calls'],task_sha256=identity(t),selection='PREDECLARED;NO_RESULT_DEPENDENT_RESELECTION') for t in tasks])
    protocol='''# 本轮限定执行协议（求解前冻结）

授权来源：用户附件427ad86b-607b-4143-b750-be82ff209d76；与历史56/60额度独立。硬上限60，预注册21任务54次，剩余6次不预注册填充任务、不自动使用。优先3个C108单状态ALL55各12次，原认证执行器两层词典序+终端/总量范围；随后6个规范JIT固定政策各NR/L2/L3一次，共18次。L2/L3沿用S3_LONG_GRADUAL，不调整风险。不得改变中途参数、加密阈值或启动Batch3。

DB：原S=C=F=215，三政策均215套，预算分别215、268.75、290.25，来源为各纯状态形成215套的精确边界费用；不是同预算最优政策比较。DR仅扩生产/运输而保持S/B不变时不能放宽N<=215的物料界，故静态分析不重复求解。

DB_DR_COMMON_DEMAND_ENVELOPE：S=C=F=3003，完整组件上限(30030,18018,12012)，共同预算B=(27/20)*3003=4054.05，W22；三状态数量均3003，规范JIT。该数量来自完整案例需求上限，不来自2378或风险激活结果。专门分配的保护准备资源，不是企业剩余能力；普通供给仍RSP-C零。所有获取、加工、运输成本照计。预注册三状态即最少同量/共同预算上限的风险防护对照；它们是可行政策，不宣称各自为该环境鲁棒最优。

所有固定政策先精确replay+预算核验，继而每次调用用原独立矩阵和物料/时间/成本认证；固定所有PRE列，不根据目标风险重选时间轨迹。DO只输出独立设计：本轮无需添加未经普通库存语义认证的新追索实现；不是为了激活而松弛供给。U_PARAM/U2不执行。

原生TimeLimit30、Threads1、Seed0、SoftMemLimit1GB、MemLimit2GB及全部数值容差继承。进程树内存另测；不作总进程绝对内存保证。实时RAM>=8GiB、磁盘>=2GiB。单worker；每次提交原子checkpoint；SDK日志关闭后哈希相等归档并删除暂存。非精确或身份/系统异常立即停止，不擅改参数；用户中断后不自动恢复。模型映射确切错误即停止优化。本轮不正式发表实证结论，不解锁正式实验授权。
'''
    (A/'operating_regime_protocol.md').write_text(protocol,encoding='utf-8')
    atomic_json(A/'freeze_receipt.json',dict(planned_tasks=21,planned_new_calls=54,hard_cap=60,contexts=contexts,config_sha256=identity(config),policy_sources_sha256=identity(sources),freeze_time=time.strftime('%Y-%m-%d %H:%M:%S'),baseline_verified=True,original_mapping_issue=False,source_case_D=3003,source_case_units_days=None))
    print('FROZEN:21 tasks,54 planned calls,60 hard cap;no optimize called')


if __name__=='__main__':main()
