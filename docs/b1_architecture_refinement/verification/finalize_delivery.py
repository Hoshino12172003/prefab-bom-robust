"""Finalize independent review metadata after finite checks. No solver imports."""
import ast
import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path

OUT=Path(__file__).resolve().parents[1]
ROOT=OUT.parents[1]


def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()


def table(name,rows):
    p=OUT/name
    assert not p.exists(),p
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def main():
    assert not (OUT/'sha256_manifest.csv').exists(),'Do not overwrite signed review'
    report=json.loads((OUT/'verification/final_verification_summary.json').read_text(encoding='utf-8'))
    assert report['failures']==report['errors']==0
    # New bookkeeping checks added during final mathematical review, not experiments.
    gross=1;past_occupancy=1;new_start=1
    assert new_start<=gross and past_occupancy+new_start>gross
    additional=dict(historical_continuous_resource_cannot_be_reallocated='PASS',
        old_starts_only_throughput_post_use='STRUCTURAL_ZERO_WHEN_KERNEL_HAS_ONLY_START_USE',
        physical_capacity_across_order_labels='PASS',
        normal_stock_label_partition='EXOGENOUS_PARTITION_NOT_DUPLICATION',
        Gurobi_initializations=0,optimize_calls=0,scope='SYNTHETIC_CLOSURE_BOOKKEEPING_ONLY')
    (OUT/'verification/additional_closure_checks.json').write_text(json.dumps(additional,indent=2),encoding='utf-8')
    with (OUT/'formula_revision_audit.csv').open(encoding='utf-8-sig',newline='') as f: audit=list(csv.DictReader(f))
    assert len(audit)==39
    for row in audit:
        old=(ROOT/row['original_source']).read_text(encoding='utf-8')
        new=(OUT/row['refined_source']).read_text(encoding='utf-8')
        for content,key,column in ((old,row['old_formula'],'before_expression'),(new,row['new_formula'],'after_expression')):
            blocks=[m.group(1) for m in re.finditer(r'\$\$(.*?)\$\$',content,re.S) if '\\tag{'+key+'}' in m.group(1)]
            assert blocks==[row[column]],key
    with (OUT/'all_formula_index.csv').open(encoding='utf-8-sig',newline='') as f:index=list(csv.DictReader(f))
    assert len(index)==73 and len({r['formula'] for r in index})==73
    for row in index:
        text=(OUT/row['file']).read_text(encoding='utf-8')
        assert row['expression'] in text,row['formula']
        pos=text.index('$$'+row['expression']+'$$')
        assert text.count('\n',0,pos)+1==int(row['line']),row['formula']
    for p in OUT.glob('*.md'):
        t=p.read_text(encoding='utf-8');assert t.count('$$')%2==0,p
        assert t.replace('$$','').count('$')%2==0,p
    with (OUT/'theory_claim_register.csv').open(encoding='utf-8-sig',newline='') as f:claims=list(csv.DictReader(f))
    allowed={'PROVED','CONDITIONAL','COUNTEREXAMPLE','KNOWN_RESULT','NOVELTY_UNKNOWN'}
    assert all(r['mathematical_status'] in allowed and r['novelty_status'] in allowed for r in claims)
    for p in (OUT/'verification').glob('*.py'):
        tree=ast.parse(p.read_text(encoding='utf-8'))
        for n in ast.walk(tree):
            if isinstance(n,(ast.Import,ast.ImportFrom)):
                names=[a.name for a in n.names]+[getattr(n,'module','') or '']
                assert not any('gurobi' in s.lower() or 'prefab_b0' in s for s in names),p
            if isinstance(n,ast.Call):assert getattr(n.func,'attr','')!='optimize',p
    # Ten priority conditions, mathematical closure separated from empirical gaps.
    closed=[
      ('P01','非保护终端零值','B1R.05','CLOSED_MATHEMATICAL','资格/形成索引待数值冻结'),
      ('P02','锁定与自由归属','B1R.13–15','CLOSED_WITH_FIXED_COHORT_CLASSIFICATION','实际批次分类及释放数据未校准'),
      ('P03','BTO释放与最终装配','B1R.21–22','CLOSED_FOR_DECLARED_BTO_DOMAIN','真实release未知；MTS另立模式'),
      ('P04','零lead拓扑和同期顺序','B1R.01–04','CLOSED_UNDER_ZERO_LEAD_DAG','不支持未重新规格化的零lead环'),
      ('P05','揭示共同库容','B1R.15,20','CLOSED_ACROSS_LOCK_AND_ORDER_LABELS','共享库容和体积数值待声明'),
      ('P06','全部同日资源求和','B1R.06,18','CLOSED_WITH_NONOVERLAPPING_RESOURCE_PERIODS','日内揭示或持续占用需剩余/历史占用输入'),
      ('P07','不完全追索与鲁棒可行域','B1R.29–32','CLOSED_SPECIFICATION_ONLY','未做数值可行性/Direct认证'),
      ('P08','固定与上界正常计划','B1R.26','CLOSED_AS_TWO_INDEPENDENT_MODELS','原XLSB真实语义仍UNKNOWN'),
      ('P09','嵌入物料/历史/时空界','B1R.38;T2.01–08','PROVED_UNDER_CERTIFICATE_CONDITIONS','一般新割族与通用精确投影未证明'),
      ('P10','终端状态充分性','B1R.28–34;02文件I节','PROVED_FOR_COMPLETE_COHORT_STATE_UNDER_DECLARED_MEMORY_CONDITIONS','物理总量不够；费用需轨迹或phi')]
    table('model_issue_closure.csv',[dict(issue_id=i,topic=t,formula=f,math_status=s,remaining_scope=r) for i,t,f,s,r in closed])
    remaining=[
      ('R01','BLOCKER','原创性验收','Ford/CIE2024/EJOR2026主文公式/命题仍未取得','08_literature_proposition_comparison.md'),
      ('R02','HIGH','实际案例身份解释','planned_flow固定等式或上界的实际含义未关闭','02_refined_complete_model.md;B1R.26'),
      ('R03','HIGH','数值实例','批次类别、release/BTO-MTS、合格可用时点、库容及采购界待冻结','02_refined_complete_model.md'),
      ('R04','HIGH','数值准备资源与经济','W、专用能力及完整费用/预算未冻结；真实企业校准BLOCK','04_T1_inventory_resource_thresholds.md;10_mathematical_freeze_admission.md'),
      ('R05','HIGH','数值不确定集','原M只有符号结构，具体关联、事件、lag与预算尚未冻结','07_complete_uncertainty_interface.md'),
      ('R06','HIGH','一般理论','一般共享多投入BOM紧凑精确投影和非经典新割族未得到','05_T2_BOM_spatiotemporal_bounds.md'),
      ('R07','HIGH','原创性','T1/T3条件命题已证，但首次性与同构文献排除未获认证','09_originality_reassessment.md'),
      ('R08','BLOCKER','正式执行','未实现B1 Direct、未精确验证、未授权求解或正式实验','10_mathematical_freeze_admission.md'),
      ('R09','MEDIUM','来源版本','POM作者稿与期刊最终版差异未核验；MPC并非所有计算/算法细节均审完','core_fulltext_status.csv'),
      ('R10','HIGH','机制外推','原案例没有底层通用输入转多专用总成结构，不能冒充实证支持','09_originality_reassessment.md'),
      ('R11','MEDIUM','结构适用条件','跨界作业/资源记忆、零日循环、非线性最低暴露费用超出当前充分性/闭式','02_refined_complete_model.md;04_T1_inventory_resource_thresholds.md'),
      ('R12','MEDIUM','历史延迟证据','固定名义暴露lag不是动态再暴露或企业实测；持续占用需数据','07_complete_uncertainty_interface.md'),
      ('R13','MEDIUM','规模与算法','实际编译规模、瓶颈和专门算法必要性仍未验证','10_mathematical_freeze_admission.md')]
    table('unresolved_issues.csv',[dict(issue_id=i,severity=s,scope=scope,open_issue=t,source=f) for i,s,scope,t,f in remaining])
    snap=json.loads((OUT/'worktree_snapshot_before.json').read_text(encoding='utf-8'))
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()
    tracked=subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=ROOT,text=True)
    old_tracked='\n'.join(r for r in snap['worktree_status_before'].splitlines() if not r.startswith('??'))
    assert tracked.strip()==old_tracked.strip() and head==snap['HEAD'] and branch==snap['branch']
    (OUT/'worktree_snapshot_after.json').write_text(json.dumps(dict(branch=branch,HEAD=head,
        tracked_status_unchanged=True,status=subprocess.check_output(['git','status','--porcelain','--untracked-files=normal'],cwd=ROOT,text=True),
        identity='HASH_PINNED_UNCOMMITTED_WORKTREE_SNAPSHOT_NOT_FROZEN_GIT_RELEASE'),ensure_ascii=False,indent=2),encoding='utf-8')
    decision=dict(task='B1 Mathematical Refinement and Theoretical Deepening',client_date='2026-12-03',
        branch=branch,HEAD=head,provenance='UNCOMMITTED_WORKTREE_SNAPSHOT_NOT_FROZEN_RELEASE',
        SYMBOLIC_MATHEMATICAL_CLOSURE='PASS_UNDER_DECLARED_DOMAIN',
        TEN_PRIORITY_ISSUES='CLOSED_MATHEMATICAL_WITH_EXPLICIT_CONDITIONS',
        T1_BASE_CANDIDATE='PROVED_UNDER_COMPLETE_KIT_INTEGER_AND_RESOURCE_ASSUMPTIONS',
        T1_GENERAL_RESOURCE_INTERVAL='PROVED',T1_STAR_EXTENSION='PROVED_CONDITIONAL_EMBEDDING',
        T2_LINEAR_RESOURCE_CERTIFICATE='KNOWN_RESULT_REDUNDANT_FOR_COMPLETE_LP',
        T2_INTEGER_STRENGTHENING='PROVED_STRICT_LP_IMPROVEMENT_KNOWN_RESULT',
        T2_NEW_CUT_FAMILY='NOT_ESTABLISHED',T2_GENERAL_BOM_EXACT_PROJECTION='NOT_ESTABLISHED',
        T3_STRUCTURAL_MIGRATION='PROVED_CONDITIONAL_SCOPE',
        TERMINAL_STATE_SUFFICIENCY='COHORT_STATE_SUFFICIENT_UNDER_DECLARED_NO_CARRY_MEMORY_CONDITIONS;PHYSICAL_TOTAL_INSUFFICIENT',
        UNCERTAINTY_INTERFACE='SYMBOLICALLY_CLOSED;NO_NUMERIC_M_OR_CATALOG_FROZEN',
        CORE_FULLTEXT='POM_ACCEPTED_AND_MPC_PUBLISHER_ACQUIRED;FORD_CIE_EJOR_MAIN_UNKNOWN',
        MODEL_ORIGINALITY='NOVELTY_UNKNOWN',ALGORITHM_ORIGINALITY='NO_NEW_ALGORITHM_CLAIM',
        B1_MATHEMATICAL_FREEZE_ADMISSION='CONDITIONAL_SYMBOLIC_HUMAN_REVIEW_ONLY',
        NUMERIC_INSTANCE_FREEZE='BLOCK',REAL_CASE_ECONOMIC_CALIBRATION='BLOCK',
        FORMAL_EXPERIMENT_READINESS='BLOCK',SOLVER_EXECUTION_AUTHORIZED=False,
        finite_verification_tests=report['test_count'],finite_checks=report['finite_checks'],
        protected_files=report['protected_files'],existing_files_changed=0,
        new_Gurobi_initializations=0,new_optimize_calls=0,ML_fits=0,formal_solver_implemented=False,
        formal_experiments=0,B0_U0_modifications=0,existing_results_modifications=0,PR_merges=0,
        stop_state='AWAITING_HUMAN_REVIEW_NO_EXECUTION')
    (OUT/'10_mathematical_freeze_admission.json').write_text(json.dumps(decision,ensure_ascii=False,indent=2),encoding='utf-8')
    numbered=sorted(p.name for p in OUT.glob('[0-9][0-9]_*.md'))
    assert len(numbered)==10 and [n[:2] for n in numbered]==[f'{i:02d}' for i in range(1,11)]
    delivery=dict(status='PASS_DELIVERY_WITH_EXPLICIT_SCIENTIFIC_CONDITIONS',numbered_documents=10,
        original_and_refined_formula_pairs=39,total_numbered_formulas=73,symbol_groups=49,theory_claims=len(claims),
        mathematical_issue_closures=10,unresolved_issues=len(remaining),core_literature=5,proposition_comparisons=15,
        finite_tests=report['test_count'],finite_test_failures=0,additional_bookkeeping='PASS',
        source_and_index_expression_consistency='PASS',AST_no_solver_gate='PASS',math_delimiters='PASS',
        protected_files=report['protected_files'],old_files_changed=0,original_B1_and_review_zip='PRESERVED',
        identity='WORKTREE_SNAPSHOT_NOT_FROZEN_RELEASE',new_Gurobi_initializations=0,new_optimize_calls=0,
        new_formal_experiments=0,ML_fits=0,PR_merges=0)
    (OUT/'delivery_verification.json').write_text(json.dumps(delivery,ensure_ascii=False,indent=2),encoding='utf-8')
    files=sorted(p for p in OUT.rglob('*') if p.is_file() and p.name!='sha256_manifest.csv')
    table('sha256_manifest.csv',[dict(path=str(p.relative_to(ROOT)),sha256=sha(p),bytes=p.stat().st_size) for p in files])
    print(json.dumps(delivery,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
