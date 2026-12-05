"""Independent, solver-free review. Creates new review artifacts and refuses overwrite."""
import argparse,importlib.metadata,json,os,shutil,subprocess,sys,tempfile
from datetime import datetime,timezone
from pathlib import Path
import psutil
from .contract import Context,PROTOCOL,REVIEW,atomic,canonical,runtime_binding
from ..diagnostics.intervention_aligned import check,digest,read,write_csv


def commands(root,protocol_id):
    launch=f"& '{sys.executable}' '{root / 'scripts/run_scenario_agent_oracle_pilot.py'}'"
    return f'''# Oracle pilot 本地执行命令（尚未授权）

以下命令在Windows PowerShell执行。入口已在临时状态目录中测试；`authorize`正向测试仅作用于临时mock目录，真实目录没有授权或求解。`run`/`resume`的真实求解分支本阶段未执行。默认读取本仓库冻结协议，默认输出到`{root / 'experiments/scenario_agent_v1/oracle_pilot_v11'}`。

1. 无求解器计划复核：
```powershell
{launch} dry-run
```
2. **仅在用户后续明确批准91次求解及冻结预算后**，显式授权（不会同时启动）：
```powershell
{launch} authorize --confirm-protocol '{protocol_id}'
```
3. 正式执行（单worker顺序；当前未授权会以退出码2拒绝）：
```powershell
{launch} run
```
4. 查看状态（可在另一PowerShell窗口执行）：
```powershell
{launch} status
```
5. Ctrl+C中断后恢复：
```powershell
{launch} resume
```
恢复只处理从未尝试的格、提升已有完整认证的孤立结果；不会自动重试失败/中断attempt，不会覆盖旧attempt。若需要重试，须先另行确认预算并明确追加授权：
```powershell
{launch} authorize --confirm-protocol '{protocol_id}' --allow-retry-failed
{launch} resume
```
6. 结束后完整性审计（退出码0=全98格认证且NR单调性通过；3=未完整或单调性失败，2=身份/文件损坏）：
```powershell
{launch} integrity
```
7. 撤销授权（追加独立false记录，不改冻结文件）：
```powershell
{launch} revoke
```
授权与撤销记录在独立执行目录中追加保存，`authorization_current.json`是原子指针。原协议`execution_authorization.json`永远保持false。所有入口重新检查冻结源文件和SHA；runner、测试或已签审查文件变更后拒绝沿用旧验收和授权。不得手改checkpoint或删除失败记录。

可复现无求解器测试：
```powershell
$pilotTestRoot = Join-Path ([System.IO.Path]::GetTempPath()) ('oracle-preflight-' + [guid]::NewGuid().ToString('N'))
& '{sys.executable}' -m pytest '{root / 'tests/test_oracle_pilot_preflight.py'}' -q --basetemp $pilotTestRoot
```
默认pytest临时根在此机器存在访问限制，故使用新建唯一临时路径。无须更改PowerShell执行策略。Python依赖见`{root / 'requirements_oracle_pilot.txt'}`。
'''


