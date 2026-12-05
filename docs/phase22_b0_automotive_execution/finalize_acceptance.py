"""Write acceptance evidence and finish the no-solver audit."""
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT / "src"))
from prefab_b0_mechanism.execution.storage import digest,atomic_json
from prefab_b0_mechanism.execution.runner import source_code_identity
from prefab_b0_mechanism.case_adapter import identity


def read(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def text(name,value):
    (OUT / name).write_text(value.strip()+"\n",encoding="utf-8")


def csv_out(name,records):
    with (OUT / name).open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)


def main():
    proof=read("original_recourse_equivalence_proof.json")
    config=read("automotive_execution_config.json")
    auth=read("execution_authorization.json")
    auth["source_code_sha256"]=source_code_identity(ROOT)
    assert auth["execution_authorized"] is False and auth["configuration_sha256"] == identity(config)
    atomic_json(OUT / "execution_authorization.json",auth)
    modules=[]
    for module,old,new,formula,conditions in [
        ("normal initial inventory","_block state[node,item]","post|ω|balance(first)","I_1=I_normal+I_buffer+arrivals+flows-service","RSP-C normal battery0;nonbattery original unchanged"),
        ("protective terminal state","direct_diagnostics.build initial union","sharedx_C,x_T,x_O","C via release only;T/O inject exactlyonce","same revealedx;no pre/post double count"),
        ("historical pipeline","receipts(network,NOMINAL)","background in post balances","arrival=historical_dispatch+original_arc_lead","pre-window dispatch;retain nonbattery receipts;exclude frozen battery credit"),
        ("time/reveal boundary","network.periods61..74","post indices61..74;pre≤0","raw60=relative0;61..74=relative1..14","same labels;all preparation complete≤0−"),
        ("orders/deadlines","_block service[g,t]","post|ω|y|g|t","sum_t y_g,t≤len(g);service=sum_{t≤due_g}weight_g*y_g,t","VIN/group/BOM/weight identities preserved"),
        ("10/6/4 BOM","_block changes[origin,child,t]-=b*q","post balance consumption","1Pack consumes(10,6,4);1BEV consumes1Pack","kit unit,not sum of componentcounts"),
        ("production capacity","_block arc.capacity*scenario.factor","post|ω|capacity production","sum q_prod,t≤rawcapacity_t*gamma_L2,t","integerflow;all raw SKU/group caps retained"),
        ("transport capacity","_block transport arc capacity","post|ω|capacity transport","sum q_T1→OEM,t≤rawcapacity_t*gamma_L3,t","not a first-stage spare-capacity parameter"),
        ("production/transport lead","_block changes[dest,item,t+lead]","post balance arrivals","outflow removesinputs at t;output arrives t+lead","20/1/1 exactly;no in-transit inventory injection"),
        ("L1 cumulative release","direct_diagnostics.build remainder constraints","post|ω|floor_lo/floor_hi","0≤num(gamma)*x_C-den(gamma)*K≤den(gamma)-1","K=floor(gamma*x_C),nondecreasing frozen release"),
        ("L2 disruption","Scenario.production factors","profile.production","production RHS multiplied by same frozenfactor","all55 vectors copied;no newevents"),
        ("L3 disruption","Scenario.transport factors","profile.transport","freight RHS multiplied by same frozenfactor","same arrival lead and integerdomain"),
        ("risk recovery","original Profile.factors","frozen profile arrays","identical14-period factor vector","no interpolation/recovery refitting;55 distinct constraint matrices"),
        ("on-time service guarantee","direct_diagnostics.build z≤service","post|ω|guarantee","Z≤sum_{g,t≤d_g}weight_g*y_g,t","maxZ,not sum of arbitrary nonworst-block services"),
        ("availability/stock bounds","_block inventory balances/LB/UB;locked_bound","post balances/column bounds/locked_bound","I=prev+in+arrivals-consumption-y;I_available+b_i(C-K)≤Imax_i","same normalstocks,minimums,maximums;no added freeCell"),
        ("integer domain/nonanticipativity","INTEGER I,in,q,y,K;x shared","same POST columns;shared PRE block","all operational columns integer/nonnegative with same bounds","new preparation outsidepost;fixed state gives exactidentity")]:
        modules.append(dict(module=module,original_constraint_id=old,original_variable_definition="original Integer I,in,q,y,K and sharedC/T/O/Z",
            original_mathematical_expression=formula,new_constraint_id=new,new_variable_mapping="identity via s_i↔profile and canonical postnames",
            equivalence_basis="all55 row-multiset/domain comparison,not counts",applicable_conditions=conditions,difference="firststageformation/cost intentionallynew;postunchanged"))
    csv_out("recourse_module_traceability.csv",modules)
    text("automotive_backend_specification.md","""
# 汽车案例执行后端规格 v0.1

共享数学规格仍为原`prefab_b0_parametric.direct.build_direct`/`static_a.build_static_a`，共享精确整数化为原`backend.mapping.compile_model`，共享SDK列/行/目标/状态接口为`GurobiSession`方法。本轮不改任何旧文件；独立`prefab_b0_mechanism.execution`提供策略和基础设施。`ScopedSession`复用共享会话方法，但只由新的汽车授权工厂持有独立token构造真实会话；没有调用旧私有授权token或删旧门。

Synthetic策略仍要求原独立有限枚举参考，仍执行完整联合盒；原189项回归保持。Automotive策略不需要伪造微型参考：每阶段先独立物料/时间/成本回放，再检查原有理行、固定层级行和已证明目标格点上的原生最优界。两类策略共享Direct，不改变数学问题适应认证器。

优化任务依原清单执行两级、所需R0/R1和N/P范围。固定评价只maxZ一次，完整PRE严格固定。关键面由独立任务的128全集门控制，不执行常规216³枚举。三个条件任务实现了纯策略API；当前锚点授权配置不允许其或其余完整pilot任务启动。

真实入口`runner.execute_authorized`和CLI均先拒绝FALSE授权，再校验配置、任务、源代码/CLI、网络、风险、完整上下文身份。队列重新核验17,638保护文件并从原11个锚点源记录派生模型，未修改66个优化规格。输出只在独立experiments/b0_mechanism_anchor_runs子目录，授权必须是该新run内的独立记录，禁止改旧docs授权。

拟执行SDK13.0.1、Threads1、Seed0、TimeLimit30、SoftMemLimit1GB、MemLimit2GB、MIPGap/MIPGapAbs0、三容差1e−9全部沿用冻结协议。每次构建前和SDK前均查8GiB可用RAM、2GiB磁盘。无默认并行，一次只构建一个场景展开模型；Python RSS50ms采样，不把Gurobi环境限解释为整个进程硬保证。

本轮真实SDK导入/Env/Model/API/optimize均0。Mock包括会话/原生壳/档案写入，不是汽车案例求解或许可证验收。实际SDK参数兼容性、许可证、数值和资源仍待锚点执行验证。
""")
    text("original_recourse_preservation_review.md",f"""
# 原风险后追索保留审查

正式数据是3,003 BEV/28组、915清单条目（82本期＋833上游）、55风险轨迹。没有715替换或915场景压缩。原数据和原55曲线未变。

不是只比变量/约束数：`legacy_recourse.py`解析原`src/prefab_v25/model.py::_block`及正式`direct_diagnostics.py::build`的**函数AST**，仅在纯符号记录器上执行这两个建模函数，不导入有Gurobi顶层代码的旧模块。符号记录器实现仿射运算、域和addConstr，不含求解器。原budget行在比较中排除，因为它是第一阶段旧价格约束，非追索；B0保留自己的预算。原公式的匿名行有原文件行号定位。

对55条轨迹分别比较完整原POST变量域，以及逐行正有理缩放、等式符号规范化后的仿射约束**多重集**。实际共核验{proof['checked_column_domain_instances']:,}列域实例、{proof['checked_row_instances']:,}行实例，全等。每轨迹4,928列/2,920行；规范化去除风险名称后仍有{proof['distinct_normalized_constraint_structures']}种约束矩阵身份。没有据此声称55种不同服务函数，更未复用旧16服务别名。

原始代码容量表达有float转换，当前原容量与冻结分数的组合恰为整数/半整数；符号比较逐个确认其与新精确有理RHS一致，没有用容差吞差异。若以后曲线或数据不满足，比较会失败，不能默认通过。

给定同一个终端x、同网络、同风险和同边界，变量别名建立双射；全部POST域与约束相同，故可行集相同，服务表达保证行相同。新准备变量仅通过x进入；零跨τ管道、全体同一第一阶段和源RSP-C前提不可删除。反向投影由同一POST赋值获得。这是严格的静态仿射/整数域等价，**不是汽车求解结果交叉认证**。

正常非电池库存/历史到货原样保留；电池普通信用按原RSP-C为0，不因本轮增加准备流而加回原表库存/在途。C经L1累计放行，T/O各注入一次；在途/WIP不作为到位库存。见16模块追溯表及NR逐条2,920行CSV，另有55轨迹完整系数/列域指纹。

**ORIGINAL_RECOURSE_SOLVER_CROSSCHECK_PENDING=TRUE。** 首批锚点的LEGACY_NR_FIXED_CROSSCHECK将原POST方程在同一认证固定x下独立求值，与EVAL_166对照。固定x充分性仅用于POST比较；汽车跨风险评价仍固定全部PRE，避免重选形成轨迹/费用。未实际运行前不能写成“原新求解结果一致”。
""")
    text("independent_witness_certification.md","""
# 汽车独立见证认证

`execution/certification.py`只导入math/fractions/functools，不导入Direct、成本账、原回放、旧DP或SDK。输入是冻结网络/订单/历史流/风险/准备参数的原始数值快照和完整列见证；不能只看矩阵残差。

第一阶段用累计事件和而非生产构造器：C_t=Σ_{r+20≤t}u_r−Σ_{r≤t}p_r，T_t=Σ_{r+1≤t}p_r−Σ_{r≤t}f_r，O_t=Σ_{r+1≤t}f_r；独立计算U/WIP/V的占用区间及H面积。逐组件核验I_i,t=b_i C_t，b=10/6/4。验证启动/完成在窗口内、非负、总配额/每期率、终端支持、零跨揭示管道、合格收货前提和全部预期列；不把三组件相加称Pack-equivalent。

费用单算取得N、增量αP、增量βF、三个节点H和三个互斥管道H。完整kit只取得一次；不再加状态总值。显式六费率及类型/单位检查，重复状态收费、报送费用不符、预算超限均拒绝。旧真实成本/资本/年息缺口仍NULL，当前仅标准化研究账。

第二阶段独立重建原普通库存、历史dispatch+原lead到货、允许外部流、全部119配方消费/到达、订单组和截止时间、库存界、整数域、SKU/组/原始能力×冻结风险、K=floor(γx_C)和锁定组件界。按原源期61..74逐节点/物料/时期回放；不提前计未完工/未到达物料。非最坏块任意可行服务仅称feasible_service，不当作独立最优Q；单风险固定评价完成最优性认证后才可称Q。

完整列集合和共享PRE模式排除场景化事前列，接口也可比较逐场景PRE复制一致性。最坏可行服务须≥Z；真正最坏最优值还依赖经认证原生界。可行见证本身不是独立全局最优证明。

每个错误返回code、变量、期、节点、物料、轨迹及expected/actual（最多100条，避免巨大损坏输出）。回归覆盖原19夹具、真实3,003案例零缓冲可行账，以及人工破坏L1、库存、组件、暴露、生产量、风险容量、订单分组、非预见性和重复费用。真实案例零见证验证可行性，未运行求解、未生成新的汽车最优标签。
""")
    text("automotive_optimality_certification.md","""
# 两级目标与整数格点证书

共享编译器对每行和每个目标分别正LCM整数化；所有列整数。缩放目标J=a0+Σa_j v_j，a_j和a0为整数，所以J∈a0+gZ，g=gcd(|a_j|)。这是包含全部可行目标的必要格点，实际可行间距可更大；g=0是常数目标。每原成本精确值为J/L，不用浮点相近定义经济相等。系数/认证目标超2^53−1拒绝。

第一层max最坏按期服务，取得已核验整数S*后加精确等式；需要R0时先做六界。第二层min同费用G，独立重算账G×L必须恰等J*，再加精确整数费用等式。无epsilon或巨大优先权重。费用层、每个位置/聚合界各自记录状态、ObjVal/ObjBound/gap、格点和精确见证，不能拿主层状态认证辅助层。

每次必须OPTIMAL、有解、原生报告gap=0，且目标/界在1e−7缩放单位内匹配已精算的整数值；整性恢复限1e−9，恢复后原有理行和固定行残差严格0。对max，使用向外扩展U+tol<J*+g；对min，L−tol>J*−g，排除更优相邻格点。常数目标要求数值目标/界与常数完全一致。TIME_LIMIT/MEM_LIMIT/SUBOPTIMAL即使有可行解也不通过，不自行放宽协议。

**证书的边界必须保留**：原生求解器上下界是数值MILP证书；本实现不声称另外重建精确有理对偶/Farkas证书。格点排除论证以原生界有效为前提，并叠加独立精确primal/费用核验。真实汽车原生界、数值稳定性和旧模型固定政策对照尚待锚点。若要求不依赖原生数值界的形式化全局证明，还需独立有理双证书或经域认证的解析上界，不能把当前mock称为此类证明。

1与1+1e−9的费用在LCM1e9下相差1，保持不同层级。测试拒绝错误界、非有限界、未证整数格点及非最优状态。所有未认证结果保留原始界，不产生精确标签。
""")
    text("optimal_set_scalability_protocol.md","""
# 最优范围和关键面规模门

汽车常规策略不调用原合成联合盒。依每冻结任务，在S*/G*固定后求C/T/O六个界，再求N=C+T+O和P=T+O四个界；四中心任务还求R0六界。C是完整10/6/4 kit的经证明聚合，不是三组件计数总和；如需展示原组件范围，可按10/6/4乘同一C界，不能独立拼装不存在的组合。

某位置最小值>0表示该层级中必要；最小0/最大>0只说明它可不用或可出现，不能证明任意其他位置可完全替代。边际盒不是联合集合，轨迹不同不算不同端点。全部R1坐标界单点且已有认证可行点足以证明唯一端点，不证明唯一轨迹。

冻结3个KEY任务实现candidate_face+probe_joint_face：扫描整个R1范围盒，按可靠必要资源/费用条件筛选（P1基础费可用确切费用等式；P2仅用可靠下界），一旦发现129个必要候选即返回RANGE_ONLY/JOINT_UNKNOWN，候选列表清空，0次求解；不抽128个样本。候选全集≤128才逐点固定x，在已固定两层中认证可行或原生INFEASIBLE，临时行在finally中移除。未知/超时不当不可行。全部点检查后才称完整R1。

三个KEY任务保留在原289清单、最大384辅助调用；本次11锚点不包含它们，不扩大门槛。已提交关键面的策略mock测试；部分关键面任务中断后默认要求审阅，不自动重复探测或扩大授权。完整pilot仍须锚点实际验证和另行授权。
""")
    text("fixed_policy_evaluation_protocol.md","""
# 固定第一阶段跨风险评价

通用task_model接口覆盖冻结220个EVAL任务。来源为该OPT任务的**secondary_cost见证**，在后续范围优化之前保存，保存选择标签、原风险子集、全部PRE列（除Z）、费用、暴露、任务及上下文哈希。不能按目标评价风险重选R1代表。

每次验证来源checkpoint的payload校验、文件哈希、源码/任务/网络/风险/配置上下文身份；source_task_id及selection标签一致才读取。按原fix_preparation接口逐列固定全部PRE，包括采购、投产、发运、C/T/O、组件态、H和管道状态；不是只锁三个总数。评价模型仅最大化该原单场景服务，一次求解精确认证，不再优化准备费。

原POST确实仅依x：所有准备在τ前完成，跨τ管道为0，普通库存和其他数据不变，故相同x有同一POST可行域。这足以让LEGACY固定政策对照只固定x；**不用于省略B0评价中的完整准备固定**，因为其费用/暴露仍依形成轨迹。

4个优化环境各55单轨迹输出Q，复用为16个集合评价单元；NR同政策参考可算真实模型内中断损失，与3003−Q需求缺口分开。R1多端点时只代表被冻结见证，不为整个最优集合代言。

队列共享只读汽车网络，固定评价可复用至多1个中性单场景模板，每次深拷贝并验证模板指纹后添加固定行。原生模型每任务新建，不共享warm start/目标/边界/风险状态。模板缓存不保留66个大模型，不保证当前任务顺序必有缓存命中；为避免污染，不能为了缓存擅自重排冻结顺序。
""")
    text("execution_and_resume_protocol.md","""
# 执行、证据及恢复协议（本轮未授权）

实际入口为`scripts/run_b0_automotive_anchors.py`。默认/--dry-run只核验冻结输入、报告11锚点/111调用上限，0 SDK；--execute必须另给独立run授权和输出目录。禁止把docs里的FALSE模板原地开启；队列只允许experiments/b0_mechanism_anchor_runs的新run，真实授权须在该run内。授权FALSE先拒绝，身份错误停止，队列结束或异常均撤销独立run授权并生成run SHA清单。完整pilot不在当前允许清单内。

单worker排他锁、逐任务nonce attempt目录，旧失败attempt不覆盖。先核验全部输入，构建和SDK前检查冻结OS资源门，逐任务重新建原生模型。ASCII暂存只供原生日志/MPS，Python归档可用仓库中文路径。模型/环境关闭后归档日志、逐文件SHA相等才删除暂存；失败时保留未验证的证据，不能为腾盘删失败日志。

每attempt还保存原始有理模型规格、完整输入上下文、变量别名与行索引缩放规则，均无损gzip并登记SHA，保证原生v/r名称可以还原。每阶段保存原始snapshot（含全部列、上下界、状态、gap、统计）、MPS和独立证书。大列向量和原始MPS无损gzip；MPS解压字节SHA必须等于原文件再删除暂存。result摘要引用原始列文件，避免再次复制12份大场景向量。最终任务CERTIFIED仅在日志/模型归档和SHA完整后写入。

checkpoint是原子替换的payload+SHA包，包含任务/模型/上下文/配置/源码身份及阶段文件hash。唯一临时名、flush/fsync并关闭句柄；仅WinError5/32/33有限退避0.1/0.2/0.4/0.8/1.6/3.2秒，逐次写retry日志，超过上限抛错，不非原子覆盖。记录优化intent与真实native方法调用计数，状态写入失败发生在调用前时不误记一次实际优化。

恢复规则：已CERTIFIED且全身份/文件SHA有效直接读取，0重复优化；明确在阶段认证提交后干净中断，可以新环境重建模型、重放精确固定层级并重新核验旧见证，再从未完成阶段继续。若停在SOLVER_RUNNING且无已提交结果，实际调用/结果不明，停止人工审查，**不自动重解**；超时/未认证失败、checkpoint损坏和部分关键面也不静默重跑。保存全部attempt，不把重试当独立科研样本。

以下是本轮可执行且已测试的无求解器命令：

```powershell
python -B scripts/run_b0_automotive_anchors.py --dry-run
python -B -m pytest -p no:cacheprovider -q tests/test_b0_parametric.py tests/test_b0_backend.py tests/test_b0_mechanism_adapter.py tests/test_b0_automotive_execution.py
```

--execute/--resume已实现，但本轮不提供自动授权操作，不运行真实SDK。后续显式授权须固定本目录配置/源码/锚点哈希，首批按anchor_task_manifest顺序；失败即停止，不自行扩大资源或66规格。所有mock原生壳/文件模拟结果标为mock，不能作为汽车结果。
""")
    # New files only: old protocol and all66 task specifications stay protected.
    run=subprocess.run([sys.executable,"-B","-m","pytest","-p","no:cacheprovider","-q",
        "tests/test_b0_parametric.py","tests/test_b0_backend.py","tests/test_b0_mechanism_adapter.py","tests/test_b0_automotive_execution.py"],
        cwd=ROOT,capture_output=True,text=True,encoding="utf-8",errors="replace")
    text("solver_free_test_results.txt",run.stdout+run.stderr)
    assert run.returncode == 0,run.stdout+run.stderr
    import re
    count=int(re.search(r"(\d+) passed",run.stdout).group(1))
    dry=subprocess.run([sys.executable,"-B","scripts/run_b0_automotive_anchors.py","--dry-run"],cwd=ROOT,
        capture_output=True,text=True,encoding="utf-8",errors="replace")
    text("dry_run_results.txt",dry.stdout+dry.stderr)
    assert dry.returncode == 0
    parsed=json.loads(dry.stdout)
    assert parsed["planned_calls"] == 111 and parsed["actual_solver_calls"] == 0
    protected=[]
    with (OUT / "protected_input_sha256.csv").open(encoding="utf-8-sig",newline="") as stream:
        protected=list(csv.DictReader(stream))
    assert len(protected) == 17638
    for r in protected:
        assert digest(r["path"]) == r["sha256"],r["path"]
    status=subprocess.check_output(["git","status","--short"],cwd=ROOT,text=True,encoding="utf-8")
    text("workspace_status_after.txt",status)
    before=(OUT / "workspace_status_before.txt").read_text(encoding="utf-8")
    assert sorted(s for s in before.splitlines() if not s.startswith("??")) == sorted(s for s in status.splitlines() if not s.startswith("??"))
    head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    assert head == read("baseline_identity.json")["HEAD"]
    assert auth["source_code_sha256"] == source_code_identity(ROOT) and "gurobipy" not in sys.modules
    decision=dict(BASELINE_INTEGRITY="PASS_189_TESTS_AND17605_PRIOR_CHAIN_RECHECKED",
        AUTOMOTIVE_BACKEND_IMPLEMENTATION="PASS_SCOPED_CODE_AND_MOCK;REAL_SDK_UNTESTED_THIS_STAGE",
        AUTOMOTIVE_CASE_MAPPING_VALIDITY="PASS_RSP_C_3003_BEV_28_GROUPS_55_PROFILES",
        ORIGINAL_RECOURSE_STATIC_EQUIVALENCE="PASS_55_EXACT_COEFFICIENT_MULTISET_AND_INTEGER_DOMAIN_IDENTITIES",
        ORIGINAL_RECOURSE_SOLVER_CROSSCHECK_PENDING=True,
        INDEPENDENT_WITNESS_CERTIFICATION="PASS_CODE_REPLAY_AND_ERROR_WITNESSES;CAR_OPTIMUM_NOT_YET_RUN",
        EXACT_SERVICE_CERTIFICATION_READINESS="CONDITIONAL_NATIVE_BOUND_LATTICE_PLUS_EXACT_PRIMAL;REAL_ANCHOR_PENDING",
        EXACT_COST_CERTIFICATION_READINESS="CONDITIONAL_EXACT_RATIONAL_LEDGER_AND_LAYER_EQUALITIES;REAL_ANCHOR_PENDING",
        OPTIMAL_RANGE_CERTIFICATION_READINESS="PASS_MOCK_R0_R1_AND_N_P_BOUNDS",
        JOINT_ENUMERATION_SCALE_CONTROL="PASS_128_COMPLETE_SUPERSET_OR_SKIP_NO_SUBSAMPLING",
        FIXED_POLICY_EVALUATION_READINESS="PASS_FULL_PRE_IDENTITY_AND_FIXED_COLUMN_INTERFACE",
        RESOURCE_CONTROL_READINESS="CONDITIONAL_FROZEN_LIMITS_IMPLEMENTED;REAL_CAR_PEAK_UNKNOWN",
        CHECKPOINT_AND_RESUME_READINESS="PASS_CLEAN_COMMITTED_STAGES;UNKNOWN_OPTIMIZE_INTERRUPTION_FAILS_CLOSED",
        ANCHOR_TASK_PROTOCOL_FROZEN="PASS_10_UNCHANGED_PILOT_TASKS_PLUS1_ORIGINAL_FIXED_RECOURSE_CONTROL",
        ANCHOR_EXECUTION_READINESS="CONDITIONAL_READY_FOR_EXPLICIT_AUTHORIZATION_AND_REAL_ENVIRONMENT_GATES",
        FULL_MECHANISM_PILOT_EXECUTION_READINESS="BLOCK_PENDING_REAL_ANCHOR_VALIDATION_AND_SEPARATE_SCOPE_AUTHORIZATION",
        REAL_CASE_ECONOMIC_CALIBRATION="BLOCK",REAL_CASE_OPERATIONAL_CALIBRATION="BLOCK",
        FORMAL_PAPER_EXPERIMENT_READINESS="BLOCK",SOLVER_EXECUTION_AUTHORIZED=False,
        original_tests=189,new_tests=count-189,total_tests_passed=count,protected_inputs_verified=17638,protected_input_hash_changes=0,
        formal_case_BEVs=3003,formal_order_groups=28,manifest_records=915,distinct_risk_profiles=55,
        rows_compared=160600,column_domains_compared=271040,actual_current_Gurobi_imports=0,
        actual_current_Gurobi_environment_initializations=0,actual_current_Gurobi_models=0,
        actual_current_Gurobi_API_calls=0,actual_current_optimize_calls=0,actual_current_other_solver_calls=0,ML_fits=0,
        new_actual_exact_labels=0,anchor_tasks=11,anchor_optimization_call_cap=111,
        original66_specification_changes=0,formal_model_changes=0,frozen_risk_changes=0,old_result_changes=0,
        original_CCG_changes=0,resource_protocol_changes=0,auto_PR_merge=False,
        real_car_global_certificate_scope="PENDING_ACTUAL_NATIVE_BOUNDS;NO_INDEPENDENT_RATIONAL_DUAL_CERTIFICATE_CLAIM",
        stop_state="READY_FOR_HUMAN_REVIEW_AND_EXPLICIT_ANCHOR_AUTHORIZATION")
    atomic_json(OUT / "automotive_execution_decision.json",decision)
    text("automotive_execution_acceptance.md",f"""
# 汽车案例执行后端与独立认证验收

本轮完成独立后端、认证器、固定评价、恢复和锚点冻结；只做静态/无求解器/mock检查。真实Gurobi导入、环境、模型、API、optimize和其他求解器调用均0，ML0，真实新增精确标签0。不得将mock状态或真实零缓冲可行见证说成汽车最优求解通过。

## 核验结果

原189项测试重新通过，合并共{count}项（新增{count-189}）。17,605原保护文件及前协议包合计17,638份既有文件哈希保持，HEAD={head}，原工作区已有改动保持。19合成/2轨迹/76模型/2621历史调用及66优化/220固定评价/3条件面、1036常规/1420上限计划均未改。

3,003辆BEV、28组、915清单条目、55轨迹身份重新核验，未混入715或V3.3/旧Gate/Agent。全部55轨迹的原POST与B0精确符号行/域比对通过：160,600行实例、271,040列域实例；16模块+NR逐行2,920映射及55指纹可复现。源建模函数只在纯符号记录器执行，无真实SDK。ORIGINAL_RECOURSE_SOLVER_CROSSCHECK_PENDING=TRUE。

新增certification.py标准库独立回放准备事件、完整网络/BOM/历史到货、L1/L2/L3、订单、库存、费用及非预见性，不调用生产构造器/账本/旧DP。错误注入有明确位置。最优性策略要求OPTIMAL和独立精确primal，加已证明整数格点上的原生界排除；成本固定为精确整数等式。没有把原生数值界冒称独立有理双证书。

汽车策略只执行冻结范围；合成策略保留原有限参考/完整集合。普通任务不枚举216³盒；三个关键面严格全集≤128才探测。固定评价固定来源费用见证全部PRE，不重新挑有利政策。每任务新建原生模型，最多1个中性固定评价模板深拷贝，防跨任务污染。

## 首批锚点（尚未运行）

11任务=原清单8优化＋2固定评价＋1原模型同政策NR辅助控制，总上限111次。覆盖NR的A/P0/P1/P2_ZERO、Full非零预算、No-buffer、A与W19 B0可达性、原新固定政策追索和同准备跨风险。辅助控制不是第67个机制优化，不改参数/原66规格。结构用途事前固定，未读取新服务值挑样。具体ID和顺序见anchor_task_manifest.csv。

所有配置/授权模板FALSE。真实执行还需当前SDK/许可证/资源启动门，并完成原新固定政策实际对照。当前仅条件性具备申请锚点授权的代码基础；完整pilot、企业经济/运营校准和正式论文实验仍BLOCK。锚点失败即保留原始证据并停止，不自行加资源、改风险、改参考或扩范围。

## 入口与交付

`python -B scripts/run_b0_automotive_anchors.py --dry-run`实际通过，报告11任务、111计划调用、0实际调用。--execute存在但没有本轮授权。其余12项要求文件齐全，代码位于src/prefab_b0_mechanism/execution，新增测试为tests/test_b0_automotive_execution.py。源码/CLI、配置、上下文、输入和产物SHA形成身份链；日志/MPS无损压缩归档校验后清理暂存，避免重复占盘。

干净阶段checkpoint可恢复并跳过已认证阶段，未知optimize中断/损坏/未认证失败保持fail-closed，不盲目重解；部分关键面需独立审阅。详见execution_and_resume_protocol.md。完成后停止等待人工审阅与明确锚点授权，未自动开启任何实验或合并PR。
""")
    required=["automotive_execution_acceptance.md","automotive_backend_specification.md","original_recourse_equivalence_mapping.csv",
        "original_recourse_preservation_review.md","independent_witness_certification.md","automotive_optimality_certification.md",
        "optimal_set_scalability_protocol.md","fixed_policy_evaluation_protocol.md","execution_and_resume_protocol.md",
        "anchor_task_manifest.csv","automotive_execution_config.json","automotive_execution_decision.json"]
    assert all((OUT / name).is_file() for name in required)
    atomic_json(OUT / "final_integrity_audit.json",dict(required_outputs=12,protected_inputs_verified=17638,
        unchanged_hashes=True,tests=count,source_code_sha256=source_code_identity(ROOT),configuration_sha256=identity(config),
        task_manifest_sha256=digest(OUT / "anchor_task_manifest.csv"),Gurobi_imports=0,optimize_calls=0,execution_authorized=False))
    files=sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "sha256_manifest.csv")
    files+=sorted((ROOT / "src/prefab_b0_mechanism/execution").glob("*.py"))
    files += [ROOT / "scripts/run_b0_automotive_anchors.py",ROOT / "tests/test_b0_automotive_execution.py"]
    csv_out("sha256_manifest.csv",[dict(path=p.relative_to(ROOT).as_posix(),sha256=digest(p)) for p in files])
    print(json.dumps(decision,ensure_ascii=False))


if __name__ == "__main__":
    main()
