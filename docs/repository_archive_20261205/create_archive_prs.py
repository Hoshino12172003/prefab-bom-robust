"""Open draft review requests only after branch/tree verification; never merge."""
import json
from pathlib import Path
from publish_via_api import api
OUT=Path(__file__).resolve().parent
SPECS={
 'legacy_and_shared':('codex/model-and-audit-history','Archive outstanding audit and Oracle execution-support records','既有审计与执行支持记录；18项成果，已存在的公开变体不覆盖。'),
 'scenario_agent':('codex/scenario-v1-formal-results','Archive Scenario Agent V1.1 diagnostics and Oracle pilot evidence','归档V1.1风险集/历史标签诊断、冻结pilot协议、基础设施修复、完成及失败证据、日志/MPS和checkpoint；少量共同场景诊断表随来源路径保留。依赖既有#14→#15→#16，不重复训练或求解。'),
 'b0':('codex/archive-legacy-20261205','Archive B0 parametric models, evidence research and mechanism pilots','保留B0设计、参数证据、原型、合成与汽车案例认证、机制/资源/暴露研究的全部完成及失败记录。25个ZIP通过133个8MiB传输分片保存，分片及重组SHA均核验；未修改或重跑原Phase2.2模型。'),
 'b1':('codex/archive-b0-research-20261205','Archive B1 architecture, refined BTO prototype and exact certification','归档B1架构、数学整改、T1–T3、BTO原型、Gate1/2和T3历史精确认证、执行控制扩展及首轮综合研究审计。MTS/真实案例参数/原创性相关限制保持。'),
 'second_round':('codex/archive-b1-research-20261205','Audit B1-R P0 evidence, closest papers and exact/relaxed M3 value','提交第二轮22项主交付及验证证据：真实案例P0 NO_GO，文献/理论CONDITIONAL_GO。56条完整索引政策记录与112项独立发运枚举复核（含明确复用的实例，不作为独立统计样本）；未实施M3求解器，未授权pilot。附全仓库留档清单和PR关系。')}
for module,(base,title,description) in SPECS.items():
    record=OUT/(module+'_publication.json');saved=OUT/(module+'_pr.json')
    if not record.exists() or saved.exists():continue
    r=json.loads(record.read_text(encoding='utf-8'));info=json.loads((OUT/(module+'_preparation.json')).read_text(encoding='utf-8'))
    body=description+'\n\n本PR仅对已经完成的本地成果进行公开留档，或提交本轮只读/有限枚举审计，不启动历史脚本、正式实验、Gurobi或ML。公开树已与本地审阅提交树逐字节核对：`'+r['tree']+'`。\n\n归档'+str(info['files_archived'])+'项原始成果；源码/主要报告直接审阅，大型证据按原相对路径存入分卷ZIP。每项记录原始与公开SHA-256；公开副本沿用docs/public_release.md的脱敏规则。原始论文全文/提取缓存、私有附件/许可证及测试临时副本留在本地并列出排除原因。公开脱敏副本不冒充原冻结字节证书。\n\n本地原件、原B0/U0及历史结果不变；失败与负结论不升级。执行授权保持false。此为独立审阅PR，不自动合并。'
    result=api('pulls',dict(title=title,head=r['branch'],base=base,body=body,draft=True,maintainer_can_modify=True))
    result={k:result[k] for k in ['number','html_url','state','draft','title']}
    saved.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=False))
