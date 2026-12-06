"""Read-only audit of PR24 inputs. Writes only this independent audit directory.

No model construction, policy enumeration, optimizer, fitting, or formal experiment.
The service certificates check a cut and an inherited GIVEN schedule, not a search.
"""
import csv, gzip, hashlib, json, subprocess, sys
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent; ROOT=OUT.parents[1]
B=ROOT/'docs/b1_r_dual_case_parameterization'; P0=ROOT/'docs/b1_r_p0_classification_literature'
BASE='194328c287ac6ca56fb3b07533f7a88d43128b42'
COUNTS=dict(NEW_GUROBI_INITIALIZATIONS=0,NEW_OPTIMIZE_CALLS=0,ML_FITS=0)
def guard(event,args):
    if event=='import' and args[0].split('.')[0] in {'gurobipy','gurobi','sklearn','torch','tensorflow','xgboost','lightgbm','scipy'}:
        raise RuntimeError('Forbidden audit dependency: '+args[0])
def calls(frame,event,arg):
    if event=='call' and frame.f_code.co_name in {'optimize','fit','partial_fit','fit_transform'}:
        raise RuntimeError('Forbidden audit call')
sys.addaudithook(guard);sys.setprofile(calls)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
def dump(p,j):
    p=OUT/p;p.parent.mkdir(exist_ok=True,parents=True);p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def table(p,rr):
    p=OUT/p;p.parent.mkdir(exist_ok=True,parents=True)
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
def leaves(x,p=''):
    if isinstance(x,dict):
        for k,v in x.items():yield from leaves(v,p+'/'+k)
    elif isinstance(x,list):
        for k,v in enumerate(x):yield from leaves(v,p+'/'+str(k))
    elif type(x) is int or isinstance(x,str) and x.replace('/','').isdigit():yield p,x

def family(p,d):
    a=p.strip('/').split('/');last=a[-1]
    if a[0]=='conserved_atoms':return 'BOM_ATOM_EXPANSION'
    if a[0]=='economic_reference':return {'purchase_counts':'REFERENCE_INPUT_COUNTS','pre_reference_batches':'REFERENCE_ACTIVITY_COUNTS','B_ref':'REFERENCE_COST','beta':'BUDGET_MULTIPLIER'}[a[1]]
    if a[0]=='risk_design':return 'RISK_'+last.upper()
    assert a[0]=='instance',p
    group=a[1]
    if group in {'W','H','budget'}:return {'W':'PRE_WINDOW','H':'POST_HORIZON','budget':'PRE_BUDGET'}[group]
    if group=='nodes':return 'NODE_WAREHOUSE_BOUND'
    if group=='states':
        s=d['states'][int(a[2])]
        if last=='initial':return 'KIT_INITIAL' if s['id']=='KIT' else 'OTHER_INITIAL_ZERO'
        return {'volume':'STATE_ABSTRACT_VOLUME','holding_cost':'HOLDING_COST','bound':'VARIABLE_BOUND','pre_capacity':'SKU_STORAGE_BOUND','capacity':'SKU_STORAGE_BOUND'}[last]
    if group=='orders':return 'ORDER_'+last.upper()
    if group=='scenarios':return 'SCENARIO_CAPACITY_CALENDAR'
    if group=='resources':
        r=d['resources'][int(a[2])];field=a[3]
        if field=='past_occupation':return 'PAST_OCCUPATION_ZERO'
        return ('SOURCE_' if r['interface']=='S' else 'OPERATING_')+{'pre':'PRE_DAILY','total_pre':'PRE_QUOTA','post':'POST_DAILY'}[field]
    if group=='activities':
        act=d['activities'][int(a[2])]
        if a[3] in {'inputs','outputs'}:return 'BOM_INPUT_COEFFICIENT' if a[3]=='inputs' else 'BOM_OUTPUT_COEFFICIENT'
        if a[3]=='resources':return 'RESOURCE_CONSUMPTION_COEFFICIENT'
        if last=='lead':return 'ACTIVITY_LEAD'
        if last=='pipeline_cost':return 'PIPELINE_COST'
        if last=='max_batch':return 'ACTIVITY_BATCH_LIMIT'
        if last=='cost':
            if act['kind']=='PURCHASE':return 'RAW_PURCHASE_PRICE'
            if act['phase']=='POST':return 'POST_INCREMENTAL_COST_ZERO'
            return 'PRE_TRANSPORT_COST' if act['kind']=='TRANSPORT' else 'PRE_PROCESS_COST'
    raise AssertionError(p)

