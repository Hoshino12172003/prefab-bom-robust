"""Independent 60-call scope: fixed PRE, explicit U1 and resource diagnostics."""
import csv,gzip,json,shutil,sys,time,traceback,threading,subprocess
from pathlib import Path
from dataclasses import asdict
from fractions import Fraction as F
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from prefab_b0_efficiency.timing import Timers
from prefab_b0_mechanism.case_adapter import identity,load_automotive_case
from prefab_b0_mechanism.execution import runner,controller
from prefab_b0_mechanism.execution.storage import digest,atomic_json
from prefab_b0_mechanism.execution.task_model import task_inputs
from prefab_b0_parametric.preparation import replay,jit_plan,cost_ledger
from prefab_b0_parametric.schema import Policy
from prefab_b0_risk_exposure.builder import build
from prefab_b0_risk_exposure.certification import certify_witness as diagnostic_certificate
from prefab_b0_mechanism.execution.certification import certify_witness as original_certificate
BASE=ROOT/'docs/phase22_b0_automotive_execution';B2=ROOT/'docs/phase22_b0_mechanism_pilot_batch2';B1=ROOT/'docs/phase22_b0_mechanism_pilot_batch1';OLD=ROOT/'docs/phase22_b0_automotive_anchor_validation'
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(n,v):atomic_json(OUT/n,v)
def table(n,data):
    with (OUT/n).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in data for k in r)));w.writeheader();w.writerows(data)
def result(run,tid):
    e=load(Path(run)/(tid+'.checkpoint.json'));p=e['payload'];assert e['sha256']==identity(p) and p['status']=='CERTIFIED'
    for path,h in p['artifact_sha256'].items():assert digest(path)==h
    return load(p['result_file'])
