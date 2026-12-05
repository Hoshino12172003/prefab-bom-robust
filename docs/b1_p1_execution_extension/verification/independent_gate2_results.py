"""Independent post-run Gate2 result review. Read only; never import SDK."""
from fractions import Fraction as F
from collections import Counter
import csv,hashlib,importlib.abc,importlib.util,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
class NoSDK(importlib.abc.MetaPathFinder):
    def find_spec(self,name,path=None,target=None):
        if name=='gurobipy' or name.startswith('gurobipy.'):raise AssertionError('SDK forbidden')
sys.meta_path.insert(0,NoSDK())
from prefab_b1_execution_v2.protocols import verify,model_for,read
from prefab_b1_execution_v2.execution import code_identity
from prefab_b1_execution_v2.ledger import verify_result_archive,_journal,_fold,file_hash
from prefab_b1_p1.replay import replay

def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def save(n,v):(OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def audit():
    outcome=read(OUT/'results/GATE2/execution_outcome.json');assert outcome['status']=='COMPLETE'
    assert read(OUT/'results/GATE2/authorization.json')['execution_authorized'] is False
    p=verify(OUT/'gate2_protocol.json');issued=read(OUT/'results/GATE2/authorization_issued.json');run=Path(issued['run_directory'])
    state=_fold(_journal(run/'ledger.jsonl'),p,run)
    assert state['done'] and len(state['accepted'])==len(state['charged'])==169 and len(state['completed'])==23
    mps=load('independent_MPS_readonly',ROOT/'docs/b1_p1_gate1_validation/verification/audit_results.py')
    ref={x['instance_id']:x['computed'] for x in read(ROOT/'docs/b1_p1_gate1_validation/independent35_recheck.json')['instances']}
    source=read(ROOT/'docs/b1_p1_prototype/validation_task_manifest.json')
    byid={x['id']:x for x in source['tasks']};stats=Counter();items=[];MPS=0;logs=0
    assert len(list((run/'calls').glob('*.json')))==169
    for t in p['tasks']:
        model=model_for(t);folder=run/'tasks'/t['id'];verify_result_archive(folder,len(t['call_ids']))
        result=read(folder/'result.json');reference=ref[t['id']];expected=read(ROOT/t['case_file'])['expected']
        assert reference['feasible'] and result['status']=='LEXICOGRAPHIC_OPTIMAL_CERTIFIED'
        assert F(result['service'])==F(reference['service']) and F(result['cost'])==F(reference['cost'])
        assert result['policy_analysis']['cohort_ranges']==reference['terminal_ranges']
        canon=lambda ps:{json.dumps(x,sort_keys=True) for x in ps}
        assert canon(result['policy_analysis']['joint_terminal_policies'])==canon(reference['terminal_policies'])
        assert all(x['value_source']=='ROBUST_SOLUTION_ACHIEVED_SERVICE_NOT_EXACT_Q' for x in result['scenario_services'].values())
        text=(folder/'solver.log').read_text(encoding='utf-8');n=len(re.findall('^Optimize a model with ',text,re.MULTILINE));assert n==len(t['call_ids']);logs+=n
        for i,c in enumerate([x for x in p['calls'] if x['task_id']==t['id']],1):
            data=read(run/'calls'/(c['id']+'.json'));r=data['raw_result'];assert data['accepted'] and r['status']==c['expected_status'];stats[r['status']]+=1
            mps.check_mps(folder/f'call_{i:03d}.mps',model,c,expected);MPS+=1
            if r['status']=='INFEASIBLE':
                assert c['kind']=='JOINT_MEMBERSHIP' and c['candidate_policy'] not in reference['terminal_policies']
                assert r['solution_count']==0 and not r['values']
            else:
                assert r['gap']==0;values={n:round(F(str(v))) for n,v in r['values'].items()};assert not model.audit(values)
                raw=c['objective'];v=F(raw['constant'])+sum(F(a)*values[k] for k,a in raw['terms'].items())
                assert v/F(raw['scale'])==F(c['expected_value'])
                assert all(abs(F(str(r[k]))-v)<=F(1,10**7) for k in ('objective','bound'))
                flows={};deliveries={}
                for name,v in values.items():
                    bits=name.split('|')
                    if bits[0]=='q':flows[bits[1],bits[2],bits[3],int(bits[4])]=v
                    elif bits[0]=='y':deliveries[bits[1],bits[2],int(bits[3])]=v
                assert replay(model,flows,deliveries,eta=values['eta'])==values
        items.append(dict(instance_id=t['id'],certified=True,result_status=result['status'],service=result['service'],cost=result['cost'],calls=len(t['call_ids'])))
    assert stats==dict(OPTIMAL=163,INFEASIBLE=6) and logs==MPS==169
    for item in read(OUT/'protected_snapshot.json'):assert file_hash(ROOT/item['path'])==item['sha256']
    assert read(OUT/'historical_integrity_review.json')['passed']
    # T3 zero-solver review: exact same frozen8, every PRE column explicitly fixed.
    q=verify(OUT/'t3_protocol.json');frozen=read(ROOT/'docs/b1_p1_targeted_remediation/t3_exact_q_supplemental_protocol.json')['queries']
    assert len(q['tasks'])==len(frozen)==8
    for t,z in zip(q['tasks'],frozen):
        m=model_for(t);pre={n for n,s in m.variables.items() if s['stage']=='PRE'}
        fixed={n[len('fixed_pre|'):] for n,e,s in m.rows if n.startswith('fixed_pre|')}
        assert pre==fixed and len(m.objectives)==1 and m.objectives[0][0]=='max'
        assert t['policy_id']==z['policy_id'] and t['scenario_id']==z['scenario_id'] and t['expected_Q']==z['expected_Q']
        assert t['model_sha256']==z['model_sha256']==m.fingerprint()
    cert=dict(passed=True,reviewer='independent_reviewer; did not execute solver or author production code',
        conclusion='PASS_ALL_35_CORE_INSTANCES',code_sha256=code_identity(),Gate2_tasks=23,Gate2_calls=169,
        Gate2_OPTIMAL=163,Gate2_expected_INFEASIBLE_memberships=6,Gate1_reused_instances=12,Gate1_reused_calls=44,
        total_original_calls=213,total_instances_certified=35,all_independent_answers_match=True,
        MPS_reviewed=169,log_optimize_blocks=169,independent_event_replay='PASS',all_protected_inputs_unchanged=True,
        T3_supplemental_protocol_review='PASS_ZERO_SOLVER',T3_certified_reuse=0,T3_required_queries=8,
        T3_reuse_reason='No completed call has fixed-all-PRE single-scenario exactQ certificate/model identity',
        source_gate2_outcome_sha256=file_hash(OUT/'results/GATE2/execution_outcome.json'),
        Gate2_protocol_sha256=file_hash(OUT/'gate2_protocol.json'),T3_protocol_sha256=file_hash(OUT/'t3_protocol.json'),
        GUROBI_INITIALIZATIONS_ADDED_BY_REVIEWER=0,OPTIMIZE_CALLS_ADDED_BY_REVIEWER=0,ML_FITS=0)
    save('gate2_independent_result_gate.json',cert);save('gate2_independent_instances.json',items)
    (OUT/'gate2_independent_result_review.md').write_text('''# Gate 2独立结果验收

结论：PASS_ALL_35_CORE_INSTANCES（合并Gate 1历史12例，未重复求解）。独立审阅者重新读取23个任务归档、169个原始调用、169份MPS、全部日志和哈希账本；没有导入/初始化Gurobi，没有修改源码或结果。

Gate2共163次OPTIMAL，6次按预期不可行的联合成员排除检查，均吻合原213清单。6次不是整个实例不可行，不记为零服务。23例词典序服务、费用、每坐标范围和完整联合终端集合均匹配原独立事件穷尽答案，允许不同合法代表解。独立核验目标及界、原始精确整数行、MPS中的层锁定和政策等式、q/y事件重放恢复J/F/X/K，全部通过。Gate1历史结果和全部保护快照SHA保持。

T3补充协议已做零求解审查：8份任务逐一对应原冻结政策、场景、模型、预期Q，完整PRE q/J/X固定集合与所有PRE列相同，单情景服务max目标正确。原213任务没有完全相同的独立精确Q证书，复用数0，仍需8次独立授权查询。不得从T3鲁棒代表解的场景服务推断精确Q。本验收只允许满足用户其它条件后签发T3独立8次授权，不自动运行。

B0完整可行域等价仍NOT_ESTABLISHED，真实案例参数BLOCK、NOVELTY_UNKNOWN、决策方法未实现。35微例数值通过不取代一般理论证明和真实汽车案例校准。
''',encoding='utf-8')
    print(json.dumps(cert,indent=2))

if __name__=='__main__':audit()