# Per-family interpretation; a numerical relation between synthetic inputs remains D.
SPECS={
'PRE_WINDOW':('准备窗口长度','day','primitive','2/3日为覆盖路径的设计；不是观测提前预警','W=[0,1,2,3]','W不足时禁用不能完成的PRE活动；重新生成日历，不能强求全部库存形态可达'),
'POST_HORIZON':('响应期长度','day','primitive','4/6日设计，与逐活动lead不同','未单列H扫描','改变H须重建情景、截止期及变量界'),
'PRE_BUDGET':('准备费用上限','normalized G cost','derived','B=beta*B_ref；两因子均基于设计','beta=[0,1/2,1,3/2,2]','仅PRE费用；不等于跨两阶段财政支出上限'),
'BUDGET_MULTIPLIER':('预算相对参考费用倍数','dimensionless','primitive','3/2是研究者选定，不是文献比例','[0,1/2,1,3/2,2]','不代表预算执行率或财政比例'),
'REFERENCE_COST':('给定参考日程费用','normalized G cost','derived','sum(input_count*price)+sum(PRE_batch*incremental_cost)','随依赖量重算','参考日程不是最优政策，亦不含PRE运输'),
'REFERENCE_INPUT_COUNTS':('参考每产品一专用件的原料展开量','item','derived','由设计BOM及参考目标展开；不能计作真实数据推导','随BOM重算','参考量不等于事前最优采购'),
'REFERENCE_ACTIVITY_COUNTS':('给定参考日程批数','batch','derived_or_alias','每产品1批及多层中间件需求；采购数为展开副本','随BOM重算','计量元数据；不可作为新增独立观测'),
'BOM_INPUT_COEFFICIENT':('活动的物料投入','item/batch','primitive_recipe','单位1；多层2G+L及I/X；三产品G系数1/2/3','三个BOM家族；未单列系数区间','G的跨产品可替代性由设计资格指定，原汽车数据不支持该新增转换'),
'BOM_OUTPUT_COEFFICIENT':('活动的物料产出','item/batch','recipe_control','全部单位产出1；由批定义指定','随配方重建','不得单改产出而破坏守恒'),
'BOM_ATOM_EXPANSION':('逐状态守恒原子展开','atom/item','derived','原始G/L/X/KIT单位基向量，按BOM递推','随配方重算','守恒记账，不是实测材料质量或体积'),
'STATE_ABSTRACT_VOLUME':('状态单位抽象载荷','abstract load/item','derived','volume=sum(atom_count)','仓容倍率=[1/2,1,3/2]','不是kg或m3；不能估计真实库容'),
'NODE_WAREHOUSE_BOUND':('节点共享仓容安全上界','abstract load','derived','初始KIT+全部PRE采购配额原子+POST G取得总量','倍率=[1/2,1,3/2]','基准值为全系统输入上界，不能检验仓容稀缺；倍率变化须保留初始库存可行'),
'SKU_STORAGE_BOUND':('单状态容量安全上界','item','derived','floor(total_input_mass/volume_s)','依赖量重算','与节点共享容量不同；不是原始max_inventory'),
'VARIABLE_BOUND':('活动产生库存的有限粗界','item','derived','initial+sum(output*max_batch*legal-calendar-day-count)','依赖量重算','原生成器按全部日期计算粗界；合法启动日子集使其仍安全'),
'KIT_INITIAL':('初始齐套件数量','item','primitive','等于全部终端需求4/4/6','[0,1,2,3,4,6]','基准不稀缺；变化时仍计共享库容，且不能假称实测'),
'OTHER_INITIAL_ZERO':('其他初始库存为零','item','primitive_control','隔离设计的初始条件0','未单列','并不证明真实企业无库存'),
'HOLDING_COST':('库存逐日持有费用','normalized cost/item/day','primitive_control','基准0是关闭暴露费用的控制','[0,1/100,1/4]','1/4为应力值，非行业合理区间；正费用破坏T1.2条件'),
'PIPELINE_COST':('每批在途逐日费用','normalized cost/batch/day','primitive_control','基准0；direct.py:87按pipeline_cost*lead*batch计费','未单列在途费用扫描','PR24登记漏/day；当前全零无数值影响，正值前必须更正单位'),
'ACTIVITY_LEAD':('活动完成延迟','day','primitive_or_control','加工/运输1；采购/最终装配0；多层多一道1','未单列lead扫描','设计路径；非Q21弧提前期移植'),
'RAW_PURCHASE_PRICE':('原料单价及相对费用','normalized cost/item (unit output batch)','primitive_normalized','G=1定义计价单位；L=1/2、X=1/4另为设计比例','A选项ratio=[1/4,1/2,1,2]；B网格未独立覆盖','归一化只有单位意义，不能校准费用比例；POST G同价'),
'PRE_PROCESS_COST':('PRE增量加工费','normalized cost/batch','primitive','专用1；中间I=1/4，均非文献数值','[0,1/4,1,2]','不重复加入总成价值；异质多层费用不能直接套T1.2'),
'PRE_TRANSPORT_COST':('PRE增量运费','normalized cost/batch','primitive','1/2为设计','[0,1/4,1/2,1]','不是吨公里运价；正运费且允许下游前置偏离T1.2'),
'POST_INCREMENTAL_COST_ZERO':('POST加工/运输/装配增量费','normalized cost/batch','primitive_control','基准0；源G取得仍收费','当前B网格未单独覆盖POST费用','零仅控制；不能解释为真实免费'),
'ACTIVITY_BATCH_LIMIT':('一次活动启动批数上限','batch/start','primitive_or_alias','专用2、中间3、采购配额等；部分引用需求/源配额','随需求/PRE配额联合更新','资源累计上限仍另受约束；不是独立企业产能'),
'RESOURCE_CONSUMPTION_COEFFICIENT':('每活动批资源用量','resource-unit/batch','primitive_control','资源核全部offset0系数1','未单列','batch/day是日离散资源槽；非实测工时'),
'SOURCE_PRE_DAILY':('准备期原料每日取得能力','item/day','primitive_or_alias','每日上限复制源配额，但另有total_pre限总量','无独立S扫描；PRE_quota含义待拆分','不能把每天额度相加替代总配额'),
'SOURCE_PRE_QUOTA':('整个准备窗原料取得配额','item/PRE-window','primitive','G4/12/12；L6、X2，按设计规模指定','无明确独立S扫描','不能据正常日能力推断真实PRE可用额'),
'SOURCE_POST_DAILY':('POST源补货能力','item/day','primitive','G1/day；L/X0/day','无独立未来补货扫描','未来G补给不为0，偏离T1.2；严重度1/2与1取整有别名'),
'OPERATING_PRE_DAILY':('PRE作业每日能力','batch/day','primitive_or_alias','prepare/ship为2/2/3，中间stage1为3；其他0','PRE_quota=[0,1,2,3]但资源映射未定义','有限形成能力存在；W有-W..0共W+1个启动日槽'),
'OPERATING_PRE_QUOTA':('PRE作业累计能力','batch/PRE-window','primitive','prepare/ship2/2/3，中间stage1=3','PRE_quota=[0,1,2,3]；需分别标识prepare/ship/stage1','混淆不同资源会改变机制；不能全字段同倍率随意赋值'),
'OPERATING_POST_DAILY':('POST作业每日能力','batch/day','primitive','每产品加工/运输/最终装配均2；中间加工2','post_capacity=[0,1,2,4];transport=[0,1,2,3,4]','T1.2的H是有效可达总量，不等于此日能力或本配置H天数'),
'PAST_OCCUPATION_ZERO':('已发生作业占用资源','resource-unit/day','primitive_control','全0且history=[]','未单列','无真实历史占用校准'),
'ORDER_DEMAND':('每产品订单类要求的完整终端件数','complete terminal item','primitive','每类2件；2/2/3个订单类，共4/4/6件','字典提1/2/3扩展，网格未冻结','PR24单位complete order易误读为2条订单；实际为一个类内2件'),
'ORDER_RELEASE':('订单类释放日','day','primitive','全部1，研究者设定','未单列','BTO仅限制相应活动，不能认定汽车VIN释放真实值'),
'ORDER_DUE':('订单截止日','day','alias','全部=POST_HORIZON','随H联合更新','相同截止期控制；不同截止期不满足原阈值条件'),
'ORDER_WEIGHT':('服务指标权重','dimensionless','primitive_control','全部1','未单列','不是企业优先级或财政绩效权重估计'),
'RISK_SEVERITY':('能力损失比例','dimensionless fraction','primitive','{0,1/2,1}设计应力网格，无概率','[0,1/2,1]','外部事件不能标定匿名网络；不同强度取整后可相同'),
'RISK_DURATION':('损失持续期','day','primitive_or_alias','1/2/H设计','[1,2,H]','日历边界截断，持续H时恢复方式期内相同'),
'SCENARIO_CAPACITY_CALENDAR':('每情景逐日剩余能力','resource-unit/day','derived_or_alias','floor(nominal*(1-loss(t)))；未受冲击资源复制nominal','54网格条目+NR/全损/联合事件','6524叶是重复日历；有效RHS25/25/26，非独立观测；没有估计概率'),
}