def main():
    assert not (OUT/'run_identity.json').exists(),'No implicit repeat or recovery of existing attempt'
    dump('risk_exposure_authorization.json',dict(execution_authorized=False,scope='RISK_EXPOSURE_DIAGNOSTIC_ONLY',maximum_total_optimizer_calls=60))
    start=time.perf_counter();cfg=load(BASE/'automotive_execution_config.json')
    # Independent complete input/output hash gate, including completed Batch 2.
    for directory in (B1,):
        for row in csv.DictReader((directory/'sha256_manifest.csv').open(encoding='utf-8-sig')):assert digest(ROOT/row['path'])==row['sha256']
    batch2=load(B2/'execution_evidence.json');assert batch2['error'] is None and batch2['calls']==36 and len(batch2['results'])==4
    table('protected_batch2_execution_sha256.csv',[dict(path=str(p),sha256=digest(p)) for p in sorted(B2.rglob('*')) if p.is_file()])
    for row in csv.DictReader((B1/'protected_input_sha256.csv').open(encoding='utf-8-sig')):assert digest(row['path'])==row['sha256']
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()=='02143f46cab6e6a173a0f495e21b20d21311096f'
    test=subprocess.run([sys.executable,'-B','-m','pytest','-p','no:cacheprovider','-q','tests/test_b0_risk_exposure.py'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace');(OUT/'diagnostic_tests.txt').write_text(test.stdout+test.stderr,encoding='utf-8');assert test.returncode==0
    case=load_automotive_case(ROOT,ROOT.parent/'2020_dataset_OfAutomotiveProductionNetwork.xlsb')
    import psutil
    runner.check_resources(cfg,psutil.virtual_memory().available,shutil.disk_usage(ROOT).free)
    oldrun=Path(load(OLD/'run_identity.json')['run_root']);b1run=Path(load(B1/'run_identity.json')['runroot']);b2run=Path(load(B2/'run_identity.json')['runroot'])
    parents=dict(Cell=result(b2run,'OPT_026'),T1=result(b2run,'OPT_027'),OEM=result(b2run,'OPT_028'),Full=result(oldrun,'OPT_014'),Mixed=result(b1run,'OPT_020'),No_buffer=result(oldrun,'OPT_025'))
    frozen=load(ROOT/'docs/phase22_b0_mechanism_pilot/frozen_pilot_task_specifications.json');byid={t['task_id']:t for t in frozen}
    sources={k:v['fixed_preparation_source'] for k,v in parents.items()};sources_cfg={k:byid[v['task_id']]['config'] for k,v in parents.items()}
    # Zero battery input cut plus transformed, exactly checked old NR witness.
    from prefab_b0_parametric.backend.mapping import compile_model,check_primal
    zero_archive=Path(parents['No_buffer']['artifact_directory'])
    with gzip.open(zero_archive/'secondary_cost.raw.json.gz','rt',encoding='utf-8') as f:zero_raw=json.load(f)
    with gzip.open(zero_archive/'variable_aliases.json.gz','rt',encoding='utf-8') as f:zero_alias=json.load(f)['columns']
    zero_values={k:round(zero_raw['snapshot']['values'][a]) for k,a in zero_alias.items() if not k.startswith('post|') or k.startswith('post|NR|')}
    analytic=[]
    for tag,v in [('NR',dict(kind='NR')),('FULL_production',dict(kind='OUTAGE',layer='production',duration=14,severity='1')),('FULL_transport',dict(kind='OUTAGE',layer='transport',duration=14,severity='1')),('U0_L2',dict(kind='U0',risk_id='L2_S3_LONG_GRADUAL')),('U0_L3',dict(kind='U0',risk_id='L3_S3_LONG_GRADUAL'))]:
        t=dict(task_id='No_buffer__'+tag,model='P1_FIXED_ALL_PRE',config=sources_cfg['No_buffer'],scenario_ids=['NR'],variant=v)
        m,c,_=build(case,t,sources['No_buffer']);compiled=compile_model(m);name=c['profiles'][0]['name'];z={k.replace('post|NR|','post|'+name+'|'):q for k,q in zero_values.items()};a={solver:z[original] for original,solver in compiled['aliases'].items()};primal,_=check_primal(compiled,a);phys=original_certificate(c,primal)
        assert phys['epigraph']==phys['worst_feasible_service']==0 and all(sources['No_buffer']['preparation_values']['x_'+s]==0 for s in ('C','T','O'))
        assert not any(q and key[1] in ('BEV','componment_battery1','componment_battery2','componment_battery3') for key,q in c['network']['initial'])
        analytic.append(dict(task_id=t['task_id'],Q_exact=0,certificate='EXACT_ZERO_BATTERY_MATERIAL_CUT_PLUS_EXACT_PRIMAL',physical_certificate=phys,solver_calls=0,source_raw_sha256=digest(zero_archive/'secondary_cost.raw.json.gz'),scope='NOT_A_NEW_NATIVE_OPTIMAL_RESULT'))
    dump('analytic_zero_buffer_certificates.json',analytic);del zero_raw,zero_alias,zero_values,m,c,compiled
    # Common 159 complete kits is derived before risk solves from the public
    # feasibility intersection: min(S,C,F,floor(B/(1+alpha+beta))).
    common=min(215,int(F(215)/(1+F(1,4)+F(1,10))))
    assert common==159 and sources['OEM']['preparation_values']['x_O']==common
    designed=[]
    for label,pol in [('Equal_Cell',Policy(common,0,0)),('Equal_T1',Policy(0,common,0))]:
        config=dict(sources_cfg['Full']);temp=dict(byid['OPT_014'],model='P1_FIXED_ALL_PRE',scenario_ids=['NR'],config=config)
        pre,costs,_,_,_=task_inputs(case,temp);plan=jit_plan(pol);prepared=replay(pre,plan);ledger=cost_ledger(costs,'P1',prepared);assert ledger['total']<=pre.budget
        assignment={k:0 for k in sources['Full']['preparation_values']};assignment.update(x_C=pol.C,x_T=pol.T,x_O=pol.O)
        for kind,mapping in zip(('u','p','f'),plan.mappings()):
            for t,q in mapping.items():assignment[f'pre|{kind}|{t}']=q
        for t,row in prepared.states.items():
            for state,q in row.items():assignment[f'pre|{state}|{t}']=q
            for item,b in zip(('componment_battery1','componment_battery2','componment_battery3'),(10,6,4)):assignment[f'pre_component|{item}|{t}']=b*row['C']
        for state,q in prepared.exposure.items():assignment['H_'+state]=q
        assert set(assignment)==set(sources['Full']['preparation_values'])
        sources[label]=dict(task_id='DESIGNED_'+label,preparation_values=assignment,selection='PREDECLARED_EQUAL_MATERIAL_CANONICAL_JIT',preparation_feasibility='EXACT_REPLAY_THEN_INDEPENDENT_FULL_WITNESS_ON_SOLVE',exact_cost=str(ledger['total']))
        sources_cfg[label]=config;designed.append(dict(policy=label,terminal=[pol.C,pol.T,pol.O],N=common,cost=str(ledger['total']),feasibility='EXACT_REPLAY_AND_BUDGET_CHECK;FULL_INDEPENDENT_ON_SOLVE'))
    dump('frozen_policy_sources.json',sources);dump('equal_material_preparation_certificates.json',designed)
    policyrows=[dict(policy_id=k,source_task=s['task_id'],policy_hash=identity(s),budget=sources_cfg[k]['B'],W=sources_cfg[k]['W'],production_quota=sources_cfg[k]['C'],transport_quota=sources_cfg[k]['F'],terminal_state=[s['preparation_values']['x_'+x] for x in ('C','T','O')],scope='EQUAL_MATERIAL_DESIGNED' if k.startswith('Equal_') else 'CERTIFIED_HISTORICAL_FULL_PRE') for k,s in sources.items()];table('fixed_policy_manifest.csv',policyrows)
    tasks=[]
    def add(policy,tag,v,priority,condition=None):
        tid=policy+'__'+tag
        t=dict(task_id=tid,kind='FIXED_PREPARATION_EVALUATION',model='P1_FIXED_ALL_PRE',config=sources_cfg[policy],scenario_ids=['NR'],first_stage_source=sources[policy]['task_id']+'::fixed_preparation',maximum_optimizer_calls=1,number_of_scenarios=1,lexicographic_calls=0,R0_range_calls=0,R1_range_calls=0,R1_aggregate_range_calls=0,variant=v,policy=policy,priority=priority,condition=condition)
        tasks.append(t)
    for policy in ('Cell','T1','OEM','Full','Mixed'):
        add(policy,'NR',dict(kind='NR'),1)
        for layer in ('production','transport'):add(policy,'FULL_'+layer,dict(kind='OUTAGE',layer=layer,duration=14,severity='1'),1)
    for policy in ('Cell','T1','OEM','Full','Mixed'):
        for layer,family in [('production','L2'),('transport','L3')]:add(policy,'U0_'+family,dict(kind='U0',layer=layer,risk_id=family+'_S3_LONG_GRADUAL'),2)
    addition=case.network.demand_weight-sources['Cell']['preparation_values']['x_C']
    for label,v in [('R1',dict(kind='RELAX',addition=addition)),('R2',dict(kind='RELAX',relax=['production'])),('R3',dict(kind='RELAX',relax=['transport'])),('R4',dict(kind='RELAX',addition=addition,relax=['production','transport'])),('R1_L2',dict(kind='RELAX_U0',addition=addition,risk_id='L2_S3_LONG_GRADUAL')),('R1_L3',dict(kind='RELAX_U0',addition=addition,risk_id='L3_S3_LONG_GRADUAL'))]:add('Cell',label,v,3)
    for policy,layer in [('Cell','production'),('T1','transport')]:
        condition=policy+'__FULL_'+layer
        for sev in ('1/2','3/4','7/8','15/16','31/32'):add(policy,'SEV_'+sev.replace('/','_'),dict(kind='SEVERITY',layer=layer,severity=sev,duration=14),4,condition)
        for duration in (1,4,7,10,13):add(policy,'DUR_'+str(duration),dict(kind='DURATION',layer=layer,severity='1',duration=duration),4,condition)
    for policy in ('Equal_Cell','Equal_T1'):
        add(policy,'NR',dict(kind='NR'),5)
        for layer in ('production','transport'):add(policy,'FULL_'+layer,dict(kind='OUTAGE',layer=layer,duration=14,severity='1'),5)
    assert len(tasks)==57 # Full NR is historical reuse: at most 56 new calls.
    table('supplemental_task_manifest.csv',[dict(task_id=t['task_id'],policy=t['policy'],priority=t['priority'],variant=json.dumps(t['variant']),condition=t['condition'],maximum_calls=0 if t['task_id']=='Full__NR' else 1,task_sha256=identity(t)) for t in tasks]);dump('frozen_diagnostic_tasks.json',tasks)
    text='''# 风险暴露协议冻结

独立60次上限；57个任务，Full NR严格复用已认证同完整PRE的EVAL_166，最多56次新增。No-buffer五类评价由零电池物料割上界0及既有0可行见证给出，不额外求解；不是伪造新的Gurobi结果。

优先顺序：匹配NR/全履约窗口L2和L3完全中断；原U0 S3_LONG_GRADUAL成对恢复；Cell固定政策R1/R2/R3/R4及R1下L2/L3；只有对应完全中断比NR服务严格下降，才运行Cell-L2和T1-L3的严重度及持续期格点；最后同物料量Cell/T1/OEM公共159完整套件比较。OEM沿用原认证159套政策及前序NR/完全中断，不重复解。所有设计在专项首个求解前冻结。

严重度1/2,3/4,7/8,15/16,31/32，固定全14期无恢复；0和1由NR/全中断端点提供。持续期1,4,7,10,13，固定从61开始、完全中断后骤然恢复；14由完全中断复用。仅报告格点/区间，不声称连续精确边界。所有容量依原整数流域和有理RHS，等价有效整数上界为floor(capacity*factor)。若完全中断无损失，跳过同一嵌套族更轻搜索。

资源松弛独立DIAGNOSTIC_RESOURCE_RELAXATION_ONLY：R1仅在tau时增加(3003-x_C)完整10/6/4组件，其他第一阶段、成本不变；不是免费可实施准备政策。R2/R3仅将指定总弧容量提升至max(原值,3003)，保留产品/组容量、库存界及其他资源。R4联合三项，有限3003界来自总订单量。全部差异逐任务归档；RSP-C普通库存禁止仍适用于U0/U1。只对R1/R4派生实现放行精确白名单组件初始量，独立证书其余物料、时间、库存、追索和费用方程逐行保持；AST回归及原NR见证回放见tests。

正常企业可交付服务仍UNKNOWN；当前RSP-C服务为有限缓冲专项。模型期对应日数NULL，U1不作事件定量校准。环境探针仅Env，不optimize，归属本专项计数0；与Batch2不借用额度。二维额外网格仅设计，不运行；不填满额度。结束撤销授权，Batch3及U2均不实施。
'''
    (OUT/'risk_exposure_protocol.md').write_text(text,encoding='utf-8')
    run=ROOT/'experiments/b0_risk_exposure_runs'/time.strftime('%Y%m%d_%H%M%S');run.mkdir(parents=True,exist_ok=False);stage=Path('D:/b0_risk_logs')/run.name;stage.mkdir(parents=True,exist_ok=False)
    cfg['anchor_order']=[t['task_id'] for t in tasks];cfg['anchor_maximum_optimizer_calls']=60
    contexts={};diffs=[]
    for t in tasks:
        m,c,d=build(case,t,sources[t['policy']]);contexts[t['task_id']]=identity({k:v for k,v in c.items() if k not in ('fixed_source_sha256','fixed_policy','fixed_preparation_exposure')});diffs.append(dict(task_id=t['task_id'],**d));del m,c
    cfg['context_sha256_by_task']=contexts;dump('diagnostic_model_differences.json',diffs);dump('diagnostic_execution_config.json',cfg)
    code={str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__),*sorted((ROOT/'src/prefab_b0_risk_exposure').glob('*.py')),ROOT/'src/prefab_b0_efficiency/timing.py']}
    dump('run_identity.json',dict(runroot=str(run),stage_root=str(stage),engineering_code=code))
    import gurobipy as gp
    assert list(gp.gurobi.version())==cfg['required_solver_version']
    with gp.Env(empty=True) as env:env.setParam('LogFile',str(stage/'license.log'));env.setParam('LogToConsole',0);env.start()
    shutil.copyfile(stage/'license.log',run/'license.log');assert digest(stage/'license.log')==digest(run/'license.log');(stage/'license.log').unlink()
    parent=dict(execution_authorized=True,scope='RISK_EXPOSURE_DIAGNOSTIC_ONLY',maximum_total_optimizer_calls=60,authorization_source='USER_ATTACHMENT_9bfc933d-2305-4363-864c-3db54df33c40',configuration_sha256=identity(cfg),source_code_sha256=runner.source_code_identity(ROOT),task_sha256={t['task_id']:identity(t) for t in tasks},engineering_code=code)
    dump('risk_exposure_authorization.json',parent)
    timer=Timers(60);results={};skipped=[];error=None;events=[];peak=0;minimum=psutil.virtual_memory().available;stop=threading.Event();samples=[]
    def monitor():
        process=psutil.Process()
        while not stop.wait(.1):samples.append(dict(task=timer.task,RSS=process.memory_info().rss,available=psutil.virtual_memory().available,wall=time.perf_counter()-start))
    thread=threading.Thread(target=monitor,daemon=True);thread.start()
    def dispatch(context,*a,**k):return (diagnostic_certificate if context.get('diagnostic_initial_addition') is not None else original_certificate)(context,*a,**k)
    try:
        with patch.object(controller,'certify_witness',dispatch),timer.installed():
            for t in tasks:
                tid=t['task_id'];timer.task=tid
                if t['condition'] and results[t['condition']]['service_scaled']>=results[t['policy']+'__NR']['service_scaled']:
                    skipped.append(dict(task_id=tid,status='NOT_EXECUTED_NO_ENDPOINT_LOSS'));continue
                if tid=='Full__NR':
                    results[tid]=result(oldrun,'EVAL_166');assert results[tid]['service_scaled']==172
                    with gzip.open(Path(results[tid]['artifact_directory'])/'context.json.gz','rt',encoding='utf-8') as f:oldcontext=json.load(f)
                    assert oldcontext['fixed_source_sha256']==identity(sources['Full'])
                    continue
                assert load(OUT/'risk_exposure_authorization.json')['execution_authorized'] is True
                assert all(digest(ROOT/p)==h for p,h in code.items())
                runner.check_resources(cfg,psutil.virtual_memory().available,shutil.disk_usage(run).free)
                begin=time.perf_counter();m,c,d=build(case,t,sources[t['policy']]);events.append(dict(task=tid,phase='model_build',seconds=time.perf_counter()-begin))
                grant=dict(parent,network_identity=c['network_identity'],risk_catalog_sha256=c['risk_catalog_sha256'])
                begin=time.perf_counter();r=runner.execute_authorized(m,c,t,cfg,grant,run,stage,ROOT);events.append(dict(task=tid,phase='task_inclusive',seconds=time.perf_counter()-begin));assert r['certified'];results[tid]=r
                if t['variant']['kind'] in ('OUTAGE','SEVERITY','DURATION','U0'):
                    assert r['service_scaled']<=results[t['policy']+'__NR']['service_scaled'],'risk nesting anomaly'
                if t['variant']['kind']=='RELAX':assert r['service_scaled']>=results['Cell__NR']['service_scaled'],'relaxation anomaly'
                dump('live_progress.json',dict(completed=list(results),calls=timer.calls,last_task=tid));print(tid,r['service_scaled'],'calls',timer.calls,flush=True)
                del m,c,r
    except BaseException as exc:error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
    finally:
        stop.set();thread.join();parent.update(execution_authorized=False,closed_reason='COMPLETED_OR_STOPPED');dump('risk_exposure_authorization.json',parent)
        dump('execution_evidence.json',dict(results=results,skipped=skipped,error=error,calls=timer.calls,wall_seconds=time.perf_counter()-start,runroot=str(run),stage_root=str(stage),samples=samples));table('runtime_phase_events.csv',events+timer.records)
    if error:raise RuntimeError(error)
if __name__=='__main__':main()
