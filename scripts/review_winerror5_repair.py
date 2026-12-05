"""Independent zero-optimization repair review and recovery manifest."""
from pathlib import Path
import json,sys,subprocess,tempfile,ctypes,os
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scenario_agent.oracle_pilot.contract import Context,atomic,load,fingerprint,runtime_binding
from scenario_agent.oracle_pilot.engine import cell_state
from scenario_agent.oracle_pilot.atomic_io import BACKOFF_SECONDS
from scenario_agent.diagnostics.intervention_aligned import check,digest,read,write_csv


def main():
    root=Path(__file__).resolve().parents[1];c=Context(root);out=c.review
    check(not (out/'audit.json').exists(),'Refuse overwrite of repair review')
    # Real Windows probes in unique, independent temp directories. No Gurobi import.
    sys.path.insert(0,str(root/'tests'))
    from test_oracle_pilot_atomic_io import windows_probe
    probe_results=[]
    for persistent in (False,True):
        with tempfile.TemporaryDirectory(prefix='win-atomic-probe-') as d:
            probe_results.append(windows_probe(d,persistent))
    check(probe_results[0]['error'] is None and probe_results[0]['events'],'Transient real probe failed')
    check(probe_results[1]['error'] and len(probe_results[1]['events'])==7,'Persistent real probe not bounded')
    atomic(out/'real_windows_probe_results.json',probe_results)
    import psutil
    processes=[]
    for p in psutil.process_iter(['pid','name','cmdline']):
        try:
            cmd=' '.join(p.info['cmdline'] or [])
            if 'python' in (p.info['name'] or '').lower() and any(k in cmd for k in ('oracle_pilot','repaired_pilot','winerror5')):
                processes.append(dict(pid=p.pid,command=cmd,is_current_review=p.pid==os.getpid()))
        except (psutil.NoSuchProcess,psutil.AccessDenied):pass
    failed=next(q for q in c.queries if q['policy_id']=='K644_T' and q['scenario_id']=='R3_S25_D7_ABRUPT')
    folder=next((c.state/'attempts'/failed['query_id'][-16:]).glob('*/packet.json')).parent
    trace=(folder/'worker_stdout.log').read_text(encoding='utf-8',errors='replace')
    inspection=dict(failed_system_call='os.replace(temp, phase.json)',target=str(folder/'phase.json'),
        target_file_attributes=ctypes.windll.kernel32.GetFileAttributesW(str(folder/'phase.json')),
        parent_directory_exists=folder.is_dir(),python_read_access=os.access(folder,os.R_OK),python_write_access=os.access(folder,os.W_OK),
        own_write_handle_closed_before_replace=True,temporary_filename_unique_uuid=True,runner_lock_exists=(c.state/'runner.lock').exists(),
        relevant_current_processes=processes,traceback=trace,
        original_locking_process_identified=False,possible_occupiers=['runner parent phase.json read','IDE/indexer/security software (not proven)'],
        limitation='No handle tracing/Process Monitor capture at original failure time. Current process/attributes inspection cannot identify the historical lock owner.')
    atomic(out/'system_inspection.json',inspection)
    with tempfile.TemporaryDirectory(prefix='winerror5-tests-') as d:
        command=[sys.executable,'-m','pytest','tests/test_oracle_pilot_preflight.py','tests/test_oracle_pilot_native_io.py','tests/test_oracle_pilot_atomic_io.py',
                 '-q','--tb=short','--basetemp',str(Path(d)/'pytest'),'--junitxml',str(Path(d)/'tests.xml')]
        result=subprocess.run(command,cwd=root,capture_output=True,encoding='utf-8',errors='replace',timeout=360)
        (out/'regression_test_results.txt').write_text('COMMAND: '+subprocess.list2cmdline(command)+'\nEXIT_CODE: '+str(result.returncode)+'\n'+result.stdout+result.stderr,encoding='utf-8')
        suite=ET.parse(Path(d)/'tests.xml').getroot().find('testsuite');tests={k:int(suite.get(k,0)) for k in ('tests','failures','errors','skipped')}
    check(result.returncode==0 and tests['tests']==46,'Regression tests failed')
    registry=load(out/'checkpoint_registry.json');after=[];pending=[]
    for q in c.queries:
        s=cell_state(c,q)
        if s['state']=='CERTIFIED':
            entry=registry[q['query_id']];p=root/entry['checkpoint_path'];check(digest(p)==entry['checkpoint_sha256'],'Certified checkpoint changed')
            after.append(dict(query_id=q['query_id'],Q_exact=s['result']['Q_exact'],checkpoint_sha256=digest(p),status='REVALIDATED_UNCHANGED'))
        else:pending.append(dict(q,recovery_state=s['state'],prior_attempt_preserved=q['query_id'] in registry))
    check(len(after)==61 and len(pending)==37 and len({q['query_id'] for q in pending})==37,'Recovery counts mismatch')
    original=load(out/'protected_files_before.json');check(all(digest(root/p)==h for p,h in original.items()),'Original data or evidence changed')
    auth=load(c.state/load(c.state/'authorization_current.json')['file']);check(auth['execution_authorized'] is False,'Authorization unexpectedly enabled')
    write_csv(out/'certified_cells_after.csv',after);write_csv(out/'pending_query_manifest.csv',pending)
    binding=runtime_binding(root,c.audit);identity='oracle-pilot-winerror5-repair-'+fingerprint(binding)
    atomic(out/'runtime_binding.json',binding)
    dry=dict(planned_matrix_cells=98,certified_cells=61,historical_reuse=7,newly_certified=54,pending_queries=37,
        duplicate_queries=0,execution_authorized=False,OPTIMIZE_CALLS=0,NEW_EXACT_LABELS=0,ML_FITS=0)
    atomic(out/'dry_run_summary.json',dry)
    audit=dict(WINERROR5_ROOT_CAUSE='PARTIAL',ATOMIC_WRITE_REPAIR='PASS',EXISTING_CERTIFIED_CELLS_INTEGRITY='PASS',
        CHECKPOINT_RECOVERY='PASS',PENDING_QUERIES=37,REPAIR_PREFLIGHT='PASS',EXECUTION_AUTHORIZED=False,
        OPTIMIZE_CALLS=0,NEW_EXACT_LABELS=0,ML_FITS=0,state='READY_FOR_EXPLICIT_REAUTHORIZATION',
        repair_id=identity,protocol_id=c.audit['protocol_id'],backoff_seconds=list(BACKOFF_SECONDS),maximum_replace_attempts=7,
        retryable_winerrors=[5,32,33],tests=tests,real_windows_probe_count=2,
        original_occupying_process_identified=False,protected_original_files_unchanged=len(original),
        prior_checkpoint_compatibility='Exact checkpoint SHA/result fingerprint registry; all numerical certificates revalidated; never rewrite 61 checkpoints')
    atomic(out/'audit.json',audit);atomic(out/'preflight_audit.json',dict(INDEPENDENT_PREFLIGHT='PASS',repair_id=identity))
    parent=load(out/'parent_runtime_binding.json')
    write_csv(out/'runner_change_manifest.csv',[dict(path=p,parent_sha256=parent['runner_sha256'].get(p),repaired_sha256=binding['runner_sha256'].get(p),
        changed=parent['runner_sha256'].get(p)!=binding['runner_sha256'].get(p)) for p in sorted(set(parent['runner_sha256'])|set(binding['runner_sha256']))])
    launch=f"& '{sys.executable}' '{root/'scripts/run_scenario_agent_oracle_pilot.py'}'"
    (out/'execution_commands.md').write_text(f'''# 后续实际执行命令（本阶段未授权、未执行）

```powershell
{launch} dry-run
{launch} status
{launch} authorize --confirm-protocol '{c.audit['protocol_id']}' --pending-only
{launch} resume
{launch} integrity
{launch} revoke
```

只有后续明确授权时才运行authorize/resume。目前不执行。pending-only精确选择37格；61格已认证checkpoint直接跳过，失败格使用新的002 attempt目录，保留原001 attempt和failed_checkpoint_original.json。不增加独立policy–RHS样本，不自动重试数值失败。每个状态/结果原子替换的重试只重复os.replace，不重复model.optimize。任何失败必须保留结果并按冻结机制停止。研究设计和solver参数完全不变。
''',encoding='utf-8')
    (out/'winerror5_repair_report.md').write_text(f'''# WinError 5基础设施修复与恢复准备

状态：**READY_FOR_EXPLICIT_REAUTHORIZATION**；WINERROR5_ROOT_CAUSE=PARTIAL。原异常位置已确定：worker.py写SOLVING状态时调用contract.atomic中的os.replace(temp, phase.json)，发生WinError 5；model.optimize尚未执行。optimization_started.json是意图标记，不是实际优化次数证据。

## 根因与复现边界

原写入使用with上下文，替换前write/flush/fsync后的句柄已关闭；UUID临时名未见冲突，旧临时文件已完整保留。父进程WorkerBackend在轮询时读取phase.json；其read_text会正常关闭文件，但打开与关闭之间可与另一个进程的替换操作重叠。当前未发现其他运行中的pilot runner，runner.lock不存在；属性、目录与权限检查详见system_inspection.json。

两个真实Windows测试均在独立TemporaryDirectory：用CreateFileW打开只共享读、不共享DELETE的真实句柄。短暂持有0.25秒时原子替换先失败、退避后成功；持续持有时7次替换均失败，保留原目标及临时文件并传播异常。real_windows_probe_results.json保存每次实际WinError及退避记录。这确认了Windows共享冲突可触发同类错误，并验证修复；不能证明当时一定是父进程、IDE、索引器或安全软件占用。没有历史句柄追踪，具体占用进程未知，没有关闭安全防护。

## 最小改动

公共atomic函数委托atomic_io.atomic_json：唯一UUID临时文件，关闭写句柄后只对os.replace的Windows错误5/32/33有限重试，等待{list(BACKOFF_SECONDS)}秒，共最多7次、总等待6.3秒。每次重试及耗尽均写独立JSONL日志，包含目标/临时路径、attempt、异常、等待时间和自身写句柄已关闭状态。非重试错误立即传播，写入本身错误不重试；重试耗尽仍抛异常。保持os.replace原子语义，成功后核对完整文件SHA256，不改为普通覆盖，也不包裹或再次调用优化器。

共享调用覆盖phase、intent、packet、result、checkpoint、progress、授权指针与native_io归档receipt。重试日志写入本身失败也传播，不递归调用atomic。既有solver日志ASCII暂存/复制SHA验证/删除机制保持不变。

## 61格认证保护与恢复

修复前用原runner完整验证61格：7历史复用检查原始JSON/log精确认证；54新结果重算完整整数矩阵与目标，检查OPTIMAL、objective=bound、gap=0、全部原始残差及model/RHS/日志/MPS/源SHA身份。修复后再次用相同数值规则验证。certified_cells_before.csv与after.csv的Q及checkpoint SHA一致，61格文件未被改写。

新runner绑定通过checkpoint_registry.json逐个固定旧checkpoint路径/SHA、result fingerprint及旧query signature，只承认此次独立审查的已存在结果；不是泛化接受任意旧runner。每个数值证书、原始artifact哈希仍重新验证。旧runner文件与父binding完整归档，新身份为{identity}。

失败格K644_T/R3_S25_D7_ABRUPT登记为PENDING_INFRASTRUCTURE_RECOVERY；原001 attempt、失败checkpoint及原授权完整保留，checkpoint另存不可变副本。只有后续显式授权时才分配新attempt预算，不将基础设施重试计为独立实验样本。本阶段没有创建新attempt或修改任何既有state文件。

Dry-run：98计划、61认证（7复用+54新增既有标签）、37 pending（1恢复+36从未执行）、重复0、授权false。14政策、7RHS、数学模型、目标、全部solver参数、180秒、3/4GB、评价指标、正式C&CG与V1完全保持原冻结内容。{len(original)}个受保护原文件SHA不变。

## 回归与结束状态

原36项+新增10项共46项全部通过（失败0、跳过0）；原测试主体保留，仅将base_context放入独立临时状态目录以避免依赖正式运行是否已有结果。真实Windows复现同时纳入回归。新增测试覆盖短暂/持续冲突、不可重试异常、真实并发读占用、唯一临时名、SHA完整性、61格不变与37待恢复、授权门与不重复优化。特别验证旧失败checkpoint仍在时，新attempt已落盘的完整精确packet优先恢复，不分配重复优化。原36项继续覆盖checkpoint损坏/恢复及各类求解状态。首次修复版本及审计记录额外保留在revision1_archive，不静默覆盖身份链。

OPTIMIZE_CALLS=0、NEW_EXACT_LABELS=0、ML_FITS=0。没有导入或初始化Gurobi，没有执行剩余37格，没有授权或合并PR。后续命令见execution_commands.md；等待明确重新授权。
''',encoding='utf-8')
    write_csv(out/'sha256_manifest.csv',[dict(path=str(p.relative_to(out)),sha256=digest(p)) for p in sorted(out.rglob('*')) if p.is_file()])
    c.verify_review();print(json.dumps(audit,indent=2))

if __name__=='__main__':main()