def source_audit():
    registers=[]
    for p in sorted(B.rglob('*.csv')):
        rr=rows(p);registers.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),rows=len(rr),fields=json.dumps(list(rr[0]) if rr else [],ensure_ascii=False)))
    table('evidence/input_register_inventory.csv',registers)
    evid=rows(B/'parameterized_bom_evidence.csv');groups=defaultdict(list);mapping=[]
    cfgs={p.name:read(p) for p in B.glob('parameterized_case_*.json')}
    assert len(evid)==7813 and len({r['parameter_id'] for r in evid})==7813
    for fn,cfg in cfgs.items():
        expected=dict(leaves(cfg));sub=[r for r in evid if r['parameter_id'].startswith(fn+':')]
        assert len(expected)==len(sub)
        for r in sub:
            ptr=r['symbol'];assert json.loads(r['value'])==expected[ptr]
            f=family(ptr,cfg['instance']);assert f in SPECS
            groups[f].append(r)
            mapping.append(dict(parameter_id=r['parameter_id'],family_id=f,case_id=r['case_id'],source_class='D',legacy_source_type=r['source_type'],value=r['value'],registered_unit=r['unit'],audited_unit=SPECS[f][1],unit_note=SPECS[f][5] if f in {'PIPELINE_COST','ORDER_DEMAND'} else 'see family audit; resource-specific units retained in original row'))
    table('parameter_leaf_family_mapping.csv',mapping)
    fam=[]
    for fid,rr in sorted(groups.items()):
        name,unit,role,reason,sens,limit=SPECS[fid]
        values={c:sorted({r['value'] for r in rr if r['case_id']==c}) for c in sorted(cfgs[p]['case_id'] for p in cfgs)}
        fam.append(dict(family_id=fid,physical_meaning=name,unit=unit,numeric_leaf_count=len(rr),values_by_case=json.dumps(values,ensure_ascii=False),source_class='D',mathematical_role=role,real_data_source='NONE',numerical_DOI='NULL',numerical_page_table_equation='NULL',literature_support='METHOD_ONLY; no numeric/range calibration',method_reference='MA02 DOI 10.1016/S0377-2217(01)00314-9 pp526-527 Eq5; COMMON04 DOI 10.1287/mnsc.1030.0197 pp420-423; POM21 DOI 10.1111/poms.13286 PDF9 Table1; see inherited literature register',normalization='G purchase numeraire=1; other ratios remain independently designed' if any(s in fid for s in ['COST','PRICE','BUDGET']) else 'No empirical normalization asserted',formula_and_upstream_assumptions=reason,baseline_rationale=reason,sensitivity_domain=sens,scope_and_nontransfer=limit,status='CONDITIONAL_GO',admission_scope='Explicit synthetic assumption/derivation only; not empirically calibrated or theory-validated',source_file='docs/b1_r_dual_case_parameterization/generate.py',source_sha256=sha(B/'generate.py')))
    table('independent_parameter_family_audit.csv',fam)
    # Preserve the original 114-family evidence identities without upgrading source to observation.
    inherited=rows(B/'evidence/inherited_114_parameter_families.csv');ar=[]
    for r in inherited:
        ar.append(dict(parameter_id=r['parameter_id'],legacy_admission_status=r['admission_status'],new_ABCD_class='NULL',classification_reason='Published hybrid case/source or missing model mapping; individual observational origin not established. PASS_SOURCE is not A.',unit=r['verified_model_unit'],source_locator=r['exact_source_locator'],source_DOI=r['doi'],conversion=r['conversion_formula'],source_sha256=r['raw_file_sha256'],legacy_candidate_assignment=r['candidate_numeric_BTO_assignment'],remaining_issue=r['remaining_issue'],joint_admission='BLOCK' if r['admission_status']=='BLOCK' else 'CONDITIONAL_GO',scope='Source/structural reuse only; missing BTO assignments remain NULL'))
    assert Counter(r['admission_status'] for r in inherited)==Counter(PASS_SOURCE=42,PASS_DERIVATION=3,CONDITIONAL=32,BLOCK=37)
    table('inherited_114_family_audit.csv',ar)
    dump('evidence/parameter_family_summary.json',dict(numeric_leaves=len(mapping),independent_semantic_families=len(fam),grouping='Cross-case semantic/control families, not distinct numbers, observations or statistical degrees of freedom. Derived/meta/alias rows explicitly separated by role.',category_counts_in_7813={'A':0,'B':0,'C':0,'D':7813},legacy_D_from_design=117,legacy_E=7696,scenario_capacity_leaves=sum(r['family_id']=='SCENARIO_CAPACITY_CALENDAR' for r in mapping),inherited_114=dict(Counter(r['admission_status'] for r in inherited)),all_leaf_ids_unique=True,all_leaf_values_matched=True,unmapped_leaves=0))
    return cfgs

