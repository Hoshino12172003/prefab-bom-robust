"""Freeze actual independent acceptance evidence and19 future solver tasks."""
import csv
import hashlib
import json
import sys
from fractions import Fraction as F
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
PREV = ROOT / "docs/phase22_b0_parametric_prototype"
sys.path.insert(0,str(ROOT / "src"))
from prefab_b0_parametric.synthetic import fixtures
from prefab_b0_parametric.direct import build_direct
from prefab_b0_parametric.static_a import build_static_a
from prefab_b0_parametric.independent_reference import reference
from prefab_b0_parametric.verification import enumerate_reference,assignment_certificate
from prefab_b0_parametric.backend.mapping import compile_model,identity,bounded_policy_box,backend_code_identity
from prefab_b0_parametric.backend.protocol import solver_config


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text(name,value):
    with (OUT / name).open("x",encoding="utf-8") as stream:
        stream.write(value.strip()+"\n")


def csv_out(name,records):
    with (OUT / name).open("x",encoding="utf-8-sig",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)


def dump(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,default=str)


def main():
    cases = json.loads((PREV / "synthetic_instances.json").read_text(encoding="utf-8"))
    assert len(cases) == 19
    tasks,mapping,references,static_results,packets = [],[],[],[],[]
    witnesses = row_checks = calls = 0
    backend_hash = backend_code_identity()
    for case in cases:
        f = next(f for f in fixtures() if f.id == case["case_id"])
        independent = reference(case)
        old = enumerate_reference(f.spec,f.costs,f.micro,f.profiles,f.mode)
        assert independent["value"] == f.expected_service and independent["cost"] == f.expected_cost
        assert independent["R1"] == tuple((p.C,p.T,p.O) for p in f.expected_policies)
        assert independent["R0"] == tuple((p.C,p.T,p.O) for p in old.service_optimal)
        assert independent["feasible_trajectories"] == old.feasible_plans
        direct = build_direct(f.micro.network(),f.profiles,f.spec,f.costs,f.mode)
        compiled = compile_model(direct.model)
        expected = dict(service_scaled=independent["value"]*compiled["objectives"][0]["scale"],
            cost_scaled=int(independent["cost"]*compiled["objectives"][1]["scale"]),R1=independent["R1"],
            R0_ranges={"x_"+k:v for k,v in independent["R0_ranges"].items()},
            R1_ranges={"x_"+k:v for k,v in independent["R1_ranges"].items()})
        for x,record in old.references.items():
            values = assignment_certificate(direct,f.spec,record["plan"],f.micro,f.profiles,record["q"])
            assert direct.model.audit(values) == []
            witnesses += 1;row_checks += len(direct.model.rows)
        references.append(dict(case_id=f.id,scope="SYNTHETIC_VERIFICATION_ONLY",independent_method=independent["method"],
            optimal_service=independent["value"],optimal_cost=str(independent["cost"]),R0=dump(independent["R0"]),R1=dump(independent["R1"]),
            feasible_trajectories=independent["feasible_trajectories"],reference_matches_original=True,
            production_helpers_or_model_builder_used=False))
        static = reference(case,static_a=True)
        static_results.append(dict(case_id=f.id,B0_mode=f.mode,B0_service=independent["value"],A_service=static["value"],
            B0_cost=str(independent["cost"]),A_cost=str(static["cost"]),A_R1=dump(static["R1"]),B0_R1=dump(independent["R1"]),
            A_R1_reconstructable_at_same_min_cost=dump({str(x):(x in independent["records"] and independent["records"][x]["cost"] == static["cost"]) for x in static["R1"]}),
            relaxation_check=static["value"] >= independent["value"],cost_scope="SAME_ACCOUNT_WITH_EXPOSURE_CONSTRAINT_RELAXATION_FOR_P2"))
        planned = 14+len(bounded_policy_box(compiled))
        calls += planned
        applicability = ("P2 selected;P0/P1 are not same-cost substitutes;zero-charge consistency variants separately registered" if f.mode == "P2" else
                         "P1 selected;P0 same-base comparison only underQ;P2_ZERO is supplementary")
        if f.spec.production_rate is not None or f.spec.transport_rate is not None:
            applicability += ";P0_NOT_APPLICABLE_QR"
        tasks.append(dict(task_id=f.id,scope="SYNTHETIC_VERIFICATION_ONLY",input_sha256=identity(case),
            original_fixture_file_sha256=sha(PREV / "synthetic_instances.json"),original_hand_reference_sha256=sha(PREV / "hand_calculated_reference_results.csv"),
            model_version="b0-direct-backend-0.1",selected_mode=f.mode,applicable_formulations=applicability,
            model_sha256=compiled["model_sha256"],backend_code_sha256=backend_hash,independent_reference_sha256=identity(expected),
            expected_service=independent["value"],expected_cost=str(independent["cost"]),expected_R0=dump(independent["R0"]),expected_R1=dump(independent["R1"]),
            expected_R0_ranges=dump(independent["R0_ranges"]),expected_R1_ranges=dump(independent["R1_ranges"]),
            reference_source="UNCHANGED_HAND_CSV+NEW_STDLIB_UNIT_PATH_CUMULATIVE_ORACLE",
            certificate="OPTIMAL_ZERO_GAP+INTEGER_LCM_FIXED_LEVELS+EXACT_ORIGINAL_ROWS+INDEPENDENT_SET_MATCH",
            independent_checks="BOM,time,nonanticipativity,flowcost,exposure,lockedL1,L2/L3,deadlines,R0/R1",
            failure_rule="STOP_ON_FIRST_MISMATCH_OR_UNCERTIFIED_STATUS;KEEP_RAW_EVIDENCE;NEVER_EDIT_REFERENCE",
            coordinate_optimization_calls=12,primary_secondary_calls=2,joint_feasibility_probes=len(bounded_policy_box(compiled)),
            maximum_planned_solver_calls=planned,execution_authorized=False))
        packets.append(dict(task_id=f.id,input=case,input_sha256=identity(case),original_model=compiled["original"],expected=expected,
                            model_sha256=compiled["model_sha256"],independent_reference_sha256=identity(expected)))
        for variable in compiled["variables"]:
            original = compiled["original"]["variables"][variable["source_name"]]
            mapping.append(dict(task_id=f.id,kind="VARIABLE",source_name=variable["source_name"],solver_name=variable["solver_name"],
                integer=True,source_stage=variable["stage"],rational_scale="1",source_expression=dump(original),
                mapped_terms="NULL",mapped_rhs="NULL",mapped_lb=str(variable["lb"]),mapped_ub=variable["ub"] if variable["ub"] is not None else "UNBOUNDED",
                sense="DOMAIN",meaning="exact integer domain ceilLB/floorUB;aliases retained in witness"))
        for row,original in zip(compiled["rows"],compiled["original"]["rows"]):
            mapping.append(dict(task_id=f.id,kind="CONSTRAINT",source_name=row["source_name"],solver_name=row["solver_name"],
                integer="INTEGER_COEFFICIENT_ROW",source_stage="PRE_OR_SCENARIO_POST_BY_SOURCE_PREFIX",rational_scale=str(row["scale"]),
                source_expression=dump(original["expression"]),mapped_terms=dump(row["terms"]),mapped_rhs=row["rhs"],mapped_lb="NULL",mapped_ub="NULL",
                sense=row["sense"],meaning="positive LCM scaling;constant moved to RHS;no discarded BOM/risk/stock rows"))
        for i,(objective,original) in enumerate(zip(compiled["objectives"],compiled["original"]["objectives"])):
            mapping.append(dict(task_id=f.id,kind="OBJECTIVE",source_name="SERVICE" if i == 0 else "PREPARATION_COST",solver_name="objective_layer_"+str(i+1),
                integer="INTEGER_OBJECTIVE_LATTICE",source_stage="SHARED_MASTER",rational_scale=str(objective["scale"]),
                source_expression=dump(original["expression"]),mapped_terms=dump(objective["terms"]),mapped_rhs="CONSTANT="+str(objective["constant"]),
                mapped_lb="NULL",mapped_ub="NULL",sense=objective["sense"],meaning="separate solve and exact equality fixing;never weighted sum"))
    assert witnesses == 35 and row_checks == 10582
    csv_out("synthetic_solver_task_manifest.csv",tasks)
    csv_out("solver_variable_constraint_mapping.csv",mapping)
    csv_out("independent_reference_review.csv",references)
    csv_out("static_A_comparison.csv",static_results)
    text("frozen_solver_inputs.json",json.dumps(packets,ensure_ascii=False,indent=2))
    config = solver_config()
    text("solver_execution_config.json",json.dumps(config,ensure_ascii=False,indent=2))
    authorization = dict(execution_authorized=False,authorized_scope="ONLY_19_FROZEN_SYNTHETIC_TASKS_IF_LATER_EXPLICITLY_AUTHORIZED",
        allowed_model_sha256=[t["model_sha256"] for t in tasks],
        allowed_reference_sha256={t["model_sha256"]:t["independent_reference_sha256"] for t in tasks},
        backend_code_sha256=backend_hash,solver_config_sha256=identity(config),automatic_grant_supported=False)
    text("execution_authorization.json",json.dumps(authorization,ensure_ascii=False,indent=2))
    for name,content in DOCUMENTS.items():
        text(name,content)
    audits = []
    for i,(module,equation,code,check,limits) in enumerate(MATH_ROWS,1):
        audits.append(dict(item=i,model_module=module,equation=equation,code=code,
            implementation="UNCHANGED_ORIGINAL_PROTOTYPE_SPEC;NEW_BACKEND_TRANSLATES_ONLY",independent_evidence=check,
            issue="NO_COUNTEREXAMPLE_FOUND_IN_SCOPED_REVIEW",result="PASS_SCOPED",limitations=limits))
    csv_out("mathematical_constraint_audit.csv",audits)
    diagnostics = [dict(test_id="D01",kind="NEW_SYNTHETIC_DIAGNOSTIC",definition="V05pre/micro,NRonly;service1,mincost1,C-onlyR1",
                        expected="same-service differentcosts separated",replaces_original=False),
                   dict(test_id="D02",kind="NEW_SYNTHETIC_DIAGNOSTIC",definition="V15template;beta=1/1000000000,B=2;T1cost1,OEMcost1+1e-9",
                        expected="onlyT1isR1;scaledcosts differby1",replaces_original=False)]
    diagnostics += [dict(test_id="D03_W"+str(w),kind="NEW_SYNTHETIC_PROJECTION",definition=f"W={w},Ncap2,Cpre=Fpre2,B6,postcap2,D2,due3",
                         expected="P0endpointandP1unitpathdomains,V,G,R0,R1equal;JITreconstructable",replaces_original=False) for w in (19,20,21,22,23)]
    diagnostics += [dict(test_id="D04_ZERO_"+c["case_id"],kind="NEW_ZERO_EXPOSURE_COST_PAIR",definition=c["case_id"]+"template;P1base vsP2sixexplicitzerorates",
                         expected="samefeasiblepolicyprojection,V,G,R0,R1;originalcaseunchanged",replaces_original=False) for c in cases]
    csv_out("additional_diagnostic_test_register.csv",diagnostics)
    text("baseline_witness_recheck.json",json.dumps(dict(original_tests=54,optimum_instances=19,given_plans=2,
        reproduced_witnesses=witnesses,reproduced_exact_rows=row_checks,independent_references_matched=19,
        old_reference_independence="PARTIAL_SHARED_REPLAY_AND_COST_HELPERS",new_reference_independence="STDLIB_RAW_INPUTS_ONLY_NO_PRODUCTION_HELPERS",
        original_reference_files_modified=False),indent=2))
    text("test_environment_note.json",json.dumps(dict(initial_combined_test_run="132passed;2setupErrors",
        error="WinError5 in pytest's preexisting <USER_HOME>/AppData/Local/Temp/pytest-of-LOCAL_USER during os.scandir",
        exact_external_cause="UNKNOWN_PERMISSION_OR_ACCESS_STATE;NO_PROCESS_OR_SECURITY_SOFTWARE_CAUSE_ASSERTED",
        resolution="Only new tests stopped depending on unnecessary tmp_path;authorization-denial tests use verified uncreated paths",
        OS_permissions_changed=False,prior_results_overwritten=False,solver_called=False),ensure_ascii=False,indent=2))
    decision = dict(task="Phase2.2 B0 Parametric Prototype Independent Acceptance and Direct MILP Backend Implementation",
        date="2026-12-01",BASELINE_INTEGRITY="PASS_PREVIOUS_HASHES_AND_54_TESTS_RECHECKED",
        INDEPENDENT_REFERENCE_VALIDITY="PASS_NEW_STDLIB_UNIT_PATH_AND_CUMULATIVE_FLOW_ORACLE_FOR_SYNTHETIC_DOMAIN",
        MATHEMATICAL_FORMULATION_VALIDITY="PASS_SCOPED_STATIC_AUDIT_AND_SYNTHETIC_CHECKS",
        DIRECT_MILP_BACKEND_IMPLEMENTATION="PASS_IMPLEMENTED_MOCK_TESTED_REAL_SDK_UNTESTED",
        VARIABLE_CONSTRAINT_MAPPING="PASS_EXACT_RATIONAL_TO_INTEGER_MAPPING",
        LEXICOGRAPHIC_OBJECTIVE_VALIDITY="PASS_SEPARATE_LAYERS_AND_EXACT_SCALED_EQUALITIES",
        OPTIMAL_SET_VALIDATION_READINESS="PASS_R0_R1_RANGES_AND_FULL_SYNTHETIC_POLICY_BOX_PROBES",
        P0_P1_EQUIVALENCE_READINESS="PASS_Q_ONLY_WITH_JIT_RECONSTRUCTION;QR_EXCLUDED",
        P1_P2_CONSISTENCY_READINESS="PASS_ZERO_ADDED_COST_AND_QR_EXPOSURE_TESTS",
        STATIC_A_B0_COMPARABILITY="PASS_SAME_ACCOUNT_RELAXATION;P2_EXPOSURE_RELAXATION_EXPLICIT",
        SYNTHETIC_SOLVER_PROTOCOL_FROZEN="PASS_19_ORIGINAL_TASKS_UNCHANGED",
        SYNTHETIC_SOLVER_EXECUTION_READINESS="CONDITIONAL_READY_FOR_EXPLICIT_AUTHORIZATION_AND_REAL_ENVIRONMENT_GATES",
        REAL_CASE_ECONOMIC_CALIBRATION="BLOCK",REAL_CASE_OPERATIONAL_CALIBRATION="BLOCK",
        FORMAL_PAPER_EXPERIMENT_READINESS="BLOCK",SOLVER_EXECUTION_AUTHORIZED=False,
        baseline_protected_files=11734,protected_existing_files=11766,prior_package_files_verified=31,
        original_core_and_reference_files_modified=0,new_reference_matches=19,reproduced_witnesses=35,reproduced_exact_rows=10582,
        frozen_solver_tasks=19,original_given_trajectories=2,new_diagnostic_cases_registered=len(diagnostics),
        solver_task_maximum_calls=calls,solver_task_worst_case_time_limit_seconds=30*calls,
        resource_estimate_scope="Upper sum ofpercalllimits,not predicted runtime;memory limits solverenvironmentonly",
        backend_code_sha256=backend_hash,config_sha256=identity(config),mapping_rows=len(mapping),
        mathematical_counterexample_found=False,old_reference_independence_gap_remedied=True,
        real_SDK_imports=0,Gurobi_environment_initializations=0,Gurobi_model_instances=0,Gurobi_API_calls=0,
        real_optimize_calls=0,other_solver_calls=0,ML_fits=0,formal_experiments=0,
        mock_results_are_model_performance_claims=False,formal_Phase22_changes=0,risk_changes=0,BOM_changes=0,CCG_changes=0,
        PR_auto_merge=False,stop_state="READY_FOR_HUMAN_ACCEPTANCE_AND_SEPARATE_SOLVER_AUTHORIZATION")
    text("backend_acceptance_decision.json",json.dumps(decision,ensure_ascii=False,indent=2))
    print(dump(dict(tasks=19,maximum_future_optimizer_calls=calls,mapping_rows=len(mapping),independent_reference_matches=19,
                    original_witnesses=witnesses,original_exact_rows=row_checks,authorization=False)))


