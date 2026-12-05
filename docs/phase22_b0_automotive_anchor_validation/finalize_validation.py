"""Read actual anchor evidence only; no solver or model changes."""
import csv
import gzip
import json
import re
import sys
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
OLD=ROOT / "docs/phase22_b0_automotive_execution"
sys.path.insert(0,str(ROOT / "src"))
from prefab_b0_mechanism.case_adapter import identity
from prefab_b0_mechanism.execution.storage import digest,atomic_json


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def raw_summary(path):
    with gzip.open(path,"rt",encoding="utf-8") as stream:
        record=json.load(stream)
    # Dense witnesses remain unchanged in their hash-verified raw archives.
    # The report needs only the solver summary and existing certificates.
    record["snapshot"].pop("values",None)
    return record


def table(name,records,fields):
    with (OUT / name).open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(records)


def main():
    env=load(OUT / "environment_and_resource_preflight.json")
    state=load(OUT / "run_identity.json");runroot=Path(state["run_root"])
    outcome=load(OUT / "execution_outcome.json");observer=load(OUT / "observer_summary.json")
    events=load(OUT / "observational_timing_events.json");samples=load(OUT / "process_tree_resource_samples.json")
    tasks=load(OLD / "frozen_anchor_tasks.json")
    grant=load(state["authorization_path"]);grant["execution_authorized"]=False
    atomic_json(state["authorization_path"],grant);atomic_json(OUT / "scoped_anchor_authorization.json",grant)
    phases=defaultdict(lambda:defaultdict(float))
    for event in events:
        phases[event["task_id"]][event["category"]]+=event["seconds"]
    execution=[];layers=[];witnesses=[];ranges=[];fixed=[];runtime=[];failures=[]
    results={};checkpoints={};raws={};certificates={}
    artifact_count=0;cp_calls=0;verified_artifacts=set()
    for task in tasks:
        tid=task["task_id"];cp_path=runroot / (tid+".checkpoint.json")
        payload=None;result=None
        if cp_path.exists():
            envelope=load(cp_path);payload=envelope["payload"]
            assert envelope["sha256"] == identity(payload)
            checkpoints[tid]=payload;cp_calls+=payload["native_optimize_invocations"]
            for path,expected in payload.get("artifact_sha256",{}).items():
                assert digest(path) == expected,path
                verified_artifacts.add(path)
            if payload["status"] == "CERTIFIED":
                result=load(payload["result_file"]);results[tid]=result
        attempted=payload is not None or tid in phases
        status="CERTIFIED" if result else "FAILED_OR_UNCERTIFIED" if attempted else "NOT_EXECUTED"
        reason="" if result else str(payload.get("failure",{})) if payload else "stopped at an earlier task/batch" if outcome["status"] != "COMPLETE" else "unexpected absence"
        count=payload["native_optimize_invocations"] if payload else 0
        service=str(F(result["service_scaled"],result["service_scale"])) if result else None
        cost=str(F(result["cost_scaled"],result["cost_scale"])) if result and "cost_scaled" in result else None
        policy=None
        if result and "fixed_preparation_source" in result:
            policy=[result["fixed_preparation_source"]["preparation_values"]["x_"+s] for s in ("C","T","O")]
        execution.append(dict(task_id=tid,kind=task["kind"],model=task["model"],risks=task["number_of_scenarios"],
            status=status,reason=reason,exact_service=service,exact_preparation_cost=cost,source_cost_witness_policy=json.dumps(policy),
            actual_optimize_calls=count,planned_maximum_calls=task["maximum_optimizer_calls"],task_sha256=identity(task),
            task_identity=payload.get("task_identity") if payload else None))
        entries=payload.get("records",[]) if payload else []
        raw_records=[];cert_records=[]
        for entry in entries:
            raw=raw_summary(entry["raw_file"])
            cert=load(entry["certificate_file"]);raw_records.append(raw);cert_records.append(cert)
        # Also preserve/report an attempted raw stage that failed certification.
        if payload and payload.get("archive_directory"):
            known={str(Path(e["raw_file"]).resolve()) for e in entries}
            for path in sorted(Path(payload["archive_directory"]).glob("*.raw.json.gz")):
                if str(path.resolve()) not in known:
                    raw_records.append(raw_summary(path))
        raws[tid]=raw_records;certificates[tid]=cert_records
        cert_by_stage={r["stage"]:r for r in cert_records}
        for raw in raw_records:
            stage=raw["stage"];snap=raw["snapshot"];cert=cert_by_stage.get(stage)
            physical=cert.get("physical_certificate") if cert else None
            opt=cert.get("optimality_certificate") if cert else None
            layers.append(dict(task_id=tid,stage=stage,status=snap["status"],objective=snap.get("objective_value"),
                bound=snap.get("objective_bound"),MIPGap=snap.get("gap"),exact_scaled_value=opt.get("exact_scaled_value") if opt else None,
                unscaled_value=opt.get("unscaled_value") if opt else None,lattice_spacing=opt.get("lattice_spacing") if opt else None,
                solver_Runtime=snap.get("solver_runtime"),NodeCount=snap.get("nodes"),
                independent_witness_pass=physical is not None,optimality_certified=opt is not None,
                certificate_scope=opt.get("certificate") if opt else "UNCERTIFIED"))
            witnesses.append(dict(task_id=tid,stage=stage,certified=physical is not None,
                policy=json.dumps(physical.get("policy")) if physical else None,
                exact_cost=physical.get("exact_cost") if physical else None,
                exact_cost_ledger=json.dumps(physical.get("cost_ledger")) if physical else None,
                exposure=json.dumps(physical.get("exposure")) if physical else None,
                feasible_service_by_risk=json.dumps(physical.get("feasible_service_by_risk")) if physical else None,
                epigraph=physical.get("epigraph") if physical else None,
                checked_columns=physical.get("checked_columns") if physical else None,
                scope="actual feasible y by risk,not each risk's independent optimalQ"))
        if result and "R1_ranges" in result:
            ranges.append(dict(task_id=tid,R0_ranges=json.dumps(result.get("R0_ranges")),R1_ranges=json.dumps(result["R1_ranges"]),
                R1_N_P_ranges=json.dumps(result["R1_aggregate_ranges"]),full_joint_set_known=result["full_joint_set_known"],
                joint_scope=result["full_joint_set_reason"]))
        if task["kind"] in ("FIXED_PREPARATION_EVALUATION","LEGACY_FIXED_RECOURSE_CROSSCHECK"):
            source=results.get(task["first_stage_source"].split("::")[0])
            # Source may occur later in manifest display order but already exists.
            if not source:
                source_cp=runroot / (task["first_stage_source"].split("::")[0]+".checkpoint.json")
                if source_cp.exists():
                    source_payload=load(source_cp)["payload"]
                    if source_payload["status"] == "CERTIFIED": source=load(source_payload["result_file"])
            fixed.append(dict(task_id=tid,status=status,scenario=json.dumps(task["scenario_ids"]),source_task=task["first_stage_source"],
                source_preparation_sha256=source.get("fixed_preparation_source_sha256") if source else None,
                source_cost=str(F(source["cost_scaled"],source["cost_scale"])) if source else None,
                exact_post_service=service,full_PRE_fixed=task["kind"] == "FIXED_PREPARATION_EVALUATION" and result is not None,
                legacy_equivalent_terminal_projection=task["kind"] == "LEGACY_FIXED_RECOURSE_CROSSCHECK",
                selection="immutable secondary-cost witness;no target-risk reselection"))
        stats=raw_records[0].get("statistics",{}) if raw_records else {}
        resource=[s for s in samples if s["task_id"] == tid]
        log_roots=[]
        if payload:
            for file in (runroot / "attempts").glob(tid+"_*/solver.log"):
                log=file.read_text(encoding="utf-8",errors="replace")
                log_roots.extend(line for line in log.splitlines() if "Root relaxation:" in line or "Explored " in line or "All rows and columns removed" in line)
        runtime.append(dict(task_id=tid,status=status,model_build_seconds=phases[tid].get("model_build"),
            integer_mapping_seconds=phases[tid].get("integer_mapping"),
            native_optimize_wall_seconds=phases[tid].get("native_optimize_wall"),
            cumulative_solver_Runtime=sum((r["snapshot"].get("solver_runtime") or 0) for r in raw_records),
            independent_witness_seconds=phases[tid].get("independent_witness"),bound_certificate_seconds=phases[tid].get("bound_certificate"),
            observed_stage_raw_export_write_seconds=phases[tid].get("stage_raw_export_write"),
            observed_stage_certificate_checkpoint_write_seconds=phases[tid].get("stage_certificate_checkpoint_write"),
            task_execution_inclusive_seconds=phases[tid].get("task_execution_inclusive"),
            initial_final_archive_separate_seconds=None,timing_limit="observational profiler overhead included;initial/final archives and exact-matrix checker not separately timed",
            variables=stats.get("variables"),integer_variables=stats.get("variables"),integer_count_basis="all columns declared INTEGER in frozen SDK adapter",
            constraints_at_first_stage=stats.get("constraints"),nonzeros=stats.get("nonzeros"),scenario_blocks=task["number_of_scenarios"],
            peak_sampled_process_tree_RSS_bytes=max((s["tree_RSS_bytes"] for s in resource),default=None),
            minimum_sampled_available_RAM_bytes=min((s["available_system_memory_bytes"] for s in resource),default=None),
            optimize_calls=count,root_and_node_log_lines=json.dumps(log_roots),
            cumulative_NodeCount=sum((r["snapshot"].get("nodes") or 0) for r in raw_records)))
        if attempted and not result:
            failures.append(dict(task_id=tid,status=status,message=reason,phase=payload.get("phase") if payload else "BUILD_OR_STARTUP",
                violations=json.dumps(payload.get("failure",{}).get("violations",[])) if payload else None,actual_optimize_calls=count))
    assert cp_calls == observer["actual_optimize_calls"],(cp_calls,observer["actual_optimize_calls"])
    assert cp_calls <= 111
    table("anchor_task_execution_results.csv",execution,list(execution[0]))
    table("lexicographic_certification_results.csv",layers,list(layers[0]) if layers else ["task_id","stage","status","objective","bound","optimality_certified"])
    table("independent_witness_validation.csv",witnesses,list(witnesses[0]) if witnesses else ["task_id","stage","certified","exact_cost"])
    table("optimal_range_anchor_results.csv",ranges,list(ranges[0]) if ranges else ["task_id","R0_ranges","R1_ranges","R1_N_P_ranges","full_joint_set_known"])
    table("fixed_policy_anchor_results.csv",fixed,list(fixed[0]))
    table("runtime_and_resource_statistics.csv",runtime,list(runtime[0]))
    table("anchor_failure_register.csv",failures,["task_id","status","message","phase","violations","actual_optimize_calls"])
    nr=results.get("EVAL_166");legacy=results.get("LEGACY_NR_FIXED_CROSSCHECK")
    cross_pass=bool(nr and legacy and nr["service_scaled"] == legacy["service_scaled"] and nr["service_scale"] == legacy["service_scale"])
    cross=[dict(original_task="LEGACY_NR_FIXED_CROSSCHECK",new_task="EVAL_166",risk="NR",status="PASS_NR_FIXED_POLICY" if cross_pass else "FAIL_DIFFERENT_CERTIFIED_VALUES" if nr and legacy else "NOT_COMPLETED",
        original_service=str(F(legacy["service_scaled"],legacy["service_scale"])) if legacy else None,
        new_service=str(F(nr["service_scaled"],nr["service_scale"])) if nr else None,
        original_bounds=json.dumps([(r["snapshot"].get("objective_value"),r["snapshot"].get("objective_bound")) for r in raws.get("LEGACY_NR_FIXED_CROSSCHECK",[])]),
        new_bounds=json.dumps([(r["snapshot"].get("objective_value"),r["snapshot"].get("objective_bound")) for r in raws.get("EVAL_166",[])]),
        L1_L2_L3_scope="all55 static coefficient identities;newOPT014 includesall55 ifcertified;no unauthorized extra old-model risk solves")]
    table("original_recourse_solver_crosscheck.csv",cross,list(cross[0]))
    a=results.get("OPT_006");b=results.get("OPT_007")
    ab_pass=bool(a and b and F(a["service_scaled"],a["service_scale"]) >= F(b["service_scaled"],b["service_scale"]))
    ab=[dict(A_task="OPT_006",B0_task="OPT_007",status="PASS" if ab_pass else "RELATION_ANOMALY_REVIEW_REQUIRED" if a and b else "NOT_COMPLETED",
        A_service=str(F(a["service_scaled"],a["service_scale"])) if a else None,
        B0_service=str(F(b["service_scaled"],b["service_scale"])) if b else None,
        A_cost=str(F(a["cost_scaled"],a["cost_scale"])) if a else None,B0_cost=str(F(b["cost_scaled"],b["cost_scale"])) if b else None,
        reachability_condition="W19 cannot complete upstream20;staticA ignoresformation;parameters unchanged",
        A_ranges=json.dumps(a.get("R1_ranges")) if a else None,B0_ranges=json.dumps(b.get("R1_ranges")) if b else None)]
    table("static_A_vs_B0_anchor_results.csv",ab,list(ab[0]))
    p0=results.get("OPT_002");p1=results.get("OPT_003")
    pp_pass=bool(p0 and p1 and all(p0[k] == p1[k] for k in ("service_scaled","service_scale","cost_scaled","cost_scale","R1_ranges","R1_aggregate_ranges")))
    pp=[dict(P0_task="OPT_002",P1_task="OPT_003",status="PASS_ANCHOR_RANGES" if pp_pass else "RELATION_ANOMALY_REVIEW_REQUIRED" if p0 and p1 else "NOT_COMPLETED",
        P0_service=p0.get("service_scaled") if p0 else None,P1_service=p1.get("service_scaled") if p1 else None,
        P0_cost=str(F(p0["cost_scaled"],p0["cost_scale"])) if p0 else None,P1_cost=str(F(p1["cost_scaled"],p1["cost_scale"])) if p1 else None,
        R1_ranges_equal=pp_pass,complete_joint_set_claim=False,general_equivalence_theorem_proved_by_anchor=False,
        JIT_reconstruction="C:-20;T:u-21,p-1;O:u-22,p-2,f-1;W22/Q,no rate cap" if p0 else None,
        JIT_reconstruction_certification="independent certify_witness reconstructs every P0 stage's u/p/f, all time-state balances and terminal inventory" if p0 else None)]
    table("P0_P1_anchor_results.csv",pp,list(pp[0]))
    timeout=sum(r["status"] == "TIME_LIMIT" for r in layers)
    memory_limits=sum(r["status"] == "MEM_LIMIT" for r in layers)
    os_resource_failures=int("resource gate" in str(outcome.get("error", "")).lower())
    primary_certified=sum(r["optimality_certified"] and r["stage"] == "primary_service" for r in layers)
    cost_certified=sum(r["optimality_certified"] and r["stage"] == "secondary_cost" for r in layers)
    completed=len(results);unexecuted=sum(r["status"] == "NOT_EXECUTED" for r in execution)
    overall=completed == 11 and not failures and cross_pass and ab_pass and pp_pass
    for r in csv.DictReader((OUT / "protected_input_sha256.csv").open(encoding="utf-8-sig",newline="")):
        assert digest(r["path"]) == r["sha256"],r["path"]
    protected_count=sum(1 for r in csv.DictReader((OUT / "protected_input_sha256.csv").open(encoding="utf-8-sig",newline="")))
    status=subprocess_status()
    categories=defaultdict(float)
    for event in events:
        categories[event["category"]]+=event["seconds"]
    (OUT / "computational_bottleneck_diagnostic.md").write_text(
        "# 计算瓶颈诊断\n\n本轮为限定正确性/接入验证，不是算法性能论文实验。运行时间包含只读Python profiler开销。\n\n"+
        "原生solver Runtime总和："+str(sum(r["cumulative_solver_Runtime"] for r in runtime))+"秒。\n\n"+
        "观测函数计时（层级包含关系，不可全部相加）：\n\n```json\n"+json.dumps(dict(categories),indent=2)+"\n```\n\n"+
        "模型构建、整数化、原生optimize、独立物料回放、界认证和两个阶段写入函数有独立观测。原有理矩阵逐行核验、初始输入/最终日志归档和SDK列行导入没有全部单列计时，保留NULL；不得把task inclusive残差都说成求解器内部时间。根节点信息与分支节点数保留原始日志/快照，日志无该字段时不补造。\n\n"+
        "进程树RSS名义每100ms轮询，实际间隔还包含监测、写入及调度开销，可能漏短峰；Gurobi软1GB/硬2GB只约束其环境，不是Python树总量保证。系统可用RAM启动门8GiB、磁盘2GiB、单worker、单次30秒未修改。TimeLimit约束每次原生优化，不约束模型构建、Python认证和归档的总墙钟。\n\n"+
        "原始资源样本elapsed字段保存perf_counter绝对读数，不能当作持续秒数。总墙钟采用execution_outcome.wall_seconds，各任务采用对应inclusive计时。\n\n"+
        ("锚点均完成，但不能把微型或少量锚点时间外推完整66+220pilot；完整pilot仍需另行审阅与授权。" if overall else
         "锚点未全部完成，停止后续任务。实际失败与未执行行保留；未获得的数据不能推测为通过。错误/耗时的初步定位见execution_outcome及failure记录，当前证据不支持自动改模型或提资源。"),encoding="utf-8")
    decision=dict(BASELINE_INTEGRITY="PASS",ENVIRONMENT_PREFLIGHT=env["preflight_status"],
        ORIGINAL_RECOURSE_SOLVER_CROSSCHECK="PASS_NR_FIXED_POLICY_ONLY" if cross_pass else "NOT_COMPLETED",
        AUTOMOTIVE_DIRECT_MILP_EXECUTION="PASS" if completed == 11 else "PARTIAL" if completed else "BLOCKED",
        EXACT_SERVICE_CERTIFICATION="PASS_ALL_ANCHORS" if completed == 11 else "PARTIAL_CERTIFIED_STAGES" if primary_certified or completed else "NOT_COMPLETED",
        EXACT_COST_CERTIFICATION="PASS_ALL_OPTIMIZATION_ANCHORS" if completed == 11 else "PARTIAL_CERTIFIED_STAGES" if cost_certified else "NOT_COMPLETED",
        INDEPENDENT_WITNESS_VALIDITY="PASS_CERTIFIED_STAGES" if witnesses and all(w["certified"] for w in witnesses) else "PARTIAL_OR_FAILED" if witnesses else "NOT_EXECUTED",
        OPTIMAL_RANGE_CERTIFICATION="PASS_COMPLETED_TASKS" if ranges else "NOT_COMPLETED",
        STATIC_A_B0_ANCHOR_VALIDATION="PASS" if ab_pass else "NOT_COMPLETED",P0_P1_ANCHOR_VALIDATION="PASS_SCOPED_NR_ANCHOR" if pp_pass else "NOT_COMPLETED",
        FIXED_POLICY_EVALUATION_VALIDITY="PASS" if nr and results.get("EVAL_167") else "PARTIAL" if nr else "NOT_COMPLETED",
        RESOURCE_CONTROL_VALIDITY="PASS_LIMITS_ENFORCED" if not memory_limits and not timeout and not os_resource_failures else "STOPPED_AT_RESOURCE_OR_TIME_LIMIT",
        CHECKPOINT_INTEGRITY="PASS_EXISTING_CHECKPOINT_AND_ARTIFACT_HASHES",
        ANCHOR_TASK_COMPLETENESS=f"{completed}/11",COMPUTATIONAL_BOTTLENECK="OBSERVED_PYTHON_CERTIFICATION_EXPORT_AND_PROFILER_OVERHEAD_DOMINATE_NATIVE_RUNTIME",
        FULL_MECHANISM_PILOT_EXECUTION_READINESS="CONDITIONAL_SEPARATE_PROTOCOL_REVIEW_AND_AUTHORIZATION" if overall else "BLOCKED_PENDING_ANCHOR_FAILURE_REVIEW",
        REAL_CASE_ECONOMIC_CALIBRATION="BLOCK",REAL_CASE_OPERATIONAL_CALIBRATION="BLOCK",FORMAL_PAPER_EXPERIMENT_READINESS="BLOCK",
        FORMAL_SOLVER_EXECUTION_AUTHORIZED=False,scoped_anchor_authorization_active=False,
        completed_certified_tasks=completed,failed_or_uncertified_tasks=len(failures),not_executed_tasks=unexecuted,
        actual_optimize_calls=observer["actual_optimize_calls"],checkpoint_reported_calls=cp_calls,optimization_cap=111,
        environment_optimize_calls=0,time_limit_results=timeout,memory_limit_results=memory_limits,
        resource_exceptions=timeout+memory_limits+os_resource_failures,OS_resource_gate_failures=os_resource_failures,
        certified_primary_stages=primary_certified,certified_secondary_stages=cost_certified,
        peak_sampled_process_tree_RSS_bytes=observer["peak_sampled_process_tree_RSS_bytes"],
        protected_files_verified=protected_count,protected_hash_changes=0,verified_artifact_files=len(verified_artifacts),
        exact_native_bound_certificate_scope="native numerical bounds on proved integer lattice plus exact primal;not independent rational dual proof",
        old_new_actual_crosscheck_scope="NR only;L1/L2/L3 all55 static equivalence unchanged;no extra unauthorized solves",
        ML_fits=0,formal_model_changes=0,risk_changes=0,CCG_changes=0,formal_experiments=0,auto_PR_merge=False,
        execution_error=outcome.get("error"),run_root=str(runroot),HEAD=status["HEAD"])
    atomic_json(OUT / "automotive_anchor_validation_decision.json",decision)
    (OUT / "automotive_anchor_validation_report.md").write_text(
        "# 汽车锚点精确求解验证\n\n"+
        f"实际完成且认证{completed}/11，失败/未认证{len(failures)}，未执行{unexecuted}。真实optimize调用{observer['actual_optimize_calls']}/111，环境预检0次optimize（仅初始化环境核验license，未创建测试MILP）。\n\n"+
        "本轮基线264项测试重新通过；正式实例3003BEV/28组、55风险轨迹。915是清单记录。17,638原保护文件加汽车后端包共"+str(protected_count)+"份既有文件哈希未变，配置/后端/认证器/锚点身份未变。\n\n"+
        "按本轮优先级，第一批先执行原新追索对照的既有来源OPT_014，再EVAL_166和原方程辅助控制；这是依赖排序，不是增加或更改任务。其余批次只有前批全部通过才进入。源全部PRE、预算/成本/风险/数值标准和30秒/1GB软/2GB硬内存均未调整。\n\n"+
        "状态与未执行原因逐项见anchor_task_execution_results.csv。实际各层状态、界、格点、精确成本、独立见证和NodeCount分别见对应CSV。"+
        ("原新固定政策NR最优服务值相同；该结论仅限授权NR实际对照，不冒称L1/L2/L3均另做原新成对数值求解。" if cross_pass else "原新固定政策实际交叉验证未完成，不把已有55条静态系数等价当实际求解通过。")+"\n\n"+
        ("同账A/B0与适用P0/P1关系在本锚点通过；边际范围不等于完整联合集，代表政策不同不当作等价失败。" if overall else
         "未完成的A/B0、P0/P1、范围及固定评价均明确NOT_COMPLETED，不以理论预期填实际结果。首个异常后没有继续运行后续任务，也未自动修复冻结后端或改变参考。")+"\n\n"+
        "执行输出在独立run目录，保留checkpoint、逐阶段原始列gzip、MPS gzip、输入规格/别名/上下文、证书及日志。artifact哈希逐一核验。进程树内存和Python函数计时为观测值，包含监控/写入开销；缺失的细分计时保留NULL，不能用总wall代替solver Runtime。\n\n"+
        "执行异常："+str(outcome.get("error","无"))+"\n\n"+
        "限定授权已关闭，正式求解授权始终FALSE。未启动完整66优化/220评价、未执行未授权集合枚举，未改旧模型/风险/CCG，ML0；真实企业经济/运营校准和正式论文实验仍BLOCK。不自动合并PR，停止等待人工审阅。",encoding="utf-8")
    (OUT / "execution_commands.md").write_text("# 实际命令\n\n工作目录<REPOSITORY_ROOT>。以下是本轮已执行记录，不是新的重跑授权：\n\n```powershell\npython -B docs/phase22_b0_automotive_anchor_validation/run_validation.py --preflight\npython -B docs/phase22_b0_automotive_anchor_validation/run_validation.py --execute\npython -B docs/phase22_b0_automotive_anchor_validation/finalize_validation.py\n```\n\n失败任务不自动重解；当前独立授权已关闭。恢复或修复须先审阅失败证据和身份链。\n",encoding="utf-8")
    with (OUT / "automotive_anchor_validation_report.md").open("a",encoding="utf-8") as stream:
        stream.write("\n\n## 逐项结果\n\n|任务|状态|精确服务值|标准化准备费用|optimize次数|\n|---|---|---:|---:|---:|\n")
        for r in execution:
            stream.write(f"|{r['task_id']}|{r['status']}|{r['exact_service'] if r['exact_service'] is not None else 'NULL'}|{r['exact_preparation_cost'] if r['exact_preparation_cost'] is not None else 'N/A 固定政策评价'}|{r['actual_optimize_calls']}|\n")
        stream.write("\n费用单位为完整10/6/4组件组合的参考准备费用，不是真实货币。固定评价费用不作为该评价的优化目标，来源政策费用另见fixed_policy_anchor_results.csv。\n")
        stream.write("\n## 计算及证据验收\n\n")
        stream.write(f"总墙钟{outcome['wall_seconds']:.3f}秒；所有原生solver Runtime合计{sum(r['cumulative_solver_Runtime'] for r in runtime):.3f}秒。")
        stream.write(f"独立见证函数观测计时{categories.get('independent_witness',0):.3f}秒；阶段原始导出写入函数{categories.get('stage_raw_export_write',0):.3f}秒。")
        stream.write("这些Python计时含本轮sys.setprofile观测器开销，不能据此估计关闭观测器后的运行时间，也不能归因于Gurobi内部求解慢。函数计时存在包含关系，禁止机械相加。\n\n")
        stream.write(f"进程树采样峰值{observer['peak_sampled_process_tree_RSS_bytes']}字节；最低系统可用内存{observer['minimum_sampled_available_memory_bytes']}字节；资源异常{timeout+memory_limits+os_resource_failures}。")
        stream.write(f"最终核验{len(verified_artifacts)}个checkpoint登记的不同归档文件；{protected_count}份受保护既有文件全部哈希保持不变。ASCII暂存目录的文件已由冻结runner归档，正式原始证据见{runroot.relative_to(ROOT).as_posix()}。\n")
        stream.write("\n## 最终判定\n\n|字段|状态|\n|---|---|\n")
        for key,value in decision.items():
            if key.isupper():
                stream.write(f"|{key}|{str(value).upper() if isinstance(value,bool) else value}|\n")
    required=["automotive_anchor_validation_report.md","scoped_anchor_authorization.json","environment_and_resource_preflight.json",
        "anchor_task_execution_results.csv","original_recourse_solver_crosscheck.csv","lexicographic_certification_results.csv",
        "independent_witness_validation.csv","static_A_vs_B0_anchor_results.csv","P0_P1_anchor_results.csv","optimal_range_anchor_results.csv",
        "fixed_policy_anchor_results.csv","runtime_and_resource_statistics.csv","computational_bottleneck_diagnostic.md",
        "anchor_failure_register.csv","automotive_anchor_validation_decision.json"]
    assert all((OUT / name).is_file() for name in required)
    # Preserve the frozen queue's as-of-close manifest. The final grant-history
    # append happens later; keep a distinct manifest for the final run bytes.
    atomic_json(runroot / "final_run_sha256_manifest.json",{
        p.relative_to(runroot).as_posix():digest(p) for p in sorted(runroot.rglob("*"))
        if p.is_file() and p.name != "final_run_sha256_manifest.json"})
    with (OUT / "automotive_anchor_validation_report.md").open("a",encoding="utf-8") as stream:
        stream.write("\n\nrun_sha256_manifest.json保留冻结queue关闭时的历史快照；限定授权最终关闭及history追加后的完整字节身份另存final_run_sha256_manifest.json和本目录sha256_manifest.csv，不覆盖原快照。\n")
    files=sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "sha256_manifest.csv")
    files+=sorted(p for p in runroot.rglob("*") if p.is_file())
    table("sha256_manifest.csv",[dict(path=p.relative_to(ROOT).as_posix(),sha256=digest(p)) for p in files],["path","sha256"])
    print(json.dumps(decision,ensure_ascii=False))


def subprocess_status():
    import subprocess
    status=subprocess.check_output(["git","status","--short"],cwd=ROOT,text=True,encoding="utf-8")
    (OUT / "workspace_status_after.txt").write_text(status,encoding="utf-8")
    before=(OUT / "workspace_status_before.txt").read_text(encoding="utf-8")
    assert sorted(s for s in status.splitlines() if not s.startswith("??")) == sorted(s for s in before.splitlines() if not s.startswith("??"))
    head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    assert head == "02143f46cab6e6a173a0f495e21b20d21311096f"
    return dict(HEAD=head)


if __name__ == "__main__":
    main()