def check_schedule(cfg,cert):
    d=cfg['instance'];acts={a['id']:a for a in d['activities']};states={s['id']:s for s in d['states']};resources={r['id']:r for r in d['resources']}
    # PRE stock starts at zero under frozen direct.py; normal initial inventory enters POST.
    stock=Counter();pending=defaultdict(Counter);usage=Counter();total=Counter();pre_cost=F(0);delivered=Counter();at0=None
    def storage(phase):
        for sid,q in stock.items():assert 0<=q<=states[sid]['bound'] and q<=states[sid]['pre_capacity' if phase=='PRE' else 'capacity']
        for n in d['nodes']:assert sum(stock[s['id']]*s['volume'] for s in d['states'] if s['node']==n['id'])<=n['pre_capacity' if phase=='PRE' else 'capacity']
    for day in range(-d['W'],d['H']+1):
        phase='PRE' if day<=0 else 'POST'
        if day==1:
            at0=dict(stock)
            stock.update({s['id']:s['initial'] for s in d['states']});storage(phase)
        stock.update(pending[day]);storage(phase)
        for ev in (x for x in cert['events'] if x['day']==day):
            a=acts[ev['activity']];q=ev['batches'];arrival=day+a['lead']
            assert a['phase']==phase and ev['arrival']==arrival and 0<=q<=a['max_batch']
            if phase=='PRE':assert arrival<=0;pre_cost+=q*(F(a['cost'])+F(a['pipeline_cost'])*a['lead'])
            if a['order']:
                o=next(o for o in d['orders'] if o['id']==a['order']);assert o['release']<=day and arrival<=o['due'];delivered[o['id']]+=q
            for sid,n in a['inputs'].items():stock[sid]-=q*n;assert stock[sid]>=0
            for rid,kernel in a['resources'].items():
                for off,c in kernel.items():
                    t=day+int(off);usage[phase,rid,t]+=q*F(c)
                    if phase=='PRE':
                        total[rid]+=q*F(c);assert usage[phase,rid,t]<=F(resources[rid]['pre'][str(t)])
                    else:assert all(usage[phase,rid,t]<=F(sc['capacity'][rid][str(t)]) for sc in d['scenarios'])
            for sid,n in a['outputs'].items():
                if arrival==day:stock[sid]+=q*n
                else:pending[arrival][sid]+=q*n
            storage(phase)
    assert all(q<=F(resources[r]['total_pre']) for r,q in total.items()) and pre_cost<=F(d['budget'])
    assert all(delivered[o['id']]<=o['demand'] for o in d['orders'])
    assert pre_cost==F(cert['PRE_cost']) and sum(delivered.values())==cert['complete_orders_delivered']
    return dict(PRE_cost=str(pre_cost),deliveries=sum(delivered.values()),terminal_at0=at0,all_scenario_resource_checks=True)