MATH_ROWS = [
    ("变量和整数域","u,p,f,I,K,y,x,H>=0 integer","schema.py;linear.py;direct.py", "54原测试+新单位路径枚举+SDK整数类型mock", "本版不接受连续列进入整数目标格认证"),
    ("上下界","lb<=v<=ub;integerceilLB/floorUB","direct.py;backend/mapping.py", "原始有理界回放、缩放符号/常数及非法域测试", "不放宽源库存或SKU/组上界"),
    ("初始与新增库存","RSP-C普通电池信用0;T0/O0仅注入一次","direct.py:build_direct;phase22.py", "原普通库存/历史流/外部电池信用拒绝测试", "非电池背景库存保留；无新增真实运营校准"),
    ("完整组件kit","b=(10,6,4),1kit->1Pack","schema.py;preparation.py", "原XLSB及逐组件缺料V06", "不是单颗Cell；未借用USD/kWh"),
    ("BOM消耗","I_i=b_iC;consume b_ip;post all recipes","direct.py;independent_reference.py", "完整发动机分支负例、组件配齐与独立路径", "微型Oracle只适用已声明的单电池链；完整Direct保留全部源BOM"),
    ("生产及上游提前期","u_s at s+20; p_s at s+1","preparation.py;direct.py", "W19/20/21/22/23；单位路径时间逻辑", "固定提前期；不允许藏入延长WIP"),
    ("运输提前期","f_s at s+1","direct.py;independent_reference.py", "V08及未到达不得计O的拒绝测试", "不引入固定发车日历"),
    ("揭示边界","all positive starts+lead<=0;pipelines0at0","direct.py;preparation.py", "V14JIT及跨tau/资格负例", "0-minus是事件先后，不是epsilon费用或最低驻留"),
    ("库存非负","balance I>=0 after sameevent arrivals","direct.py;linear.py", "精确行回放和累计独立流量不等式", "真实安全库存可能导致不可追索；不赋Q=0"),
    ("WIP和在途","HU=20N;HWIP=P;HV=F;node/pipelineexclusive","direct.py;independent_reference.py", "V14/V16/V17轨迹与逐单位持续时间计算", "谱系等价时间相加，不等于把不同物料体积或本金相加"),
    ("专用准备配额","N<=S;biN<=Si;P<=Cpre;F<=Fpre;QRperperiodoptional","direct.py;schema.py", "V06,V09,V10,V19,V20,V21", "研究配额不是企业剩余产能/运力；P0排除QR"),
    ("标准化准备成本","G0=N+alphaP+betaF","direct.py;independent_reference.py", "新参考直接按单位路线计价，不调用cost_ledger", "归一化完整kit参考，不是真实美元或同时计终端总值"),
    ("节点持有","Hn=sum_negativeperiods In;hnHn","direct.py;independent_reference.py", "给定早完工及QR必要暴露、零新增费一致性", "合法JIT可节点H=0，不强造正持有费"),
    ("管道占资","G2=G0+sum scenario_hnHn","schema.py;direct.py", "六显式率、重复率拒绝、V17及LCM20", "情景收费，不是真实融资/WACC/资本本金重复购买"),
    ("非预见性","one shared preblock;post indexedbyomega","direct.py", "共享PRE列与独立POST段检查", "两阶段假设是tau后揭示完整轨迹，不是多阶段逐期学习"),
    ("追索衔接","x=terminal(pre);T/O initial;C notfreeavailable","direct.py", "35见证10582行重验；完整非电池分支留存", "真实案例未建立新数值求解实验"),
    ("L1累计放行","K=floor(gammaC);bi(Kt-Kprev)","direct.py;independent_reference.py", "C3/C4floor边界和篡改释放检测", "保持预置组件累计放行，不改为Cellreceipts"),
    ("L2生产风险","sum q_prod<=cap_prod*factorL2","direct.py;independent_reference.py", "V12及原始有理数行精确缩放", "整数有效能力由约束自然floor；不改原风险因子"),
    ("L3运输风险","sum q_trans<=cap_trans*factorL3","direct.py;independent_reference.py", "V13及静态A同一追索", "运输费用不与运输能力或提前期混同"),
    ("两层目标","maxZ;fixZ=Vstar;minG;fixscaledG=Jstar","backend/runtime.py;mapping.py", "近似费用差1e-9仍区分；R0/R1及全盒联合政策mock", "OPTIMAL状态与容差不单独构成数学全局证明；微型独立枚举另核"),
]