def run(root):
    root=Path(root).resolve();out=root/REVIEW
    check(not out.exists(),'Refuse overwrite of independent preflight review')
    check('gurobipy' not in sys.modules and 'sklearn' not in sys.modules,'Solver/ML already imported')
    protected={p for folder in ('experiments/scenario_agent_v1/data','experiments/scenario_agent_v1/training/v1','docs/scenario_agent_v1','src/prefab_v3','src/prefab_v25') for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    before={p:digest(p) for p in protected}
    ctx=Context(root)
    check(not ctx.state.exists(),'Unexpected existing pilot state: review it before generating an initial preflight')
    versions={name:importlib.metadata.version(name) for name in ('gurobipy','numpy','scipy','psutil','pytest')}
    resource=dict(installed_versions=versions,python=sys.version,python_executable=sys.executable,
                  available_RAM_bytes=psutil.virtual_memory().available,free_disk_bytes=shutil.disk_usage(root).free,
                  solver_TimeLimit_seconds=180,solver_SoftMemLimit_decimal_GB=3,solver_MemLimit_decimal_GB=4,
                  process_RSS_guard_decimal_GB=6,concurrent_workers=1,automatic_retries=0,
                  available_RAM_minimum_decimal_GB=8,free_disk_minimum_decimal_GB=10,
                  non_solver_wall_budget_seconds=60,total_attempt_wall_limit_seconds=240)
    resource_ok=versions['gurobipy']=='13.0.1' and resource['available_RAM_bytes']>=8e9 and resource['free_disk_bytes']>=10e9
    with tempfile.TemporaryDirectory(prefix='oracle-preflight-review-') as temp:
        testcmd=[sys.executable,'-m','pytest','tests/test_oracle_pilot_preflight.py','-q','--tb=short','--basetemp',str(Path(temp)/'pytest'),'--junitxml',str(Path(temp)/'tests.xml')]
        result=subprocess.run(testcmd,cwd=root,capture_output=True,encoding='utf-8',errors='replace',timeout=240)
        testlog='COMMAND: '+subprocess.list2cmdline(testcmd)+'\nEXIT_CODE: '+str(result.returncode)+'\n'+result.stdout+result.stderr
        import xml.etree.ElementTree as ET
        tree=ET.parse(Path(temp)/'tests.xml')
        suite=tree.getroot().find('testsuite');tests={k:int(suite.get(k,0)) for k in ('tests','failures','errors','skipped')}
    check(all(digest(p)==h for p,h in before.items()),'Protected V1/protocol/model file changed')
    check(not ctx.state.exists(),'Tests wrote into real pilot execution state')
    check('gurobipy' not in sys.modules and 'sklearn' not in sys.modules,'Forbidden module imported')
    passed=result.returncode==0 and resource_ok
    audit=dict(protocol_id=ctx.audit['protocol_id'],reviewed_at_UTC=datetime.now(timezone.utc).isoformat(),
        FROZEN_PROTOCOL_INTEGRITY='PASS',POLICY_RISK_IDENTITY='PASS',HISTORICAL_REUSE_CERTIFICATION='PASS',
        QUERY_MATRIX_COMPLETENESS='PASS',RUNNER_AUTHORIZATION_GATE='PASS' if result.returncode==0 else 'FAIL',
        CHECKPOINT_RESUME='PASS' if result.returncode==0 else 'FAIL',RESOURCE_PREFLIGHT='PASS' if resource_ok else 'FAIL',
        INDEPENDENT_PREFLIGHT='PASS' if passed else 'BLOCKED',EXECUTION_AUTHORIZED=False,GUROBI_CALLS=0,ML_FITS=0,
        state='READY_FOR_EXPLICIT_USER_AUTHORIZATION' if passed else 'BLOCKED',tests=tests,counts=ctx.counts,
        protected_files_checked=len(before),protected_files_unchanged=True,real_execution_state_created=False,
        formal_ccg_modifications=0,resource_snapshot=resource,temporary_mock_grants_only=True,
        actual_solver_backend_executed=False,license_preflight_performed=False,
        limitation='No solver environment/model was instantiated. Future runtime structure and exact-matrix checks are fail-closed; static/mock PASS is not an actual solve or license certification.')
    out.mkdir(parents=True)
    atomic(out/'runtime_binding.json',runtime_binding(root,ctx.audit));atomic(out/'preflight_audit.json',audit)
    atomic(out/'dry_run_summary.json',dict(ctx.counts,execution_authorized=False,mode='DIAGNOSTIC_NO_SOLVER',query_plan=[dict(query_id=q['query_id'],policy_id=q['policy_id'],scenario_id=q['scenario_id'],effective_rhs_id=q['effective_rhs_id'],execution_action=q['execution_action'],cell_status=q['cell_status']) for q in ctx.queries]))
    (out/'runner_test_results.txt').write_text(testlog,encoding='utf-8')
    (out/'execution_commands.md').write_text(commands(root,ctx.audit['protocol_id']),encoding='utf-8')
    lines=['# Oracle Pilot 独立执行前验收','',f"状态：**{audit['state']}**。审查独立读取冻结产物，未重新生成或修订协议。",'', '|检查|结果|','|---|---|']
    lines += [f'|{k}|{audit[k]}|' for k in ('FROZEN_PROTOCOL_INTEGRITY','POLICY_RISK_IDENTITY','HISTORICAL_REUSE_CERTIFICATION','QUERY_MATRIX_COMPLETENESS','RUNNER_AUTHORIZATION_GATE','CHECKPOINT_RESUME','RESOURCE_PREFLIGHT','INDEPENDENT_PREFLIGHT','EXECUTION_AUTHORIZED','GUROBI_CALLS','ML_FITS')]
    lines += ['', '## 冻结身份与计划', '',f"协议：`{ctx.audit['protocol_id']}`；模型：`{ctx.solver['target_model_instance_id']}`；目标：`V3_on_time_count`。",
        '',f"逐项核验冻结manifest及{len(ctx.audit['source_sha256'])}个来源文件SHA，重建XLSB/代码/t60/61–74期/目标函数的实例身份；{len(before)}个既有V1、协议和模型文件在审查前后哈希未变。",
        '', '14政策 × 7独立有效RHS = 98格，无缺失/重复；7格沿用同实例精确历史认证，79风险+12 NR = 91次待求解。14政策各有唯一NR槽，2个已有同实例认证、12个计划新增；这表示计划覆盖，不表示12个新NR已经求出。',
        '', '6格旧NR来自不同Phase31R实例，禁止复用，Q_reused为空，执行处置NEW_EXACT_SOLVE。K644_C/K644_T另有被拒绝的旧实例候选，但已有同实例Phase32P证书，仍只复用后者。',
        '', '预算用Fraction核验；独立按两个预算和七种support资本等分/向下取整重建14政策，不按Q筛选。风险由原始事件重算整数receipt/capacity变化、实际受影响时期及nominal/disrupted值，7个RHS不等价重复；NR加L1/L2/L3各25%/75%、onset64/duration7/ABRUPT。没有根据激活或翻转结果增删场景。',
        '', '## 历史认证复用', '', '|policy|scenario|精确Q|原始JSON指针|', '|---|---|---:|---|']
    lines += [f"|{q['policy_id']}|{q['scenario_id']}|{q['Q_reused']}|{q['reuse_source_file']}{q['reuse_source_pointer']}|" for q in ctx.queries if q['cell_status']=='REUSE_CERTIFIED']
    lines += ['', '证书复核：原始调用OPTIMAL、75810整数变量、objective=bound、gap=0、residual≤1e-7，实际solver log同值；从原始迭代/verify政策和事件重新匹配固定policy/RHS。沿用已冻结的历史认证，不伪造新的primal、runtime或新求解器调用。',
        '', '## 独立runner与硬门', '',
        '`scripts/run_scenario_agent_oracle_pilot.py`为PowerShell可调用入口；`src/scenario_agent/oracle_pilot/`隔离协议检查、调度、worker及整数见证验证。冻结清单是唯一query来源。原授权文件保持false；未来显式授权追加到独立执行目录，并绑定协议、runner、测试、命令入口的SHA。父进程调度前和每格前、子worker入口和optimize前均检查；未经授权不导入Gurobi、不建Env、不启动求解。',
        '', '未来worker只调用既有add_recourse_block/on_time，fixed policy为数值，不调用build_master/add_stage_one/C&CG。检查模型75810 general integer变量、无binary；保存完整MPS、稀疏A、RHS/sense/bounds/objective、原始和取整primal、参数、求解日志、SHA和身份。OPTIMAL且目标/界完全一致、gap=0、原浮点残差≤1e-7、全部整数行精确满足且整数目标一致才接受。',
        '', 'intent先原子写入；每次attempt独立UUID目录，结果和checkpoint用fsync+replace。完整有效checkpoint跳过；已认证的孤立worker packet可提升为checkpoint；破损checkpoint阻断，不重算掩盖。失败、中断和非OPTIMAL保留，精确Q为NULL，默认不自动重试；后续额外尝试须显式追加授权。目录使用经全98格碰撞检查的16位哈希后缀，记录内部保留完整query ID以控制Windows路径长度。',
        '', '## 静态与mock测试', '',f"{tests['tests']} tests，failures={tests['failures']}、errors={tests['errors']}、skipped={tests['skipped']}。详见runner_test_results.txt；测试禁止导入gurobipy/sklearn。",
        '', '覆盖false授权、冻结哈希变化、重复query、checkpoint跳过/损坏、TIME_LIMIT/MEM_LIMIT/OUT_OF_MEMORY/SUBOPTIMAL、objective/bound不一致、残差/版本/实例不符、Ctrl+C恢复、显式重试、孤立认证结果恢复、历史复用0求解、RAM/RSS/总墙钟保护及实时runner绑定变化。实际PowerShell命令授权正向测试仅在临时目录；真实run/resume拒绝路径及dry-run经过测试。',
        '', '## 资源语义及限制', '',f"只读安装元数据确认Gurobi {versions['gurobipy']}；没有启动license。瞬时可用RAM={resource['available_RAM_bytes']/1e9:.3f} GB，磁盘={resource['free_disk_bytes']/1e9:.3f} GB；启动每个worker重查≥8 GB RAM和≥10 GB磁盘。",
        '', '每次180秒solver TimeLimit；单worker/Threads1，SoftMemLimit=3、MemLimit=4，单位十进制GB，作用于Gurobi环境分配内存，并非整个Python/OS进程绝对上限。软限制可能在检查间隔超出；硬限制可能抛OUT_OF_MEMORY且没有可提取解。另由父进程约0.25秒检查6 GB RSS，仍不是绝对峰值保证；单次构建+认证等非solver时间60秒，总墙钟240秒。保护触发不提高任何冻结限额。',
        '', '91×180秒=4.55 solver小时；单次额外墙钟预算60秒，91×240秒=6.07小时上界。历史耗时仅为估算参考，不保证本pilot耗时/内存。未实际构建或求解模型，真正的license、运行时模型结构和数值证书仅能在未来授权后验证，不把mock通过当作91格标签认证。',
        '', '## 结束状态', '',f"**{audit['state']}**。GUROBI_CALLS=0，ML_FITS=0；真实执行目录未创建，原execution_authorized=false，未执行91次求解、未改正式C&CG、未合并PR。具体后续命令见execution_commands.md。"]
    (out/'oracle_pilot_preflight_review.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    write_csv(out/'sha256_manifest.csv',[dict(path=p.name,sha256=digest(p)) for p in sorted(out.iterdir()) if p.is_file()])
    ctx.verify_review() if passed else None
    return audit


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[3]);a=p.parse_args()
    r=run(a.root);print(canonical(r));raise SystemExit(0 if r['INDEPENDENT_PREFLIGHT']=='PASS' else 1)