def mechanisms(cfgs):
    cuts=[];coverage=[];conditions=[]
    certs={x['case_id']:x for x in read(B/'evidence/protective_schedule_certificates.json')}
    for fn,cfg in sorted(cfgs.items()):
        d=cfg['instance'];rr={r['id']:r for r in d['resources']};aa={a['id']:a for a in d['activities']};ss={s['id']:s for s in d['states']};n=len(d['orders'])
        atoms=cfg['conserved_atoms']
        for s in d['states']:
            assert s['volume']==sum(atoms[s['id']].values())>0
            bound=s['initial']+sum(a['outputs'].get(s['id'],0)*a['max_batch']*((d['W']+1) if a['phase']=='PRE' else d['H']) for a in d['activities'])
            assert s['bound']==bound
        for a in d['activities']:
            if a['kind']!='PURCHASE':
                def total_atom(mapping,k):return sum(q*atoms[sid].get(k,0) for sid,q in mapping.items())
                for k in {k for vv in atoms.values() for k in vv}:assert total_atom(a['inputs'],k)==total_atom(a['outputs'],k)
        loss=next(s for s in d['scenarios'] if all(q==0 for q in s['capacity']['ship'].values()))
        assert all(o['weight']==1 for o in d['orders']) and not d['history']
        assert all(s['initial']==0 for s in d['states'] if s['id']!='KIT')
        assert all(a['id'].startswith('pre_ship_') for a in d['activities'] if a['phase']=='PRE' and any(sid.endswith('_D') for sid in a['outputs']))
        assert all(a['resources'].get('ship')=={'0':1} for a in d['activities'] if a['id'].startswith(('pre_ship_','post_ship_')))
        assert all(a['outputs']=={a['id'].replace('pre_ship_','')+'_D':1} for a in d['activities'] if a['id'].startswith('pre_ship_'))
        upper=F(rr['ship']['total_pre']);w=check_schedule(cfg,certs[cfg['case_id']]);assert upper==w['deliveries']==n
        assert all(w['terminal_at0'].get(s,0)==0 for s in ss if s!='KIT' and not s.endswith('_D'))
        # Conserved total atoms bound every node's instantaneous stored load.
        mass=sum(s['initial']*s['volume'] for s in d['states'])
        for a in d['activities']:
            if a['kind']=='PURCHASE':
                r=rr[next(iter(a['resources']))]
                q=r['total_pre'] if a['phase']=='PRE' else sum(min(a['max_batch'],x) for x in r['post'].values())
                mass+=q*sum(ss[s]['volume']*v for s,v in a['outputs'].items())
        assert all(x['capacity']==x['pre_capacity']==mass for x in d['nodes'])
        assert all(s['capacity']==s['pre_capacity']==mass//s['volume'] for s in d['states'])
        assert ss['KIT']['initial']==sum(o['demand'] for o in d['orders'])
        classes={json.dumps(s['capacity'],sort_keys=True) for s in d['scenarios']}
        scenarios={s['id']:s for s in d['scenarios']}
        assert len(cfg['risk_design'])==54
        for meta in cfg['risk_design']:
            sc=scenarios[meta['id']]
            for rid,r in rr.items():
                for t in range(1,d['H']+1):
                    loss_fraction=F(0)
                    if rid==meta['resource']:
                        loss_fraction=F(meta['severity']) if t<=meta['duration'] else F(meta['severity'])*max(F(0),1-F(t-meta['duration'],2)) if meta['recovery']=='RAMP2' else F(0)
                    assert sc['capacity'][rid][str(t)]==int(F(r['post'][str(t)])*(1-loss_fraction))
        cuts.append(dict(case_id=cfg['case_id'],full_transport_outage_scenario=loss['id'],PRE_ship_quota=str(upper),worst_service_upper_bound=str(upper),given_schedule_lower_bound=w['deliveries'],certificate_type='STATIC_CUT_PLUS_EXISTING_GIVEN_SCHEDULE; NO_POLICY_SEARCH',primary_service_value_proved=n,baseline_policy_form='PURE_DEDICATED_DOWNSTREAM_WITNESS_AT_PRIMARY_OPTIMUM',mixed_strict_service_advantage_possible=False,reason='In full POST transport outage, all delivery must use PRE downstream dedicated stock <= PRE shipping quota. Existing pure-dedicated schedule attains quota in every scenario.',warehouse_global_mass_bound=mass,warehouse_scarcity_tested=False,KIT_initial=ss['KIT']['initial'],KIT_scarcity_tested=False,scenario_count=len(d['scenarios']),distinct_capacity_RHS=len(classes),proof_scope='Exact three unchanged baselines; no cost-optimum or general-BOM theorem claim',schedule= json.dumps(w,ensure_ascii=False)))
        items=[
          ('shared_vs_dedicated','CONDITIONAL_GO','G shared recipe exists; dedicated identities U/D distinct','Global robust baseline blocked from showing strict mixed service gain by all-period transport outage'),
          ('kit_bottleneck','BLOCK','KIT required in every final assembly, but stock equals all demand','No scarce-kit mechanism at baseline; lowering KIT is design sensitivity, not existing evidence'),
          ('finite_PRE_formation','CONDITIONAL_GO',f'prepare quota={rr["prepare"]["total_pre"]}; W={d["W"]}; multilevel stage1 separately finite','Finite limits present; T1.2 projection not instantiated'),
          ('shared_warehouse_scarcity','BLOCK',f'Common node cap={mass}, equal whole-system atom upper bound','Constraint exists but baseline cannot isolate storage scarcity; do not infer binding from presence'),
          ('risk_shocks','CONDITIONAL_GO',f'{len(d["scenarios"])} labels / {len(classes)} distinct calendars; design only','Floor aliases; worst-case full transport dominates position incentive'),
          ('optimal_policy_discrimination','BLOCK',f'Static service certificate={n}; pure downstream achieves global service cut','No strict mixed-service benefit possible at baseline; cost ties/policy-set changes not certified'),
          ('P0_T12_test','BLOCK','Required controls listed in inherited theory_projection but not active','No downstream preposition; no future G; exact route-risk/finite aggregate H and common F/J mapping required'),
          ('P0_T3_I1_test','BLOCK','Physical common cuts present; no same-policy paired risk-order or complete optimal-set certificate','No risk-flip causation; I1 remains inherited two-instance witness only'),
        ]
        for mechanism,status,evidence,gap in items:coverage.append(dict(case_id=cfg['case_id'],mechanism=mechanism,status=status,evidence=evidence,unresolved=gap,source_file=fn))
        conditions.append(dict(case_id=cfg['case_id'],two_products_unit_BOM=('PASS' if n==2 and 'intermediate_PRE' not in aa else 'FAIL'),symmetric_demand='PASS',no_downstream_PRE='FAIL',future_source_zero='FAIL',two_mutually_exclusive_surviving_routes_only='FAIL_BROAD_SCENARIO_SET',aggregate_H_equal_to_day_H='NO_SUCH_IDENTITY',zero_holding_pipeline='PASS',sufficient_formation_time='PASS_BASELINE_ONLY',common_F_J_target_capacity='NOT_INSTANTIATED_AS_P0_AGGREGATE_CUT',conclusion='BLOCK_DIRECT_T12_APPLICATION'))
    table('static_baseline_cut_certificates.csv',cuts);table('shared_bom_mechanism_coverage.csv',coverage);table('t12_case_condition_matrix.csv',conditions)
    return cuts

def integrity():
    checked=[]
    for directory in [P0,B]:
        for r in rows(directory/'sha256_manifest.csv'):
            p=ROOT/r['path'];assert sha(p)==r['sha256'];checked.append(dict(path=r['path'],sha256=r['sha256'],status='UNCHANGED'))
    table('evidence/inherited_manifests_verified.csv',checked)
    core=read(ROOT/'docs/b1_r_integrated_research_audit/frozen_physical_core_identity.json')
    for r in core['core_files']:assert sha(ROOT/r['path'])==r['sha256']
    assert sha(ROOT/'docs/b1_architecture_refinement/02_refined_complete_model.md')==core['math_spec_sha256']
    source=read(B/'evidence/source_identity.json');assert sha(Path(source['source_file']))==source['sha256']
    # All original raw rows and headers independently re-read, not just prior extraction summaries.
    from pyxlsb import open_workbook
    raw=json.loads(gzip.decompress((B/'evidence/automotive_raw_snapshot.json.gz').read_bytes()).decode('utf-8'))
    with open_workbook(source['source_file']) as wb:
        assert wb.sheets==list(raw['tables'])
        for sn in wb.sheets:
            with wb.get_sheet(sn) as sh:
                it=iter(sh.rows(sparse=True));assert [c.v for c in next(it)]==raw['headers'][sn]
                assert [[c.v for c in row] for row in it]==raw['tables'][sn]
    history=rows(Path('D:/chatgpt/供给侧BOM/prefab-bom-robust/docs/b1_p1_prototype/history_before_sha256.csv'))
    assert len(history)==20884
    assert all(sha(Path(r['path']))==r['sha256'] for r in history)
    changed=subprocess.check_output(['git','diff',BASE,'--name-only'],cwd=ROOT,text=True).splitlines()
    untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=ROOT,text=True).splitlines()
    assert all(p.startswith('docs/b1_r_joint_admission_audit/') for p in changed+untracked)
    return dict(base_commit=BASE,inherited_manifest_entries=len(checked),frozen_core_files=len(core['core_files']),raw_workbook_12_sheets_rows_equal=True,historical_files_checked=len(history),HISTORICAL_FILES_UNCHANGED=True,FROZEN_BTO_CORE_UNCHANGED=True,P0_FILES_UNCHANGED=True,PR24_FILES_UNCHANGED=True,scope_violations=[],execution_counts=COUNTS,EXECUTION_AUTHORIZED=False)

def main():
    cfgs=source_audit();cuts=mechanisms(cfgs);verified=integrity();verified.update(cut_certificates=len(cuts),numeric_mapping_records=7813,independent_families=len(SPECS),verification='READ_ONLY_INPUTS_STATIC_CERTIFICATES_NOT_FORMAL_EXPERIMENT')
    dump('evidence/audit_static_checks.json',verified)
    print('PASS: all 7813 leaves mapped;',len(SPECS),'families; 3 cut/schedule certificates; baseline/raw/history/core unchanged')
if __name__=='__main__':main()