DOCUMENTS = {
"independent_prototype_acceptance.md": r"""
# Phase2.2 B0独立原型验收

本轮保留原模型、研究问题及条件性目标A。允许开发后端，**不允许真实SDK导入/环境/模型/API/optimize执行**。真实经济、运营校准和正式论文实验仍BLOCK；不再据此阻止明确假设下的参数化原型。

## 1. 实际恢复证据

已核验原保护11,734项及前包31个产物（含原8个源码和旧测试）哈希，合计保护11,766份既有文件。原54项测试重新运行通过，19优化微型、2给定轨迹未替换，35见证/10,582精确行重新计算而非复制摘要。原目录及正式Phase2.2文件全部保持原哈希；新后端只增加独立命名空间文件、新测试和本目录。分支/HEAD见baseline_identity.json。

逐项数学审查20项见mathematical_constraint_audit.csv。原规格未发现影响当前合成域结论的数学反例；此结论是有明确零开盘、固定20/1/1、无跨tau、同事件合格、专用资源、非负收费假设的静态/微型验收，不是实际企业校准或完整3003车案例精确求解认证。

## 2. 参考独立性缺口及补强

原verification.py没有调用build_direct，但调用preparation.replay、cost_ledger、structural_bounds等生产函数。故不能把原参考称为完全独立的数学实现；共同错误仍可能漏检。此为验证独立性缺口，不是已发现原19答案错误。

新增independent_reference.py只导入collections/fractions/itertools，读取原冻结合成JSON，按单位物料路径而非原逐期库存递推枚举准备，按累计生产/运输与订单服务日期组合而非原DP求追索，按路径持续时间直接计费。原生产回放、成本、构造器、旧DP被替换成抛错函数时，新参考仍独立运行。19例V*/G*/R0/R1及轨迹计数与原手工/旧枚举均一致，未更改参考答案。P0还另按端点代数域枚举并构造JIT，不借用P1路径域作为P0定义。

单位路径完整性依赖当前无损耗、1kit→1Pack、固定延迟和整数非负单链；整数可行流可分解成这些路径。累计追索枚举穷尽微型期内生产、运输及按期订单日期，需求数给出独立服务上界。它不是完整网络Oracle，也不借用旧Phase2.2解析简化或其他版本标签。

## 3. 实现及验证结果解释

新backend按原精确分数行生成整数映射，保留原规格，使用SDK别名并保存完整来源映射。已以mock witness-filter会话及SDK签名shim验证19任务的层级固定、范围、联合集合、状态失败及授权拒绝。mock仅筛选已知见证，不是一个真实MILP求解器，其输出不作为性能/求解速度或Gurobi正确性证据。真实环境/许可证/版本仍未测试。

新增D01/D02、D03窗口和D04零收费对照单独登记，不覆盖原19实例。第一次合并测试有2个pytest临时目录setup WinError5，132项已通过；仅新测试移除了不必要tmp_path依赖，未改变系统权限或防护。最终实际测试结果见solver_free_and_mock_tests.txt及acceptance_validation.json，不以旧完成摘要替代。

当前允许进入人工独立验收和下一次明确求解授权；**未实际求解、未自动授权、未合并PR**。16项状态见backend_acceptance_decision.json。
""",
"direct_milp_backend_specification.md": r"""
# 独立Direct MILP后端规格

命名空间src/prefab_b0_parametric/backend。mapping.py负责精确缩放/映射与原有理行检查；runtime.py负责两层/范围/联合集合、日志/见证与硬授权；protocol.py给出只读默认FALSE配置。P0/P1/P2原build_direct规格保持不变，后端不另写BOM、库存或风险方程。

## 映射

每原列映射v000000等ASCII名称，逐列保留来源名、PRE或POST情景、整数域和上下界。整数列的有理上下界用ceilLB/floorUB等价收紧，空域拒绝；本版认证拒绝连续列，以确保缩放后整数目标格。每行正LCM乘所有系数与常数，将常数移至RHS，保持等号或≤，不给不等式取错误方向。目标各自缩放，绝不形成大权重组合。所有变量/行/两目标的映射见完整CSV。

LCM是有理数据的等价换算，不是用于压制次目标的“巨大权重”。SDK整数系数/结果超过2^53−1拒绝认证，以免声称浮点精确；条件数与实际SDK数值行为仍须下一阶段实测。163项当前测试中的近费用差诊断只证明精确算术和mock层级，不替代真实数值稳定性验证。

## 真实执行门及输出

唯一正式入口execute_authorized。授权FALSE时在SDK导入/目录创建/Env/Model之前拒绝。TRUE仍须匹配模型、配置、独立参考和整个原型代码哈希；缺独立参考不启动。授权记录本轮固定FALSE，无授予授权函数。真实gurobipy模块会话不能绕过授权工厂直接构造。run_with_session只是注入mock验证接口，禁止拿其mock结果当真实求解认证。

获未来授权后才核验SDK13.0.1并建立单独环境/模型。工作目录须绝对、ASCII、唯一，先存在可写父路径，保留原始LogFile，避免本项目既往非ASCII日志错误；当前未作任何SDK/许可证/写日志探针。每阶段保留raw状态、obj/bound/gap、Runtime/NodeCount、walltime、规模、完整见证和MPS；失败记录包含异常及已完成阶段，不重复优化修复归档问题。Env/Model关闭后生成原始产物SHA清单；软/硬内存为Gurobi环境限制而非Python进程总量保证。

证书把近整数候选按1e-9整性限恢复为整数，再以原未缩放有理行、原上下界及新固定层级行逐项精确验证。所有原列保留，另导出完整pre流、六状态、组件库存、H和逐情景post库存/生产运输/服务/累计放行结构。允许记录零状态，不稀疏删除关键边界。不能将TIME_LIMIT/MEM_LIMIT/SUBOPTIMAL等可行见证标为通过。

当前**后端代码实现及mock映射PASS；真实SDK兼容性、环境、许可证与实际MILP结果均UNTESTED**。下一阶段不得静默换版本、提时限/内存或改参考。
""",
"lexicographic_validation_protocol.md": r"""
# 严格两级词典序验证协议

保持目标A：同标准化准备预算内max最坏按期服务，随后在该最优服务集合min同口径准备费。第一层服务单位为车，第二层完整kit参考费；不把真实成本校准缺失改成0。

1. 单独设置第一层maxZ。必须OPTIMAL、存在整数候选、配置gap0且实际报告gap0、目标与界一致，并通过原有理方程残差0；微型另与独立穷尽V*匹配。超时incumbent不作为S_star。
2. 添加原服务表达式的精确整数等式Z=V*，分别min/max三位置以得到R0范围。任何参考不符立即停止当前流程，不继续下一任务。
3. 单独设置缩放成本目标J=L_G G（含缩放常数），minJ。在原预算和Z=V*下认证同一费用账户，不混入风险后费用、WACC或端点总值再次计费。
4. 计算整数见证的精确J*，费用G*=J*/L_G以分数保存；添加Σ整数系数v=J*−常数。不能把abs(G1−G2)<tol当作完全相等。D02的1与1+1e-9在LCM1e9下相差1，后者不进入R1。
5. 固定前两层后求位置界与完整合成联合政策集，不以lex代表替代集合，也不在过程中设置epsilon权重或未经证明的大M优先级。

SDK整性恢复容差1e-9、缩放目标/界报告差限1e-7仅用于检验浮点报告与**已算出的整数值**一致，不定义经济成本相等。固定成本恒为整数等式。OPTIMAL和精确原始primal回放仍不是独立精确dual证明；本19任务必须再通过独立有限枚举的V*/G*/R0/R1核验。

每层单独保存界、状态、gap、运行时间、原始见证/完整轨迹、模型规模和版本，不用主层gap认证费用层或坐标层。成本与上下界未认证时不推进，失败/PARTIAL保留，不改冻结参数或参考。
""",
"optimal_set_validation_protocol.md": r"""
# R0/R1及多重最优解验证

R0为原预算内所有达到V*的可行准备计划的终端投影；R1为其中最低同账户费用G*的终端投影。时间轨迹与post排程不同不算独立政策。新独立参考保存全部投影，不使用原minO/argmin-C代表规则，旧正式档案I01保持原样。

主层固定后对C/T/O各做min/max得到R0六个界；费用层固定后再求R1六个界。较大域可只报告这些边际范围，但它们不是完整联合集合。例如V15两政策(0,1,0)/(0,0,1)各有T/O范围0..1，(0,1,1)却不在联合最优集。

本19任务要求完整合成集合：取模型三政策列的有限原上下界盒，逐一固定C/T/O，在Z=V*和J=J*下作可行性检验；可行必须OPTIMAL且精确primal通过，排除须明确INFEASIBLE，超时/未知不得当不可行。探测整个盒后才标joint_set_complete=true，与独立R1全列表核验，不只抽查已知正例。盒超过1000政策点或列无有限界则拒绝“全集”宣称；可明确选择range-only诊断而joint_set_complete=false，不降低判定以通过冻结19任务。

每原任务固定调用数上限为14+盒大小：主目标1、R0界6、次目标1、R1界6、盒逐点可行性。模型实例仍一个，目标/固定约束分阶段更换；所有坐标和政策探测均是该任务内求解，须计总optimize次数，不把19任务误称19次求解。

唯一政策需完整联合集合恰1，或所有R1坐标min=max且存在已认证可行点；不能凭一个incumbent宣称唯一。等服务不同费在第二层区分，等服务等费都保留；如仅为展示排序，明确它不提供位置经济优势证据。
""",
"static_A_vs_B0_equivalence_review.md": r"""
# 静态预置库存A与B0的同口径比较

这里STATIC_A指静态预置库存对照，**不是经济目标方案A**。两者共享x的C完整kit/T1完成Pack/OEM合格Pack定义、同一预算/成本单价、完整风险后追索、按期服务及明确同一风险集。静态A删除形成窗口、专用配额和每期吞吐限制，不预设B0优于A。

## 同一费用账户的放松构造

P0/P1：G=N+αP+βF，N=C+T+O、P=T+O、F=O。STATIC_A仅非负整数端点/相同支持及G≤B，代码内使用的N≤floorB等界由正取得参考价1和非负增量费推得，不是新实际资源。

P2：不能把非零H费删掉后声称“同成本”。STATIC_A保留**相同费用函数**G2(x,H)=N+αP+βF+Σh_nH_n及同一B，保留管道恒等式H_U=20N、H_WIP=P、H_V=F；只放松节点H与真实时间轨迹的绑定，使H_C/H_T/H_O自由非负。它们可取0，表示约束放松，不代表企业零持有或已经找到可实现轨迹。

任何B0可行w的(φ(w),H(w))均满足A，费用完全相同，post追索也相同，因此V_A≥V_B0。只看A端点最低收费时它为free-Q/JIT形成费；在QR下可能严格低于真实最小形成费，这是放松的一部分，不是偷偷更换单价/预算。若不保留扩展H账户或无法证明这样的延拓，则P2不能直接宣称静态比较同口径。

## 可达性与等价

W<20正准备不可达；W20不能形成T/O，W21不能O。专用组件/生产/运输总配额、QR速率可进一步限制形成。若A的每个预算可行端点都存在B0合法形成轨迹且相同最小费用，则端点可行域及两层最优集合等价。仅存在一个A服务最优点可形成，足以证明主服务值相等，但不足以证明R1全集合或位置选择相同。

Q、W≥22、无额外供应/仓位/资格阻碍且资源足以形成所有A端点时，JIT见证给出等价；P2此时节点H0与相同管道收费也可匹配。QR/短窗口/紧配额时不作等价保证。19例逐政策B0见证嵌入A的精确行通过，独立路径/累计枚举给出static_A_comparison.csv；这是合成比较，非真实企业结果。

V07同预算、成本、风险和post下，A预置T1可服务1，B0的W20无法形成T1、仅服务0。V15宽窗口/充足配额下A与B0同R1两政策。V21的QR节点暴露可能使A高估保障，不需要设置假日历或最低驻留。所有正/负/等价结果均保留，不按是否出现翻转筛选。
""",
}


if __name__ == "__main__":
    main()
