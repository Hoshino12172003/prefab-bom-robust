"""Solver-free final comparisons, protection check and evidence manifests."""
import csv
import hashlib
import json
import subprocess
import sys
from fractions import Fraction as F
from pathlib import Path
from validate_synthetic import OUT, ROOT, PREV, load, dump, rows, csv_out, sha
from independent_witness import preparation

sys.path.insert(0,str(ROOT / "src"))
from prefab_b0_parametric.backend.mapping import identity, backend_code_identity
from prefab_b0_parametric.independent_reference import reference
from prefab_b0_parametric.synthetic import GIVEN_PLANS, fixtures
from prefab_b0_parametric.verification import enumerate_reference, assignment_certificate
from prefab_b0_parametric.direct import build_direct


def main():
    auth = load(OUT / "scoped_solver_authorization.json")
    assert auth["execution_authorized"] is False
    plan = load(OUT / "frozen_execution_plan.json")
    assert identity(plan) == auth["task_plan_sha256"]
    results = rows(OUT / "task_execution_manifest.csv")
    by_id = {r["task_id"]:r for r in results}
    by_plan = {p["task_id"]:p for p in plan}
    failures = rows(OUT / "failure_register.csv")
    assert not failures and len(results) == len(plan) == 76
    assert sum(int(r["optimizer_calls"]) for r in results) == 2620
    for r in results:
        p = by_plan[r["task_id"]]
        r["effective_input_sha256"] = identity(p["case"])
        r["input_hash_scope"] = "input_sha256=PARENT_FROZEN_ORIGINAL;effective_input_sha256=APPLICABLE_MODEL_INPUT"
    csv_out("task_execution_manifest.csv",results)
    # Recheck the original exact witnesses/rows from actual files this turn.
    witnesses = exact_rows = 0
    for f in fixtures():
        enum = enumerate_reference(f.spec,f.costs,f.micro,f.profiles,f.mode)
        direct = build_direct(f.micro.network(),f.profiles,f.spec,f.costs,f.mode)
        for r in enum.references.values():
            v = assignment_certificate(direct,f.spec,r["plan"],f.micro,f.profiles,r["q"])
            assert not direct.model.audit(v)
            witnesses += 1
            exact_rows += len(direct.model.rows)
    assert (witnesses,exact_rows) == (35,10582)
    dump("original_witness_recheck.json",dict(witnesses=witnesses,exact_rows=exact_rows,passed=True,solver_calls=0))
    original = [p for p in plan if p["role"] == "ORIGINAL"]
    equivalent, consistent, static_rows = [],[],[]
    def sets_equal(a,b):
        return (a["service"] == b["service"] and a["cost"] == b["cost"]
                and sorted(json.loads(a["R1_policies"])) == sorted(json.loads(b["R1_policies"])))
    for p in original:
        instance = p["instance_id"]
        b0 = by_id[p["task_id"]]
        base = by_id[instance+"__P1"]
        base_plan = by_plan[instance+"__P1"]
        p0id = instance+"__P0"
        if p0id in by_id:
            p0 = by_id[p0id]
            p0plan = by_plan[p0id]
            assert sets_equal(p0,base)
            assert p0plan["expected_feasible_terminal_set"] == base_plan["expected_feasible_terminal_set"]
            reconstructed = 0
            for c,t,o in p0plan["expected_feasible_terminal_set"]:
                preparation(base_plan["case"],(c,t,o),({-20:c,-21:t,-22:o},{-1:t,-2:o},{-1:o}))
                reconstructed += 1
            equivalent.append(dict(instance_id=instance,applicability="Q_ONLY",P0_service=p0["service"],P1_service=base["service"],
                P0_cost=p0["cost"],P1_cost=base["cost"],R1_sets_equal=True,feasible_terminal_sets_equal=True,
                JIT_reconstructed_terminal_policies=reconstructed,status="PASS",
                feasibility_set_evidence="INDEPENDENT_EXHAUSTIVE_PROJECTION_AND_CONSTRUCTIVE_JIT;NOT_A_CLAIM_OF_SOLVER_ALL_FEASIBLE_TRAJECTORIES"))
        else:
            equivalent.append(dict(instance_id=instance,applicability="QR_P0_EXCLUDED",P0_service="",P1_service=base["service"],
                P0_cost="",P1_cost=base["cost"],R1_sets_equal="",feasible_terminal_sets_equal="",
                JIT_reconstructed_terminal_policies="",status="NOT_APPLICABLE",feasibility_set_evidence="PER_PERIOD_RATE_CONSTRAINTS;NO_Q_EQUIVALENCE_CLAIM"))
        zero = by_id[instance+"__P2_ZERO"]
        assert sets_equal(base,zero)
        consistent.append(dict(instance_id=instance,comparison="P1_VS_P2_ZERO",P1_service=base["service"],P2_service=zero["service"],
            P1_cost=base["cost"],P2_cost=zero["cost"],joint_optimum_sets_equal=True,
            status="PASS",interpretation="ALL_SIX_ADDED_RATES_ZERO;SAME_ORIGINAL_PHYSICAL_INPUTS"))
        if p["mode"] == "P2":
            consistent.append(dict(instance_id=instance,comparison="P1_VS_P2_NONZERO_ORIGINAL",P1_service=base["service"],P2_service=b0["service"],
                P1_cost=base["cost"],P2_cost=b0["cost"],joint_optimum_sets_equal=sorted(json.loads(base["R1_policies"])) == sorted(json.loads(b0["R1_policies"])),
                status="PASS_INDEPENDENT_EXPOSURE_ACCOUNTING",interpretation="SAME_BUDGET_WITH_NONZERO_FEES_CAN_REDUCE_SERVICE;EQUALITY_NOT_REQUIRED"))
        a = by_id[instance+"__STATIC_A"]
        ap = by_plan[instance+"__STATIC_A"]
        assert F(a["service"]) >= F(b0["service"])
        assert set(map(tuple,p["expected_feasible_terminal_set"])) <= set(map(tuple,ap["expected_feasible_terminal_set"]))
        reachable = {str(x):str(x) in p["expected_min_cost_by_terminal"] for x in json.loads(a["R1_policies"])}
        same_cost = {str(x):(str(x) in p["expected_min_cost_by_terminal"] and
                         F(p["expected_min_cost_by_terminal"][str(x)]) == F(a["cost"]))
                     for x in map(tuple,json.loads(a["R1_policies"]))}
        # Keys in minimum-cost dictionaries are Python tuple strings.
        reachable = {str(tuple(x)):str(tuple(x)) in p["expected_min_cost_by_terminal"] for x in json.loads(a["R1_policies"])}
        static_rows.append(dict(instance_id=instance,B0_mode=p["mode"],A_service=a["service"],B0_service=b0["service"],
            A_cost=a["cost"],B0_cost=b0["cost"],A_R1=a["R1_policies"],B0_R1=b0["R1_policies"],
            service_upper_bound_pass=True,terminal_feasible_projection_inclusion=True,
            A_optima_reachable_in_B0=json.dumps(reachable),A_optima_reconstructable_at_same_minimum_cost=json.dumps(same_cost),
            account="SAME_COST_RISK_RECOURSE_BUDGET;P2_NODE_EXPOSURE_BINDING_RELAXED",
            feasible_set_evidence="INDEPENDENT_FINITE_ENUMERATION_AND_B0_TO_A_EMBEDDING;REAL_SOLVER_R1_CERTIFICATES"))
    csv_out("P0_P1_equivalence_results.csv",equivalent)
    csv_out("P1_P2_consistency_results.csv",consistent)
    csv_out("static_A_vs_B0_results.csv",static_rows)
    fixed = []
    template = original[4]["case"]
    old_given = {r["trajectory_id"]:r for r in rows(PREV / "given_trajectory_review.csv")}
    for key,record in GIVEN_PLANS.items():
        from copy import deepcopy
        case = deepcopy(template)
        case["mode"] = "P1" if key == "V14" else "P2"
        if key == "V16":
            case["costs"]["alpha"] = case["costs"]["beta"] = "0"
            case["costs"]["charges"] = [dict(state=s,rate="1/2" if s == "T" else "0") for s in ("C","T","O","U","WIP","V")]
        x = (record["policy"].C,record["policy"].T,record["policy"].O)
        expected = preparation(case,x,record["plan"].mappings())
        assert expected["exposure"] == record["exposure"]
        assert str(expected["cost"]) == old_given[key]["expected_cost"]
        fixed.append(dict(trajectory_id=key,scope="GIVEN_TRAJECTORY_NOT_OPTIMALITY_INSTANCE",policy=json.dumps(x),
            events=json.dumps(record["plan"].mappings()),exposure=json.dumps(expected["exposure"]),
            exact_cost=str(expected["cost"]),material_time_cost_checks="PASS",legal_JIT_preserved=key == "V14",solver_calls=0))
    csv_out("fixed_trajectory_validation.csv",fixed)
    for r in rows(OUT / "protected_input_sha256.csv"):
        assert sha(Path(r["path"])) == r["sha256"],r["path"]
    assert backend_code_identity() == auth["backend_code_sha256"]
    expected_head = load(OUT / "baseline_gate.json")["HEAD"]
    assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip() == expected_head
    (OUT / "workspace_status_after.txt").write_text(subprocess.check_output(["git","status","--short"],cwd=ROOT,text=True,encoding="utf-8"),encoding="utf-8")
    before = (OUT / "workspace_status_before.txt").read_text(encoding="utf-8")
    after = (OUT / "workspace_status_after.txt").read_text(encoding="utf-8")
    assert sorted(l for l in before.splitlines() if not l.startswith("??")) == sorted(l for l in after.splitlines() if not l.startswith("??"))
    # Verify all backend hashes and recorded parameter-setting evidence.
    backend_artifacts = 0
    for r in results:
        directory = ROOT / r["artifact_directory"]
        for name,expected in load(directory / "sha256_manifest.json").items():
            assert sha(directory / name) == expected
            backend_artifacts += 1
        log = (directory / "solver.log").read_text(encoding="utf-8",errors="replace")
        for key,value in load(PREV / "solver_execution_config.json")["gurobi_parameters"].items():
            assert "Set parameter "+key+" to value "+str(value).lower().replace("e-09","e-09") in log
    progress = load(OUT / "execution_progress.json")
    env = load(OUT / "solver_environment_preflight.json")
    runtime = rows(OUT / "runtime_and_resource_statistics.csv")
    decision = dict(
        BASELINE_INTEGRITY="PASS",REAL_GUROBI_SDK_VALIDITY="PASS",LICENSE_VALIDITY="PASS",MINIMUM_MILP_VALIDITY="PASS",
        DIRECT_MILP_EXECUTION_VALIDITY="PASS",SYNTHETIC_INSTANCE_COMPLETENESS="PASS_19_OF_19",
        EXACT_SERVICE_CERTIFICATION="PASS",EXACT_COST_CERTIFICATION="PASS",INDEPENDENT_WITNESS_VALIDITY="PASS",
        OPTIMAL_SET_CERTIFICATION="PASS_FULL_R1_JOINT_SETS_AND_R0_R1_COORDINATE_RANGES",
        P0_P1_EQUIVALENCE_VALIDATION="PASS_17_Q_INSTANCES;2_QR_NOT_APPLICABLE",
        P1_P2_CONSISTENCY_VALIDATION="PASS_19_ZERO_TIME_COST_COMPARISONS_AND_2_NONZERO_ORIGINALS",
        STATIC_A_B0_RELAXATION_VALIDATION="PASS_19_SAME_ACCOUNT_COMPARISONS",FIXED_TRAJECTORY_VALIDATION="PASS_2_OF_2",
        SYNTHETIC_MODEL_CORRECTNESS="PASS_WITHIN_FROZEN_SYNTHETIC_SCOPE",
        MECHANISM_PILOT_READINESS="CONDITIONAL_REQUIRES_SEPARATE_PROTOCOL_AND_USER_AUTHORIZATION",
        REAL_CASE_ECONOMIC_CALIBRATION="BLOCK",REAL_CASE_OPERATIONAL_CALIBRATION="BLOCK",
        FORMAL_PAPER_EXPERIMENT_READINESS="BLOCK",FORMAL_SOLVER_EXECUTION_AUTHORIZED=False,
        synthetic_scoped_authorization_active=False,original_instances_passed=19,given_trajectories_passed=2,
        completed_model_tasks=76,original_selected_model_tasks=19,applicable_comparator_model_tasks=57,
        model_optimizer_calls=2620,original_selected_model_optimizer_calls=449,comparator_optimizer_calls=2171,
        minimum_environment_optimizer_calls=1,total_actual_optimizer_calls=2621,
        model_lexicographic_optimization_calls=152,model_R0_coordinate_calls=456,model_R1_coordinate_calls=456,
        model_joint_policy_feasibility_calls=1556,certification_failures=0,resource_exceptions=0,
        certified_feasible_stage_witnesses=len(rows(OUT / "independent_witness_validation.csv")),
        ordinary_joint_policy_INFEASIBLE_exclusions=2620-len(rows(OUT / "independent_witness_validation.csv")),
        raw_solver_environment_initializations=77,raw_solver_models=77,
        model_batch_wall_seconds=progress["elapsed_wall_seconds"],
        cumulative_model_solver_seconds=sum(float(r["cumulative_solver_seconds"]) for r in runtime),
        sampled_peak_process_RSS_bytes=max(progress["peak_sampled_process_RSS_bytes"],env["peak_observed_process_memory_bytes"]),
        memory_scope="SOLVER_LIMITS_ARE_NOT_A_TOTAL_PROCESS_MEMORY_GUARANTEE;RSS_SAMPLED_AT_50MS",
        original_protected_files_verified=11766,total_protected_files_verified=len(rows(OUT / "protected_input_sha256.csv")),
        protected_hash_changes=0,backend_artifacts_hash_verified=backend_artifacts,
        original_witnesses_rechecked=35,original_exact_constraint_rows_rechecked=10582,
        baseline_tests_passed=163,formal_model_modifications=0,original_data_modifications=0,
        uncertainty_modifications=0,CCG_modifications=0,ML_fits=0,formal_experiments=0,
        original_reference_answers_modified=0,auto_PR_merge=False)
    dump("synthetic_solver_validation_decision.json",decision)
    text = f"""# Phase 2.2 B0合成精确求解验证

本轮为模型正确性验证，非正式论文实验、非汽车完整案例实证。原冻结后端、模型输入、参考答案、163项测试和保护文件均核验通过后，建立本轮独立授权；Gurobi13.0.1及许可证、整数最小MILP真实预检通过。此前授权记录保持false且未修改。

## 实际完成与计数

- 原始19个实例全部通过，2条给定轨迹全部通过；35见证/10,582原精确约束行再次复核。
- 共76个真实模型任务：19个原选定模型＋57个适用对照。对照为17个P0/Q、2个原P2的P1基础费用控制、19个P2零时间成本控制、19个静态A；没有新增数值情景水平。
- 真实optimize共2,621次：独立环境预检1次、原19模型449次、对照2,171次。模型任务中主/次词典序152次、R0范围456次、R1范围456次、联合政策逐点可行性1,556次。
- 认证失败0、资源异常0。联合盒中的INFEASIBLE为正常排除，非失败样本；没有把超时或未认证结果当不可行。
- 模型批次wall={decision['model_batch_wall_seconds']:.3f}秒，累计求解器Runtime={decision['cumulative_model_solver_seconds']:.3f}秒；不同计时口径不可混用。采样峰值RSS={decision['sampled_peak_process_RSS_bytes']/2**20:.2f}MiB，50ms采样可能漏掉更短峰值。

## 精确性证据

服务和费用分别优化；固定已认证整数服务值，再最小化同一准备费用账户。非整数费用按冻结LCM缩放并以精确整数等式固定，未用epsilon或容差定义成本相等。所有可行阶段见证经原有理行零残差检查及独立累计物料/时间/费用核验；独立核验代码不调用模型构造器、原回放、原成本函数或旧DP。源输入、参考值、模型身份、SDK上下界/状态及独立有限枚举共同认证，非仅依赖OPTIMAL标签。

R0/R1各有六次坐标界；每个模型还扫描整个冻结终端政策盒，确认完整R1联合政策集。R0仅独立穷尽投影及真实求解范围核验，不宣称以六个边际界证明完整联合集合。时间轨迹差异不计作不同终端政策。V15仍有T1/OEM两个等服务等费政策，未用代表规则制造位置优势。

## 模型关系

17个适用Q实例P0/P1服务、费用、R1完全一致，独立枚举终端可行域相同且所有P0端点有合法JIT重构；V20/V21存在每期速率限制，不作P0等价主张。19个零新增时间费用P1/P2对照一致。V17原P2管道费用使准备费从3变为5；V21原P2的T1暴露费在同预算2下使保障服务从2变为1，均为预先冻结输入产生的结果。

19个同口径静态A比较均满足V_A≥V_B0。V07短窗口下A=1、B0=0；V21的每期速率/节点暴露及预算约束下A=2、B0=1。P2静态A保留同一扩展暴露费用账户，放松节点暴露与形成时间的绑定；不得将这一松弛说成企业可免费持有。A最优政策的可达性及同最小费用重构逐政策记录于static_A_vs_B0_results.csv。

V14保留合法OEM JIT、节点暴露0且管道暴露20/1/1。V16给定提前轨迹有T1暴露1、费用3/2；它是轨迹核验，不是另一个最优性实例。没有引入最低驻留期或虚构日历。

## 数据、资源与身份保护

原11,766份既有保护文件及后端验收包共{decision['total_protected_files_verified']:,}份文件哈希未变，Git HEAD保持{expected_head}，原工作区已有修改保持不变。冻结Threads1、Seed0、TimeLimit30秒、SoftMemLimit1GB、MemLimit2GB及全部容差未变。内存限制约束Gurobi环境，不保证Python进程绝对内存。原始日志、每阶段MPS、完整列见证、轨迹、上下界、状态、精确审计和哈希全部保留。

为兼容Windows日志路径，实际求解使用独立短ASCII目录；关闭环境/模型后复制到本报告下solver_artifacts，逐文件SHA一致才移除暂存。无证据丢弃。环境预检独立保存，不混入19例。task_execution_manifest同时保留原输入哈希与适用模型输入哈希，零费用控制不覆盖原实例。

## 结论与边界

合成模型正确性在本冻结域内PASS；缓冲机制pilot仅条件性具备进入另行协议设计的依据。真实案例经济/运营校准及正式论文实验仍BLOCK，不能从微型验证推出产业经济结论或C&CG提速。未修改Phase2.2、BOM、不确定集、L1/L2/L3、正式C&CG或旧参考答案，ML fits=0。

本轮限定授权已自动关闭；正式求解授权始终FALSE。停止等待人工审阅，不自动继续实验或合并PR。完整20项状态见synthetic_solver_validation_decision.json。
"""
    (OUT / "synthetic_solver_validation_report.md").write_text(text,encoding="utf-8")
    (OUT / "execution_commands.md").write_text("""# 实际执行记录

工作目录：`<REPOSITORY_ROOT>`。以下为本轮已经完成的命令，不是再次执行授权：

```powershell
python -B docs/phase22_b0_synthetic_solver_validation/validate_synthetic.py --baseline-gate
python -B docs/phase22_b0_synthetic_solver_validation/validate_synthetic.py --environment-preflight
python -B docs/phase22_b0_synthetic_solver_validation/validate_synthetic.py --freeze-plan
python -B docs/phase22_b0_synthetic_solver_validation/validate_synthetic.py --execute-plan
python -B docs/phase22_b0_synthetic_solver_validation/finalize_results.py
```

执行授权已撤销，--execute-plan再次调用会拒绝。环境阶段也不能在原目录重复运行：独立暂存目录及归档目录防覆盖。重跑须另行授权、新输出目录及重新身份核验，不覆盖本轮证据。
""",encoding="utf-8")
    staging = Path(env["actual_staging_root"])
    assert staging.exists() and not list(staging.iterdir())
    staging.rmdir()
    dump("archive_integrity.json",dict(archives_complete=True,staging_files_remaining=0,
        removed_empty_run_directory=str(staging),protected_hash_changes=0))
    # Hash all outputs including raw model exports; this list deliberately excludes itself.
    files = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "sha256_manifest.csv")
    csv_out("sha256_manifest.csv",[dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p)) for p in files])
    print(json.dumps(decision,ensure_ascii=False))


if __name__ == "__main__":
    main()
