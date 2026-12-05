"""Independent final T3 certificate reading; no solver API or modification."""
import hashlib,importlib.abc,importlib.util,json,re,sys
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT)];sys.dont_write_bytecode=True
class NoSDK(importlib.abc.MetaPathFinder):
    def find_spec(self,name,path=None,target=None):
        if name=='gurobipy' or name.startswith('gurobipy.'):raise AssertionError('SDK forbidden')
sys.meta_path.insert(0,NoSDK())
from prefab_b1_execution_v2.protocols import verify,model_for,read
from prefab_b1_execution_v2.execution import code_identity
from prefab_b1_execution_v2.ledger import _journal,_fold,file_hash,verify_result_archive
from prefab_b1_p1.replay import replay

def load(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
if __name__=='__main__':
    assert read(OUT/'gate2_independent_result_gate.json')['passed']
    p=verify(OUT/'t3_protocol.json');outcome=read(OUT/'results/T3/execution_outcome.json')
    assert outcome['status']=='COMPLETE' and read(OUT/'results/T3/authorization.json')['execution_authorized'] is False
    assert read(OUT/'results/GATE2/authorization.json')['execution_authorized'] is False
    run=Path(read(OUT/'results/T3/authorization_issued.json')['run_directory'])
    state=_fold(_journal(run/'ledger.jsonl'),p,run);assert state['done'] and len(state['charged'])==len(state['accepted'])==8
    MPS=load('t3_MPS_readonly',ROOT/'docs/b1_p1_gate1_validation/verification/audit_results.py')
    records=[];values=[];log_count=0
    for t,c in zip(p['tasks'],p['calls']):
        m=model_for(t);folder=run/'tasks'/t['id'];verify_result_archive(folder,1)
        result=read(folder/'result.json');rawfile=run/'calls'/(c['id']+'.json');data=read(rawfile);r=data['raw_result']
        assert data['accepted'] and r['status']=='OPTIMAL' and r['gap']==0
        assert result['status']=='EXACT_Q_CERTIFIED' and result['value_source']=='INDEPENDENT_FIXED_PRE_SCENARIO_OPTIMUM'
        assert result['policy_id']==t['policy_id'] and result['scenario_id']==t['scenario_id']
        assert F(result['Q_exact'])==F(t['expected_Q'])
        policy=read(ROOT/t['policy_file']);pre={n for n,s in m.variables.items() if s['stage']=='PRE'}
        assert pre==set(policy['decisions'])=={n[len('fixed_pre|'):] for n,e,s in m.rows if n.startswith('fixed_pre|')}
        v={n:round(F(str(x))) for n,x in r['values'].items()};assert not m.audit(v)
        assert all(v[n]==policy['decisions'][n] for n in pre)
        objective=m.objectives[0][1].value(v);assert objective==F(t['expected_Q'])
        assert all(abs(F(str(r[k]))-objective)<=F(1,10**7) for k in ('objective','bound'))
        flows={};deliveries={}
        for n,x in v.items():
            parts=n.split('|')
            if parts[0]=='q':flows[parts[1],parts[2],parts[3],int(parts[4])]=x
            elif parts[0]=='y':deliveries[parts[1],parts[2],int(parts[3])]=x
        assert replay(m,flows,deliveries,eta=v['eta'])==v
        ac=dict(c,kind='PRIMARY_SERVICE');MPS.check_mps(folder/'call_001.mps',m,ac,{})
        logs=(folder/'solver.log').read_text(encoding='utf-8');n=len(re.findall('^Optimize a model with ',logs,re.MULTILINE));assert n==1;log_count+=n
        records.append(dict(id=t['id'],policy_id=t['policy_id'],scenario_id=t['scenario_id'],Q_exact=str(objective),full_PRE_fixed=True,
            exact_rows=True,objective_bound_match=True,independent_replay=True,MPS_match=True,raw_sha256=file_hash(rawfile)))
        values.append(int(objective))
    assert values==[2,3,3,2,1,1,2,2] and log_count==8
    for z in read(OUT/'protected_snapshot.json'):assert file_hash(ROOT/z['path'])==z['sha256']
    gate=dict(passed=True,conclusion='PASS_T3_EXACT_Q',reviewer='independent_reviewer',code_sha256=code_identity(),
        T3_protocol_sha256=file_hash(OUT/'t3_protocol.json'),result_outcome_sha256=file_hash(OUT/'results/T3/execution_outcome.json'),
        calls=8,certified_Q=8,actual_Q_sequence=values,strict_flip_left_Q=[2,3],strict_flip_right_Q=[3,2],shared_mask_Q=[1,1],third_cap_Q=[2,2],
        full_PRE_policy_fixed=True,all_rows_bounds_MPS_replay_valid=True,independent_review_Gurobi_initializations=0,
        independent_review_optimize_calls=0,ML_FITS=0,all_execution_authorizations_closed=True,records=records,
        claim_scope='specified synthetic fixed policies/risks only; not equal-budget optimal-policy switching or a general theorem')
    (OUT/'t3_independent_result_gate.json').write_text(json.dumps(gate,indent=2),encoding='utf-8')
    (OUT/'t3_independent_result_review.md').write_text('''# T3独立结果验收

结论PASS_T3_EXACT_Q。独立审阅者只读核验8个原始结果、归档、日志和MPS以及哈希账本；新增初始化0、optimize0。

全部8个单元OPTIMAL、gap0、目标/界闭合并符合冻结独立预期。政策/情景/模型身份一致，全部PRE q/J/X列由固定等式约束，真实解逐列等于冻结政策，未利用单情景重新配置准备行为。原始有理约束、整数界、独立事件重放及8份实际MPS均通过。不能用max–min解返回值替代这些独立Q证书。

真实Q依序为2,3,3,2,1,1,2,2：左政策R1更危险，右政策R2更危险，构成给定微例中严格风险排序翻转；共享组件遮蔽例为1/1，第三物料截断例为2/2。结论限于指定物理条件、固定政策和风险参数，不宣称同预算最优策略切换或一般性定理，不预设ML/后悔方法有效。

Gate2及T3授权均已关闭，无重复Gate1求解。保护快照哈希全保持。真实案例参数BLOCK、B0完整域等价未成立、NOVELTY_UNKNOWN及决策方法未实现继续保留。
''',encoding='utf-8')
    print(json.dumps({k:v for k,v in gate.items() if k!='records'},indent=2))
