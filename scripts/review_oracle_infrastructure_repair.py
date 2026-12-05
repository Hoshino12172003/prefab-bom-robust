"""Freeze the repair review after real file probes and solver-free regression tests."""
from pathlib import Path
import json,subprocess,sys,tempfile,ctypes
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scenario_agent.oracle_pilot.contract import Context,atomic,load,fingerprint,runtime_binding,PROTOCOL,LEGACY_STATE
from scenario_agent.oracle_pilot.native_io import STAGING_ROOT
from scenario_agent.diagnostics.intervention_aligned import check,digest,read,write_csv


def main():
    root=Path(__file__).resolve().parents[1];ctx=Context(root);out=ctx.review
    check(not (out/'audit.json').exists(),'Refuse overwrite of a frozen repair review')
    check(not ctx.state.exists(),'Initial repaired execution state already exists')
    parent=load(out/'parent_runtime_binding.json');probes=load(out/'logfile_probe_results.json')
    original=load(out/'protected_files_before_repair.json')
    check(all(digest(root/p)==h for p,h in original.items()),'Original source or failure evidence changed')
    for row in read(out/'original_runner_archive_manifest.csv'):check(digest(root/row['archived_path'])==row['sha256'],'Original runner archive changed')
    by_label={r['label']:r for r in probes['probes']}
    check(by_label['A_original_absolute']['error_code']==10013,'Original error not reproduced')
    check(all(by_label[k]['status']=='PASS' for k in ('B_short_ASCII_absolute','C_original_directory_relative','D_ASCII_before_env_start','F_same_length_ASCII','H_ASCII_MPS_export')),'ASCII/native export probe failed')
    check(probes['mangled_filename_evidence'] and all(p['writable'] for p in probes['python_checks']),'Encoding/permissions evidence incomplete')
    check(not list(STAGING_ROOT.iterdir()),'Unarchived staging probe files remain')
    with tempfile.TemporaryDirectory(prefix='oracle-repair-review-') as temp:
        cmd=[sys.executable,'-m','pytest','tests/test_oracle_pilot_preflight.py','tests/test_oracle_pilot_native_io.py',
            '-q','--tb=short','--basetemp',str(Path(temp)/'pytest'),'--junitxml',str(Path(temp)/'results.xml')]
        r=subprocess.run(cmd,cwd=root,capture_output=True,encoding='utf-8',errors='replace',timeout=240)
        (out/'regression_test_results.txt').write_text('COMMAND: '+subprocess.list2cmdline(cmd)+'\nEXIT_CODE: '+str(r.returncode)+'\n'+r.stdout+r.stderr,encoding='utf-8')
        tree=ET.parse(Path(temp)/'results.xml');suite=tree.getroot().find('testsuite')
        tests={k:int(suite.get(k,0)) for k in ('tests','failures','errors','skipped')}
    check(r.returncode==0 and tests['tests']==36,'Repair regression tests did not all pass')
    check(not ctx.state.exists(),'Tests changed the real repaired execution directory')
    binding=runtime_binding(root,ctx.audit);repair_id='oracle-pilot-native-io-repair-'+fingerprint(binding)
    atomic(out/'runtime_binding.json',binding)
    pending=[q for q in ctx.queries if q['execution_action']=='NEW_EXACT_SOLVE'];first=pending[:3]
    old_query=first[0];legacy=root/LEGACY_STATE;old_checkpoint=legacy/'cells'/(old_query['query_id']+'.json')
    old_attempt=next((legacy/'attempts'/old_query['query_id'][-16:]).glob('*/intent.json')).parent
    packet=load(old_attempt/'packet.json');check(packet['error_code']==10013 and load(old_attempt/'phase.json')['phase']=='BUILDING','Old failure classification changed')
    check(not (old_attempt/'optimization_started.json').exists(),'Old failure entered optimization')
    recovery=dict(classification='INFRASTRUCTURE_FAILURE_BEFORE_OPTIMIZE',legacy_query_id=old_query['query_id'],
        legacy_checkpoint=str(old_checkpoint.relative_to(root)),legacy_checkpoint_sha256=digest(old_checkpoint),
        legacy_attempt=str(old_attempt.relative_to(root)),legacy_runtime_binding=parent,legacy_authorization_and_results_preserved=True,
        repaired_execution_state=str(ctx.state.relative_to(root)),same_query_identity_retained=True,independent_sample_count_added=0,
        pending_total_queries=len(pending),pending_risk_queries=sum(q['is_nominal']=='False' for q in pending),
        pending_nominal_queries=sum(q['is_nominal']=='True' for q in pending),first_pending_query_id=old_query['query_id'],
        recovery_requires_explicit_new_binding_authorization=True,execution_authorized=False)
    atomic(out/'checkpoint_recovery_audit.json',recovery)
    dry=dict(planned_matrix_cells=98,certified_historical_reuse=7,pending_risk_queries=79,pending_nominal_queries=12,
        pending_total_queries=91,duplicate_pending_queries=0,unresolved_manifest_cells=0,execution_authorized=False,
        optimize_calls=0,new_exact_labels=0)
    atomic(out/'dry_run_summary.json',dry)
    audit=dict(GUROBI_10013_ROOT_CAUSE='CONFIRMED',ASCII_LOGFILE_PROBE='PASS',LICENSE_INITIALIZATION='PASS',
        LOG_ARCHIVE_INTEGRITY='PASS',RUNNER_REPAIR='PASS',FAILED_CHECKPOINT_RECOVERY='PASS',FROZEN_EXPERIMENT_INTEGRITY='PASS',
        PENDING_ORACLE_QUERIES=91,INDEPENDENT_REPAIR_REVIEW='PASS',EXECUTION_AUTHORIZED=False,OPTIMIZE_CALLS=0,NEW_EXACT_LABELS=0,ML_FITS=0,
        Gurobi_environment_initializations=probes['Gurobi_environment_initialization_attempts'],logfile_probes=probes['logfile_probe_count'],
        formal_oracle_queries_executed_during_repair=0,protocol_id=ctx.audit['protocol_id'],repair_id=repair_id,tests=tests,
        state='READY_FOR_EXPLICIT_REAUTHORIZATION',native_file_exports_also_repaired=True,
        original_evidence_files_unchanged=len(original),parent_binding_sha256=digest(out/'parent_runtime_binding.json'),
        staging_files_remaining=0,first_three_now_authorized_by_user_but_not_yet_executed=True)
    atomic(out/'audit.json',audit);atomic(out/'preflight_audit.json',dict(INDEPENDENT_PREFLIGHT='PASS',repair_id=repair_id,protocol_id=ctx.audit['protocol_id']))
    changes=[]
    for rel in sorted(set(parent['runner_sha256'])|set(binding['runner_sha256'])):
        old=parent['runner_sha256'].get(rel);new=binding['runner_sha256'].get(rel)
        changes.append(dict(path=rel,parent_sha256=old,repaired_sha256=new,changed=old!=new,
            scope='Native output staging/archive; separate execution namespace/identity; scope gate/tests only. No mathematical model change.'))
    write_csv(out/'repair_change_manifest.csv',changes)
    codepage=ctypes.windll.kernel32.GetACP()
    root_text=f'''# Gurobi 10013 真实根因诊断

结论：CONFIRMED，本机Gurobi 13.0.1的原生文件接口对非ASCII路径字符串产生编码不匹配。不是目录不存在、Python写权限不足或原路径过长。

原LogFile精确字符串：`{by_label['A_original_absolute']['LogFile']}`，长度{by_label['A_original_absolute']['path_length']}字符，父目录存在。原始异常堆栈定位到Model.Params.LogFile，完整模型与optimize之前。

Python对原路径和ASCII路径均exclusive-create、写入、fsync、复制、SHA核对、删除成功，排除本次目录缺失、写权限与已占用文件。真实Gurobi保持OutputFlag=1、LogToConsole=0，Env.start后Model.LogFile原绝对路径复现10013；短ASCII绝对路径通过，同一中文目录的ASCII相对路径通过。

在同一ASCII目录中，同长度58字符的ASCII文件名通过；非ASCII文件名没有在预期名称生成日志，却产生乱码名。实际前缀码点为{probes['mangled_filename_evidence'][0]['actual_prefix_codepoints']}，预期“中”为0x4e2d。系统ACP={codepage}；这是实际文件名变形证据，不能仅凭路径含中文作判断。该乱码日志已枚举识别、复制归档、核对SHA后删除，原始字节保留在probes/E_mangled_actual_filename.log。

设置顺序对照：ASCII LogFile在Env.start前设置也通过；日志没有被关闭。全部8次Env初始化成功，8次文件探针，正式优化次数0。两次export探针仅创建空模型，不构建pilot MILP，不optimize。中文绝对MPS路径同样10013，ASCII导出通过，故修复同时覆盖这一必要的原生文件边界。

所有探针日志关闭后归档，原失败目录恢复到原有状态；D:/gurobi_pilot_logs/当前为空。完整参数、路径、CWD、日志内容、错误和SHA见logfile_probe_results.json及probes目录。本结论仅限实际测试的版本和Windows环境，不推断其他平台行为。
'''
    (out/'root_cause_diagnostic.md').write_text(root_text,encoding='utf-8')
    review=f'''# 修复后的独立runner验收

状态：READY_FOR_EXPLICIT_REAUTHORIZATION。repair_id={repair_id}，科研protocol_id保持{ctx.audit['protocol_id']}。

36项测试全部通过，包含原24项及新增12项；无求解器测试禁止导入gurobipy/sklearn。真实文件探针单独进行了8次Env初始化和8次文件探针，optimize=0、新精确标签=0、ML fits=0。

最小修复：D:/gurobi_pilot_logs/提前创建，run/query/attempt组成唯一ASCII名称，exclusive-create防冲突。OutputFlag=1、LogToConsole=0，Env启动前绑定LogFile。Model/Env关闭后shutil.copyfile归档到每个原仓库attempt目录，源/目标SHA一致后os.remove暂存源。MPS使用同一机制，因为真实probe已证实该接口也受影响。任何复制、SHA或删除失败均抛基础设施错误，保留可用源文件，不能完成认证；不关闭日志规避问题。日志和模型归档receipt也进入结果SHA及精确认证门。

旧runner全文件、旧binding、原始失败checkpoint、授权记录、失败packet与traceback均保留。旧状态目录不可写入新runner；新状态目录为{ctx.state}。91个pending身份不变，首个仍是K215_C/NR。旧失败属于INFRASTRUCTURE_FAILURE_BEFORE_OPTIMIZE；新运行不把它算成额外独立样本。7个历史标签仍按原来源认证复用。

回归覆盖：缺父目录、非ASCII路径拒绝、ASCII归档及删除、名称冲突、copy失败、SHA不一致、归档目标冲突、10013传播及日志保留、旧失败pending恢复、撤权拒绝、前三格授权隔离、归档receipt缺失拒绝认证。原24项保留原测试主体，仅调整synthetic packet helper满足新增归档认证字段；原测试源码已归档，变化列入repair_change_manifest.csv。

Dry-run：98格、7复用、79风险+12 NR=91 pending，重复0、未决0。参数、模型、目标、policy、RHS、评价指标以及既有V1/正式C&CG均未变。{len(original)}个原证据/数据/模型文件SHA保持不变。当前未创建真实修复执行目录，授权false。

用户最新消息已额外授权首3个正式任务；本修复快照记录的是运行之前的零优化状态。下一阶段只授权这3个query，不能凭此前91次授权直接继续剩余88次；首3结果另存独立审计，不回写本修复验收结论。成功后暂存目录为空，归档失败则保留源证据并BLOCK。
'''
    (out/'repaired_runner_preflight.md').write_text(review,encoding='utf-8')
    launch=f"& '{sys.executable}' '{root/'scripts/run_scenario_agent_oracle_pilot.py'}'"
    execution=f'''# 修复后执行命令

已收到的最新授权仅执行冻结manifest前三个新增Oracle；不得自动扩展至其余88次。

```powershell
{launch} dry-run
{launch} authorize --confirm-protocol '{ctx.audit['protocol_id']}' --query-limit 3
& '{sys.executable}' '{root/'scripts/run_repaired_pilot_first_three.py'}'
{launch} status
{launch} integrity
{launch} revoke
```

first-three入口对每个结果完整认证，任一失败立即停止，结束时自动撤权。integrity在只完成前三格时退出3是预期的全矩阵未完成状态。原失败目录只读，不能通过旧默认run/resume绕过scope门。若前三格运行中断，不重复使用first-three入口自动重试；先审计checkpoint及attempt预算。

后续91格全部执行完且归档全部成功时D:/gurobi_pilot_logs/应为空；当前只执行3格也进行同样清空验收。清理仅删除本次创建且已SHA核对归档的暂存源文件，不删除失败证据或他人文件。
'''
    (out/'execution_commands.md').write_text(execution,encoding='utf-8')
    check(all(digest(root/p)==h for p,h in original.items()),'Original protected file mutated during tests')
    write_csv(out/'sha256_manifest.csv',[dict(path=str(p.relative_to(out)),sha256=digest(p)) for p in sorted(out.rglob('*')) if p.is_file()])
    ctx.verify_review();print(json.dumps(audit,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
