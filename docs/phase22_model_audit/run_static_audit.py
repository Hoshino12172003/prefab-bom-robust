"""Read-only Phase 2.2 audit. AST-load pure functions, never import any solver module."""
from pathlib import Path
from hashlib import sha256
from fractions import Fraction as F
from dataclasses import dataclass
from itertools import product
from math import lcm
import ast,csv,json,sys,types,subprocess
import numpy as np

ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
D='artifacts/v25_phase22_20261110_222857/design.py'
M='artifacts/v25_phase22_20261110_222857/direct_diagnostics.py'
B='src/prefab_v25/model.py';S='src/prefab_v25/source.py';DATA='src/prefab_v25/data.py'
P='artifacts/v25_phase21_20261110_212532/run_diagnostics.py'
FROZEN='artifacts/v25_phase22_20261110_222857/'

def digest(p):return sha256(p.read_bytes()).hexdigest()
def rows(rel):
    with (ROOT/rel).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def load(rel):return json.loads((ROOT/rel).read_text(encoding='utf-8'))
def location(rel,text):
    lines=(ROOT/rel).read_text(encoding='utf-8-sig').splitlines()
    return f'{rel}:{next(i for i,line in enumerate(lines,1) if text in line)}'
def table(name,data,fields=None):
    with (OUT/name).open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(data[0]));w.writeheader();w.writerows(data)

def main():
    assert not (OUT/'phase22_model_audit.json').exists(),'Refuse overwrite of audit'
    protected={p for folder in ('src','examples','tests') for p in (ROOT/folder).rglob('*.py')}
    protected.update(p for p in (ROOT/'artifacts').glob('v25*/**/*') if p.is_file() and '__pycache__' not in p.parts)
    protected.update((ROOT/'docs').glob('v25*.md'))
    before={p:digest(p) for p in protected}
    frozen=load(FROZEN+'audit.json');verified=[]
    for manifest in [FROZEN+'sha256_manifest.csv',*frozen['frozen_input_manifests']]:
        for r in rows(manifest):
            assert digest(ROOT/r['path'])==r['sha256'],r['path'];verified.append(r)
    assert len(verified)==915
    assert all(digest(Path(p))==h for p,h in frozen['unchanged_code_sha256'].items())
    branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    dirty=subprocess.check_output(['git','status','--short','--untracked-files=no'],cwd=ROOT,text=True).splitlines()
    # Extract only pure frozen definitions, omitting the import chain which imports gurobipy.
    selected={'Profile','formal_profiles','service_terms','fixed_service','prices','exact_cover'}
    tree=ast.parse((ROOT/D).read_text(encoding='utf-8'))
    module=types.ModuleType('phase22_readonly_pure_audit');sys.modules[module.__name__]=module
    module.__dict__.update(F=F,dataclass=dataclass,product=product,lcm=lcm,np=np,ONE=F(1),WINDOW=14,TOTAL=3003,
        DEMAND=tuple(load('artifacts/v25_phase20_20261110_203851/prospective_manifest.json')['due_counts'][str(t)] for t in range(1,15)),
        RAW=((294,)*14,)*2,LAYERS=('L1','L2','L3'),SEVERITIES=(F(1,4),F(1,2),F(3,4)),DURATIONS={'SHORT':4,'MEDIUM':7,'LONG':11})
    pure=ast.Module(body=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in selected],type_ignores=[])
    exec(compile(pure,D+' [pure AST only]','exec'),module.__dict__)
    module.NR=module.Profile('NR',(F(0),)*3,0,'ABRUPT','NO_RISK_REFERENCE')
    profiles={p.name:p for p in module.formal_profiles()}
    grid=rows(FROZEN+'formal_managerial_scenario_grid.csv')
    assert len(profiles)==len(grid)==55
    assert all([[str(v) for v in a] for a in profiles[r['scenario_id']].factors]==json.loads(r['factor_paths']) for r in grid)
    # Static structural check: shared variables precede the profile loop; no model is built.
    direct=ast.parse((ROOT/M).read_text(encoding='utf-8'))
    build=next(n for n in direct.body if isinstance(n,ast.FunctionDef) and n.name=='build')
    xline=next(n.lineno for n in build.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='x' for t in n.targets))
    loopline=next(n.lineno for n in build.body if isinstance(n,ast.For))
    assert xline<loopline
    witness=next(r for r in rows(FROZEN+'t1_position_value_audit.csv') if r['scenario_id']=='L1_S1_LONG_ABRUPT' and r['budget_id']=='K1' and r['r_PC']=='27/19' and r['delta_O']=='0')
    a=ast.literal_eval(witness['min_cost_witness']);b=ast.literal_eval(witness['no_T1_witness'])
    qa=module.fixed_service(profiles[witness['scenario_id']],a);qb=module.fixed_service(profiles[witness['scenario_id']],b)
    ca=a[0]+F(27,19)*(a[1]+a[2]);cb=b[0]+F(27,19)*(b[1]+b[2])
    assert a==(304,1,0) and b==(304,0,1) and b<a and qa==qb==280 and ca==cb==F(5803,19)
    counterexample=dict(scenario=witness['scenario_id'],K='K1',delta_O=0,costs=['1','27/19','27/19'],budget='5805/19',
        archived_representative=list(a),lexicographically_smaller_feasible_representative=list(b),Q_both=qa,cost_both=str(ca),
        issue='Documented (C,T,O) lexicographic representative not implemented by exact_cover argmin-C/min-O allocation')
    # Independent miniature integer flow enumeration versus the exact frozen pure recurrence.
    old={k:getattr(module,k) for k in ('DEMAND','WINDOW','TOTAL','RAW')}
    module.DEMAND=(2,1,3,2,1);module.WINDOW=5;module.TOTAL=9;module.RAW=((2,1,2,1,2),(1,2,1,2,2))
    miniature=[module.NR,module.Profile('JOINT',(F(1,2),F(1,4),F(3,4)),2,'GRADUAL','TEST'),module.Profile('TRANS',(F(0),F(0),F(1,2)),3,'ABRUPT','TEST')]
    def explicit(profile,x):
        c,t,o=x;paths=profile.factors;states={(0,t,o,0,0,0)}
        for i,due in enumerate(module.DEMAND):
            nxt=set()
            for made,stock,oem,in_prod,in_ship,count in states:
                stock+=in_prod;oem+=in_ship
                for pp,ss,yy in product(range(min(int(paths[0][i]*c)-made,int(paths[1][i]*module.RAW[0][i]))+1),
                    range(min(stock,int(paths[2][i]*module.RAW[1][i]))+1),range(min(due,oem)+1)):
                    nxt.add((made+pp,stock-ss,oem-yy,pp,ss,count+yy))
            states=nxt
        return max(s[-1] for s in states)
    checked=0;feasible=[]
    for x in product(range(7),range(5),range(5)):
        spend=x[0]+F(3,2)*x[1]+F(33,20)*x[2]
        if spend>6:continue
        vals=[explicit(p,x) for p in miniature]
        assert vals==[module.fixed_service(p,x) for p in miniature]
        checked+=3;feasible.append((min(vals),spend,x))
    for allowed in (True,False):
        subset=[v for v in feasible if allowed or v[2][1]==0];best=min((-q,cost) for q,cost,x in subset)
        q,x,spend=module.exact_cover(miniature,4,F(3,2),F(1,10),allow_t1=allowed)
        assert (q,spend)==(-best[0],best[1]) and (q,spend,x) in subset
    for k,v in old.items():setattr(module,k,v)
    screen=rows(FROZEN+'t1_position_value_audit.csv');util=[F(r['minimum_cost'])/F(r['B']) for r in screen]
    bench=rows(FROZEN+'direct_de_scaling_benchmark.csv');recourse=rows(FROZEN+'recourse_necessity_audit.csv')
    assert len(bench)==6 and all(r['status']=='OPTIMAL' and F(r['objective'])==F(r['objective_bound'])==F(r['independent_exact_bound']) and F(r['rounded_matrix_residual'])==0 for r in bench)
    assert len(recourse)==184 and all(r['exact_Q']==r['direct_Q'] for r in recourse)
    assert 'gurobipy' not in sys.modules
    statuses=dict(MODEL_BASELINE_IDENTITY='PASS',TWO_STAGE_NONANTICIPATIVITY='PASS',BUFFER_VARIABLE_VALIDITY='CONDITIONAL',
        BOM_MATERIAL_BALANCE='PASS',COST_AND_BUDGET_VALIDITY='CONDITIONAL',CAPACITY_AND_LEADTIME_VALIDITY='CONDITIONAL',
        UNCERTAINTY_SEMANTICS='PASS',OBJECTIVE_VALIDITY='CONDITIONAL',MULTIPLE_OPTIMA_RISK='BLOCK',OVERALL_MODEL_AUDIT='BLOCK')
    constraints=[]
    def C(module,formula,path,needle,implementation,problem,status,action,recommend,change,source,unit):
        constraints.append(dict(module=module,mathematical_expression=formula,code_location=location(path,needle),current_implementation=implementation,
            issue=problem,affects_correctness='NO_WITHIN_FROZEN_SCOPE' if status=='PASS' else 'AFFECTS_INTERPRETATION_OR_SCOPE',status=status,
            disposition=action,recommendation=recommend,formal_model_change_required=change,parameter_source=source,unit=unit))
    C('Stage-one domain','x_C,x_T,x_O in Z_+',M,'x=tuple(', 'one shared triple outside scenario loop','none','PASS','KEEP','Retain common nonnegative integer x','NO','frozen RSP-C','kit;Pack;Pack')
    C('Economic capital','x_C+r*x_T+r*(1+delta)*x_O <= r*K',M,'model.addConstr(gp.LinExpr', 'exact rational cost row scaled to integers','Costs are deployed-resource values, not separately measured processing/route charges','CONDITIONAL','KEEP','Preserve budget; qualify pricing and inference scope','NO_IMMEDIATE_CHANGE','formal_cost_grid; formal_budget_grid','normalized capital')
    C('Risk guarantee','0<=Z<=3003; Z<=Q_omega for every omega',M,"model.addConstr(z<=service", 'integer Z shared, per-scenario service lower bound','Single-profile managerial solves are not common-policy multi-scenario decisions','PASS','KEEP','Distinguish singleton optima from robust policy','NO','frozen finite profile list','vehicle')
    C('Release floor','0<=n_t*x_C-d_t*K_t<=d_t-1',M,'remainder=a.numerator', 'scenario-specific integer K_t determined by shared x_C','No free inventory addition beyond released fraction','PASS','KEEP','Keep exact kit-level floor','NO','Profile.factors; BOM10/6/4','kit')
    C('Kit inflow','A_i,t=b_i*(K_t-K_(t-1)); b=(10,6,4)',M,'incoming[PROD,component,t]', 'released material only; no second x_C injection','none','PASS','KEEP','Do not add x_C again via generic initial_state','NO','raw BOM + RSP-C','component unit')
    C('Initial stock','I0 nonbattery=source; I0_T1,BEV=x_T; I0_OEM,BEV=x_O',M,'initial=network.initial', 'battery ordinary opening state zero; purchased buffers injected at selected endpoints','Pre-reveal acquisition feasibility assumed, not scheduled','CONDITIONAL','MODIFY','Clarify endpoint-acquisition assumption; schedule pre-period flows only in a separately justified future model','CONDITIONAL_FUTURE','load_prospective; source initial inventories','component;Pack')
    C('Pre-reveal operations','No q_pre variables or pre-reveal capacity calendar',M,'initial=network.initial', 'completed inventory acquired as input state','Cannot claim optimizer itself advances production/transport before tau','CONDITIONAL','ADD','Add explicit modeling assumption in manuscript; add physical prep submodel only if research requires it','NOT_FOR_EXISTING_SCOPE','RSP-C protocol','not implemented')
    C('Arc shared capacity','sum_p q_a,p,t <= C_a,t*gamma_a,t',B,'total <= float', 'production and transport risk RHS; all items share arc','Integer flow gives floor effective capacity','PASS','KEEP','Report raw RHS and integer effective cap separately','NO','XLSB capacity_at_arc','arc flow units/period;Pack/period on battery arcs')
    C('SKU planned-flow upper','q_a,p,t <= U_prod_a,p,t',B,'model.addConstr(q <=', 'only keys present in source','Not an actual fixed committed quantity','PASS','KEEP','Do not convert upper bounds to equalities','NO','max_flow_product_per_arc','item/period')
    C('Group planned-flow upper','sum_p q_a,p,t <= U_group_a,t',B,'model.addConstr(total <= group_cap)', 'only source group keys','none','PASS','KEEP','Keep key-qualified bounds','NO','max_flow_group_per_arc','group flow units/period')
    C('Material incidence','dispatch withdraws a_a,p,c*q at origin; adds q at destination at t+L_a',B,'changes[arc.origin,child,t]', 'compiled conversion recipe and 1:1 transport','No free conversion or second consumption term found','PASS','KEEP','Maintain explicit recipe and identity-transfer separation','NO','BOM+operations; source compiler gates','component/Pack;Pack/vehicle')
    C('Inventory balance','I_n,p,t=I_prev+h_n,p,t+u_n,p,t+arrivals-consumption-y',B,'inventory[key] == last', 'integer conservation at every state and period','Background nonbattery external supply has no separate procurement cost/cap','CONDITIONAL','KEEP','Interpret as conditioned nonbattery supply; not full-system economic procurement','NO_FOR_RSP_C','source nonbattery state/inflow; RSP-C','item')
    C('Fixed lead times','arrival of q_a,p,s only at s+L_a',B,'if t+arc.lead in periods:', 'battery upstream20; production1;transport1;assembly0','No pre-reveal scheduling; zero-lead period-end netting assumes within-period feasibility','CONDITIONAL','KEEP','Limit claim to discrete-period source semantics','NO_FOR_CURRENT_SCOPE','arcs lead times','period')
    C('Available stock lower','I_n,p,t>=0',B,'inventory = model.addVars', 'Gurobi integer variable default LB0 plus source lower bounds','No within-period ordering beyond period-end equations','PASS','KEEP','Do not interpret as subdaily sequence proof','NO','GRB variable defaults; inventory bounds','item')
    C('Physical storage','lo<=I<=hi; I_PROD,i,t+b_i*(x_C-K_t)<=cap_i',M,'inventory[PROD,component,t]+', 'usable plus quarantined components; source per-item bounds','No shared volume capacity; no explicit pre-reveal t0 storage row','CONDITIONAL','KEEP','Current audited budget implies initial bounds redundant; add t0/shared-volume only for expanded scope','CONDITIONAL_FUTURE','initial_inventories; Phase22 storage proof','item, not cubic metre')
    C('Grouped order count','sum_t y_g,t <= |g|',B,'model.addConstr(gp.quicksum(service', 'strict BOM/due grouping; one VIN at most once','Explicit backlog/delay variables not present','PASS','KEEP','Derive unserved/late metrics; do not invent penalized backlog variables','NO','original demands+VIN BOM','vehicle')
    C('On-time service','Q=sum_(g,t<=due_g) weight_g*y_g,t',B,'if t <= order.due:', 'late deliveries feasible, excluded from objective','Late service not necessarily minimized or uniquely scheduled','PASS','KEEP','Do not claim hard due-date satisfaction or delay-cost optimum','NO','demands; weights=1','vehicle')
    C('Holding cost','Not in objective or resource row',M,'model.setObjective(z,GRB.MAXIMIZE)', 'No h*inventory charge','Cannot call model total inventory cost optimal','CONDITIONAL','ADD','Clarify exclusion; require evidence before adding any holding cost','CONDITIONAL_ON_PAPER_SCOPE','no formal h parameter','not specified')
    C('Advance production charge','c_T=r includes finished Pack value',D,'values = (ONE,r,r*(ONE+premium))', 'relative cell/Pack purchase value proxy','No standalone preparation process cost or capacity','CONDITIONAL','MODIFY','Explain integrated acquisition cost; do not label price difference measured incremental conversion cost','NO_IMMEDIATE_PARAMETER_CHANGE','BatPaC model ratio, not company cost','normalized capital/Pack')
    C('Advance transport charge','c_O=r*(1+delta)',D,'values = (ONE,r,r*(ONE+premium))', 'OEM position premium delta in {0,.05,.10,.20}','Sensitivity proxy not measured route charge; delta0 intentionally makes positions equal-price','CONDITIONAL','KEEP','Retain zero control; no economic unique-location claim from it','NO_IMMEDIATE_CHANGE','formal cost grid','normalized capital/Pack')
    C('Post-event operational cost','No flow/production/transport cost objective',M,'model.setObjective(z,GRB.MAXIMIZE)', 'only feasibility and service','Not min C_pre+max C_post','CONDITIONAL','MODIFY','Use budget-constrained maximin service formulation','NO_FOR_CURRENT_SCOPE','Direct build','not specified')
    C('Terminal inventory','I_T determined by balance, no salvage/target/terminal penalty',B,'return inventory, supply', 'unsent final-period flow can leave horizon; no service gain','Cannot infer economical terminal stock or unique schedules','CONDITIONAL','ADD','State terminal boundary and ignore arbitrary irrelevant tails in mechanism attribution','CONDITIONAL_FUTURE','finite 14-period protocol','item')
    C('Risk trajectory','gamma_j,t=1-s_j*w_r(t;d)',D,'def factors(', 'single-layer 27 core +27 gradual +NR; onset1','Pressure-test assumptions, no event-calibrated probabilities','PASS','KEEP','Keep synthetic evidence labels; no Gamma redefinition','NO','formal_managerial_scenario_grid','fraction;period')
    C('Joint risk benchmark','s_j=k_j/4; sum k_j=3; d11 gradual',D,'def benchmark_candidates', '10 candidates; pruned benchmark subsets','Not a probability model or complete managerial joint-risk design','PASS','KEEP','Keep separate scope and subset identities','NO','benchmark manifest/dominance','dimensionless')
    C('Primary objective','max Z subject to all scenario service guarantees',M,'model.setObjective(z,GRB.MAXIMIZE)', 'one single objective; no lexicographic model objectives','Service/cost/representative selection are distinct layers','PASS','KEEP','Do not rewrite as weighted cost objective','NO','Direct build','vehicle')
    C('Representative tie rule','documented min cost then lex(C,T,O)',D,'j = int(np.argmin(cost))', 'exact_cover minimizes C index and uses min O allocation at fixed C','Counterexample (304,1,0) vs (304,0,1) both Q280 cost5803/19','BLOCK','MODIFY','Reconcile document/code and add representative tie test before mechanism experiments','YES_ANALYTICAL_SELECTION_OR_DOCUMENTATION_ONLY','formal screen + pure counterexample','policy tuple')
    C('Spurious dominance inference','Compare all service-optimal policies, not one witness',D,'def exact_cover', 'archives include large optimal sets and price sensitivity','One selected position is not unique economic preference','CONDITIONAL','DROP','Drop unique-location claims unless all-optimal or strict counterfactual evidence supports them','NO_MATHEMATICAL_CHANGE','Phase21A optimal set; Phase22 T1 ablation','set-valued policy')
    table('model_constraint_audit.csv',constraints)
    trace=[]
    for var,formula,path,needle,data,unit,stage,meaning in [
        ('x_C','initial physical (10,6,4)*x_C; usable release via K_t',M,'x=tuple(', 'RSP-C; BOM10/6/4','kit','PRE','purchased balanced component kit at PROD, not each cell SKU independently'),
        ('x_T','I_T1,BEV,0=x_T',M,'initial=network.initial','RSP-C; c_T','Pack','PRE','already completed Pack at T1'),
        ('x_O','I_OEM,BEV,0=x_O',M,'initial=network.initial','RSP-C; c_O','Pack','PRE','already completed and delivered Pack at OEM'),
        ('Z','Z<=Q_omega; max Z',M,'z=model.addVar','3003 selected BEV','vehicle','GUARANTEE','common robust objective variable, not physical stock'),
        ('K_omega,t','floor(gamma_avail*x_C)',M,'release=model.addVars','Profile factor paths','kit','POST_DETERMINED','integer release uniquely fixed by x and revealed scenario'),
        ('A_component,t','b_i*(K_t-K_prev)',M,'incoming[PROD,component,t]','BOM+release','component','DERIVED_POST','numeric symbolic expression, not independent purchase'),
        ('I_omega,n,p,t','inventory balance',B,'inventory = model.addVars','initial_inventories+RSP-C','item','POST','ordinary recourse stock, not additional protective decision'),
        ('q_omega,a,p,t','sum q<=gamma*C; input/output incidence',B,'dispatch = model.addVars','arcs;capacity;BOM;operations','flow item','POST','shared variable type for production and transport on different arcs'),
        ('u_omega,n,p,t','inflow only on network.external',B,'supply = model.addVars','nodes_inflow excluding BATTERY','item','POST','nonbattery exogenous supply, no battery protection injection'),
        ('y_omega,g,t','sum_t y<=|g|; Q=sum timely y',B,'service = model.addVars','demands+strict group BOM','vehicle','POST','deliveries; late possible but no objective credit'),
        ('I_quarantine','b_i*(x_C-K_t)',M,'inventory[PROD,component,t]+','RSP-C physical occupancy','component','DERIVED_POST','not separately spendable inventory'),
        ('backlog/late penalty','not implemented as decision/objective',M,'model.setObjective(z,GRB.MAXIMIZE)','NONE','not defined','ABSENT','can derive counts but no penalty term'),
        ('q_pre/tau scheduling','not implemented',M,'initial=network.initial','prepositioned endpoints assumed','not defined','ABSENT','not an explicit pre-risk production/transport plan')]:
        trace.append(dict(variable=var,formula=formula,code=location(path,needle),data_source=data,unit=unit,stage=stage,meaning=meaning))
    table('variable_equation_code_traceability.csv',trace)
    states=[]
    for state,item,pre,unit,path,cost,exposure,notes in [
        ('battery-supplier_prod','three component SKUs','x_C', 'kit=(10,6,4) components','release -> production1 -> transport1 -> OEM assembly0','c_C=1','L1,L2,L3','usable I and quarantined quantity split; not Cell receipts; all component forms fixed proportion'),
        ('battery-supplier_inv','BEV Pack','x_T','Pack','transport1 -> OEM assembly0','c_T=r','L3','completed before reveal by assumption, not generated by a q_pre decision'),
        ('zp7','BEV Pack','x_O','Pack','OEM assembly0','c_O=r*(1+delta)','no direct L1-L3','delivered before reveal by assumption; still constrained by OEM BOM/capacity/due'),
        ('other battery states','upstream components/transit','NO','component','source upstream lead20','not applicable','no timely regular supply credit','initial/history/inflow battery removed in RSP-C; no free resupply'),
        ('nonbattery branches','engine/gear/seat etc.','NO','source SKU','source paths','no new protection capital','not part of L1-L3 study','source background plus allowed u retained; not symmetric first-stage buffer variables'),
        ('all I[n,p,t]','ordinary recourse inventory','NO','SKU','post-reveal balance','no holding charge','scenario dependent','appearance of inventory is not evidence of first-stage controllable buffer')]:
        states.append(dict(state=state,material=item,first_stage_decision=pre,unit=unit,remaining_path=path,capital_price=cost,direct_exposure=exposure,semantics=notes,code=location(M,'def build(')+'; '+location(P,'def load_prospective()')))
    table('buffer_state_semantics.csv',states)
    issues=[
        dict(id='I01',severity='BLOCK',issue='Documented lexicographic representative inconsistent with archived code/results',evidence=json.dumps(counterexample),required_resolution='Reconcile actual rule and claims; regression test tie representative; no need to change primary objective',formal_model_change='NO_PRIMARY_MODEL_CHANGE',admission_effect='Must resolve before position-mechanism interpretation'),
        dict(id='I02',severity='CONDITIONAL',issue='Pre-reveal production/transport physically assumed, not scheduled',evidence=location(M,'initial=network.initial'),required_resolution='Declare acquired/deployed endpoints and adequate preparation lead time; else separately design pre-risk operational model',formal_model_change='ONLY_IF_EXPANDED_SCOPE',admission_effect='Cannot claim optimizer produces pre-reveal schedule'),
        dict(id='I03',severity='CONDITIONAL',issue='Economic scope is budget-constrained service, not complete cost optimization',evidence='no holding/operating/terminal costs; delta sensitivity not route data',required_resolution='Align manuscript scope or collect economic data before any future formulation change',formal_model_change='ONLY_IF_TOTAL_COST_CLAIM',admission_effect='No fully economic cost-minimization claims'),
        dict(id='I04',severity='CONDITIONAL',issue='Large set of optimal policies; arbitrary Direct witnesses',evidence='Phase21A sets; formal screen equal-cost witness counterexample',required_resolution='Use full optimal set or standardized representative and ablation, report ties',formal_model_change='NO',admission_effect='Do not infer unique preferred inventory position'),
        dict(id='I05',severity='CONDITIONAL',issue='No explicit t0/shared-volume capacity or terminal economics',evidence='only t>=1 source SKU stock bounds; audited budgets make initial item caps redundant',required_resolution='State limited domain; recheck if budgets/physical unit scope expands',formal_model_change='CONDITIONAL_FUTURE',admission_effect='Current finite budget domain only'),
        dict(id='I06',severity='CONDITIONAL',issue='Analytical reducibility remains the frozen algorithm gate',evidence=FROZEN+'analytical_reducibility_audit.md',required_resolution='Keep exact recurrence as baseline; no claim MILP/CCG innovation necessary',formal_model_change='NO',admission_effect='Algorithm innovation remains blocked'),
        dict(id='I07',severity='CONDITIONAL',issue='Risk profiles are synthetic stress design, not empirical event calibration',evidence=FROZEN+'formal_managerial_scenario_grid.csv',required_resolution='Retain stress labels; no changes to scenario set',formal_model_change='NO',admission_effect='No real-event risk guarantee'),
    ]
    table('unresolved_model_issues.csv',issues)
    result=dict(statuses=statuses,buffer_mechanism_experiment_admission='NOT_ADMITTED_PENDING_SCOPE_AND_TIE_RULE_RESOLUTION',
        GO=False,status_encoding='All requested status fields use PASS/CONDITIONAL/BLOCK; GO is a separate admission boolean',
        branch=branch,HEAD=head,preexisting_tracked_modifications=dirty,formal_baseline=FROZEN,
        frozen_git_sha=frozen['git_sha'],verified_manifest_entries=len(verified),model_source_sha256=frozen['unchanged_code_sha256'],
        source_xlsb_sha256=frozen['source_xlsb_sha256'],source_zip_sha256=frozen['source_zip_sha256'],
        pure_static_checks=dict(scenario_vectors_verified=55,shared_x_declared_before_profile_loop=True,
            miniature_policy_scenario_matches=checked,miniature_cover_optima_verified=2,archived_direct_cases_verified=6,
            archived_fixed_policy_Q_pairs_verified=184,representative_counterexample=counterexample),
        budget_utilization_of_min_cost_service_optimal_representatives=dict(rows=len(screen),minimum=str(min(util)),minimum_decimal=float(min(util)),
            under_90_percent=sum(v<F(9,10) for v in util),positive_slack=sum(v<1 for v in util)),
        formal_model_changes=0,formal_data_changes=0,uncertainty_changes=0,Gurobi_imports=0,Gurobi_calls=0,
        optimizer_calls=0,ML_fits=0,formal_experiments=0,PR_merges=0)
    report=r'''# V2.5 Phase 2.2 独立数学模型审查

审查日期：2026-11-30。结论：**OVERALL_MODEL_AUDIT: BLOCK（下一阶段缓冲机制实验准入被阻断，并非已经发现主MILP物料不守恒）**。

冻结主模型是一个数学上自洽的、事前采购到位状态选择与风险后整数运营相结合的预算约束maximin服务模型。它不包含风险前生产/运输排程，也不以总经济成本最小化为目标。能否作为题目所称“经济含义完整的库存配置优化”使用，需先澄清范围。另有可复现的代表政策选取规则与文档不一致，会影响库存位置机制解释，不能直接准入新实验。

本审查只读原代码、配置和归档结果；未导入Gurobi、未运行正式优化、未训练ML、未联网搜集事件、未改模型/数据/风险集/CCG、未合并PR。所有新增产物在本目录，旧材料不覆盖。

## 1. 正式基线及隔离

__BASELINE__

唯一已核验的本研究V2.5 Phase 2.2基线为`artifacts/v25_phase22_20261110_222857/`，audit状态`HOLD_ALGORITHM_INNOVATION_PROBLEM_REDUCIBLE`、formal_design=`FROZEN_EXPERIMENTAL_DESIGN`。审计清单及Phase2.0/2.1/2.1A/2.1B上游共915项SHA全部一致，audit登记的5份模型/数据加载代码SHA全部匹配。

关键构建链：`run_phase22.py → direct_diagnostics.build → audit_joint_policy.prior(run_diagnostics)._block → src/prefab_v25/model.py:_block`。`load_prospective`先调用原XLSB编译器，再筛出3,003 BEV/28严格等价订单组、清零电池原库存并剔除电池历史到货与外生入口。Phase2.0 prospective_manifest.json固定RSP-C、原20/1/1提前期、每日Pack生产/运输294、原OEM装配2000。

`src/prefab_v25/formal.py`仅是更早Phase1六个认证实例入口，不能代替Phase2.2。V3.3动态库存/成本/恢复窗口、Scenario Agent的576条标签和Oracle pilot的98格均不用于本模型正确性或经济性结论。共享XLSB不能建立跨版本等价。

已有证据分别是：55轨迹管理设计、1,944个核心/恢复条件的解析覆盖结果、36个NR参考、184个固定政策服务匹配、6个Direct规模基准、54份既有Direct日志。它们不是本次新实验，也不等同于正式管理MILP全网格已经执行。相关原35项测试归档通过；本次不直接导入原测试fixture，因为其模块链会导入gurobipy，而只做下述纯AST检查。

## 2. 实际两阶段结构与信息时点

令t=1,...,14对应原61–74，风险揭示在新运营窗开始前的τ=0（原60期与61期之间），完整14期风险轨迹在第二阶段已知。代码没有独立τ变量或可优化揭示时间；时点由RSP-C协议固定。

第一阶段只有`x=(C,T,O)∈Z_+^3`，分别是T1生产节点组件kit、T1成品Pack、OEM成品Pack；共同经济预算`c_C C+c_T T+c_O O≤B`。x在情景循环外只建一次；`initial`中的T/O表达式引用同一组x；每个情景的释放K均由同一C和其γ精确确定，不是不同情景选择不同事前库存。Z是共同服务保证辅助变量，不是另一种库存。

实际目标是：

\[
\max_{x\in\mathbb Z_+^3,\ c^Tx\le B}\ \min_{\omega\in S}Q_\omega(x),\quad
Q_\omega(x)=\max_{(I,q,u,y,K)\in Y(x,\omega)}\sum_g\sum_{t\le d_g}y_{g,t}.
\]

Direct等价为max Z，0≤Z≤3003，Z整数，且每个ω均有Z≤其按期数。不是`min C_pre+max C_post`；准备成本只在预算行出现。单情景独立优化是风险专用最优政策，不是同一未知风险下的自适应第一阶段；多情景Direct才共享一个鲁棒x。不能把各单风险解按ω拼接成实施政策。

第二阶段的q、I、u、y、K均使用不同`s{i}`前缀，在揭示后可依轨迹调整。完整轨迹已知是两阶段假设，不是多阶段逐日揭示。若论文声称未来风险逐期未知，则该信息结构不适用，需另案修改，不能在本次审查中补非预见性约束。

## 3. 缓冲形态、物理路径与准备可实施性

|第一阶段变量|τ时点实物|风险后路径与最早可用|经济口径|
|---|---|---|---|
|C|PROD三种组件物理量10C/6C/4C|放行、生产1期、运输1期，最快t3支持BEV|c_C=1，每kit组件内容价值|
|T|T1库存节点完成Pack T|运输1期，最快t2支持BEV|c_T=r，完整Pack价值|
|O|OEM zp7完成Pack O|装配0期，最快t1支持BEV|c_O=r(1+δ)，下游到位价值|

三者确为共同主动决策，并改变追索可行域；不只是把普通inventory变量重命名。普通I是风险后结果。x_C没有再经通用initial_state重复注入：Phase2.2直接使用零电池背景initial，只有累计放行增量进入可用组件账本。T/O是不同地点独立购买的资源，不要求再为T/O附加一个x_C，因完整Pack价格已含组件内容，否则会重复计价。

**但没有风险前q_pre、生产/运输提前期安排或准备阶段能力约束。** 模型直接假定可以在τ前按报价取得上述已到位形态。因此它是“保护库存到位状态的采购/配置”，不是证明预生产、预运输计划在给定事前时窗可执行。r与δ可作为整体到位价代理，不能声称已逐笔核算准备加工费、路线运费和持有费。

电池分支是唯一新增第一阶段缓冲；发动机、齿轮、座椅等仍有普通库存与流，但没有对应x和资本决策。不能将电池位置结论推广到全部BOM。RSP-C电池普通库存/在途信用为0、无常规电池外生注入；零保护政策得到0 BEV，是该保护覆盖研究的已知基线，不是整个汽车网络正常运营为0。

## 4. 追索约束及物料核算

以a=(i,j)、提前期L_a、转换系数a_{a,p,c}记号，所有数量变量非负整数。

\[
\sum_pq^\omega_{a,p,t}\le C_{a,t}\gamma^\omega_{a,t},\quad
q^\omega_{a,p,t}\le U^{prod}_{a,p,t},\quad\sum_pq^\omega_{a,p,t}\le U^{group}_{a,t}.
\]

后两项仅在相应源键存在时建立。电池两弧容量均294，风险剩余比例3/4、1/2、1/4时整数有效上界220、147、73；不能把小数RHS当可发运半Pack。其他弧按源容量、品项/组上限保留。

\[
I^\omega_{n,c,t}=I^\omega_{n,c,t-1}+h_{n,c,t}+u^\omega_{n,c,t}
+\sum_{a=(i,n),p:s+L_a=t}q^\omega_{a,p,s}
-\sum_{a=(n,j),p}a_{a,p,c}q^\omega_{a,p,t}
-\sum_{g:(n,c)=(n_g,g)}y^\omega_{g,t}.
\]

q在发运/加工开始期扣原料，只在t+L_a进入目的状态。Pack生产每次严格扣10/6/4组件，Pack运输扣/加同SKU各1；车装配消耗该订单配置的完整BOM。源49条单位自关系不作为制造自耗，1:1移库来自operations。原源编译器有非整数配方、缺容量、VIN特异系数与BOM/lead gate。

零提前期弧允许同一期净额流转，当前网络无创造物料的转换循环；这是期级可行性，不是日内排程证明。上游电池lead20超出14期，且无其常规开盘库存/在途供给，所以不能靠无价电池入口替代保护资本。非电池u仅在源允许键上创建、无单独采购费用/额外逐日上限，研究因此条件于该背景，不是全BOM经济采购规划。

\[
K^\omega_0=0,\quad K^\omega_t=\lfloor\gamma^{avail}_{t,\omega}C\rfloor,\quad
A^\omega_{i,t}=b_i(K^\omega_t-K^\omega_{t-1}),\quad b=(10,6,4).
\]

floor由`0≤nC-dK≤d−1`精确表达；释放累计不降，总释放≤C。I可用与未释放占位分别核算：`I_PROD,i,t+b_i(C−K_t)≤upper_i`。其他I仅在源存在对应逐SKU键时使用上下界。没有共享立方米库容；T1的BEV Pack没有源逐SKU库容上限。没有明确t0上界行；但本冻结最大B下C≤floor(1.57×1073)=1684，最大组件物理量16840＜99999，OEM Pack的开期数量也低于其99999上限；当前域补查已有源上限不会改变最优值。预算或实例扩大须重新检查，不能无条件外推。

\[
\sum_ty^\omega_{g,t}\le |g|,\quad Q^\omega=\sum_{g,t\le d_g}y^\omega_{g,t}.
\]

严格订单聚合保留node/BOM/due/weight，交付总数限制防同一VIN重复服务，源Pack每BEV1个。迟交可以发生但不计按期目标，不存在独立backlog、延期惩罚或强制全部到期满足约束。期末存货和无关末期发运可多解，无终端残值/库存目标；不得将某个求解器末期库存当经济最优储备。

## 5. 成本、资金及下游偏好

基准`c=(1,27/19,(27/19)(1+δ))`，r另取1.30、1.57；δ∈{0,0.05,0.10,0.20}。B=rK，K=215/644/1073。成本通过最小公倍数变成整数预算行，未添加C+T+O≤K。K是T1 Pack价值等价预算，不是总保护单位上限。c_C单位kit，c_T/c_O单位Pack；B单位归一化资本，不是未换算美元。

模型没有免费购买保护资源，三个正价格与预算确实限制x；但准备工序、运输、持有、运营与报废/终端经济账没有逐项成本。Pack/kit比来自外部工程成本模型，δ是敏感性假设，不能将其称为源企业观测的边际定位费。

若δ=0，T1和OEM价格相同，OEM已绕过运输与其风险，存在物理可达性弱支配，不能据此断言OEM在现实中无条件最佳。δ>0提供资金与可达性权衡；组件更便宜也可能被选择，故并不是“全部物料免费推进下游”。这些是参数化投资比较，不是全成本最小化。

__UTIL__

上述是每个条件下的最低成本服务最优代表，不等于每一个Direct解都会选最低成本。余量可能是整数不可分导致，不能仅凭有正余量判定预算无效。若未来出现较大余量，应同时检查源容量、释放与到期前缀上界，而非补造成本。

## 6. 冻结不确定集

小写γ为剩余可用/能力比例，不是事件预算Γ。Phase2.2没有Γ参数。核心s∈{1/4,1/2,3/4}、d∈{4,7,11}、统一从t1开始，一次只激活一个L1/L2/L3：27核心；另27渐进恢复；再加NR共55物理向量。ABRUPT在d+1全恢复；GRADUAL的损失依次s（至d）、2s/3、s/3、0（d+3起）。L1是新预置组件累计放行，不是V3 Cell receipts。

联合计算基准另按三个严重度份额总和3/4构造10条长期渐进候选；支配筛选保留003和300两条，单场景基准使用003，双场景基准使用003与300，111组合另作校验。不是所有55轨迹都放在同一个maximin。55个物理轨迹与16个服务等价类不同。不得把归并服务证书解释为事件样本独立性。

全部幅度、持续期、恢复为压力测试/敏感性；物理节点/容量/提前期有源数据依据，但无本案例真实事件概率校准。本轮不补证、不改参数，不增加或删除场景。

## 7. 目标层次、多解与明确反例

Direct构建代码仅`setObjective(Z,MAXIMIZE)`，未调用setObjectiveN，不是词典序多目标，也不包含准备成本+运营成本加权和。解析exact_cover以最小投入判断服务目标能否达成，再二分获得最大服务；它返回最低成本服务最优代表，但不是Direct模型新增的第二目标。

**已证实的文档—选择规则不一致：** `docs/v25_phase22_formal_experiment_freeze.md`要求最低成本后按(C,T,O)词典序固定代表，但`exact_cover.requirement`先对C取argmin，固定C后取满足服务的最少O，再用T配齐。δ=0时相同T/O价格会令该规则偏向T，不等于先最小化T的(C,T,O)词典序。

冻结`L1_S1_LONG_ABRUPT / K1 / r=27/19 / δ=0`的代表为**(304,1,0)**；同表禁T1最优代表为**(304,0,1)**，在全开模型也可行。二者服务均280，资本均5803/19≤5805/19；后者词典序更小。本次用真实冻结纯函数独立计算复核，未求解MILP。不能因原记录出自禁T1实验就否定其在允许T1时仍可行。

此反例不否定Q值、预算、BOM正确性，却阻断将单一代表中的T1/OEM分量当成唯一配置偏好的机制结论。原测试只检查最优服务、成本和代表可行，没有检查所声明的全序tie-break。必须先统一文档与实际代表规则、补测试，并报告全最优集合/严格消融证据；本审计不擅自替换代表或改正式目标。

既有Phase2.1A/2.1B已报告大量等价最优政策；Phase2.2的T1核心价值为109/972，最大171辆，指标签网格中的现有消融结果，含共享服务证书，不是独立事件频率。只比较任意两个Direct见证容易误归因；既有全最优范围和禁位置证据应优先使用。

## 8. 静态验证及证据边界

__CHECKS__

从AST提取的纯函数与正式文件逐字同源，但未加载其会导入Gurobi的上游模块；显式小网络枚举是新做的无求解器检查，不伪称原35项测试重新执行。已有184固定政策匹配和6个Direct基准的状态、目标/界和整数残差仅从冻结结果重验，本次未重新优化。原日志与清单保持原字节。

解析证书已将固定政策服务化为`Q_ω=min(3003,O+h_ω,O+T+f_ω(C))`，有限集合只需取h、f的情景最小值。这说明模型仍有非平凡路径/到期损失，但在该范围不需要大型整数追索优化。算法硬门继续HOLD，不得为了实验准入改变风险造难度。

## 9. 准入状态及必须解决事项

__STATUS__

用户要求各字段仅PASS/CONDITIONAL/BLOCK，同时又给总体GO。本报告采用三态，另以JSON的GO=false和buffer_mechanism_experiment_admission表示准入，不将BLOCK写成GO。

**已确认事实**：唯一冻结基线、共同事前x、可依完整风险轨迹调整的追索、kit/Pack单位和BOM、资本行、源容量/固定提前期、有限压力集、单目标最坏服务。**尚未确认**：风险前实际产运可实施性、逐项完整经济成本、真实定位溢价、唯一位置偏好与全风险现实代表性。

**必须解决后再准入**：I01代表选取文档/代码不一致；I02明确研究是预定位状态采购还是风险前调度；I03明确是资金约束服务配置还是总成本库存优化；I04为位置结论提供全最优集合或统一选择与反事实规则。不能临时补成本、改加权目标或改风险来绕过问题。

**可保持不变**：主maximin服务结构、共同x、floor放行、BOM/物料平衡、当前预算域的容量/提前期、整数追索与冻结风险数据。未发现需要为修复主物料守恒而改代码的证据。

**是否进入缓冲机制实验：不予无条件准入，OVERALL=BLOCK。** 该阻断针对研究声明与位置归因/经济语义的未解决问题，不是把模型判为不可行。解决上述问题、另行复审后才能决定实验范围；本轮结束等待审查，不执行任何新实验。

## 10. 原始代码定位

__CODE__

逐模块KEEP/MODIFY/ADD/DROP审查见model_constraint_audit.csv；变量追溯见variable_equation_code_traceability.csv；状态语义与未决问题分别见buffer_state_semantics.csv、unresolved_model_issues.csv。ADD/MODIFY是建议，不代表已实施。目录JSON保存输入哈希与静态结果，未覆盖其他审计材料。
'''
    report=report.replace('__BASELINE__',f'分支`{branch}`；HEAD`{head}`。预先存在的tracked修改：\n\n'+ '\n'.join('- `'+v+'`' for v in dirty))
    report=report.replace('__UTIL__',f'本次只读计算1,944行正式核心/恢复条件的最低成本服务最优代表：最小预算利用率为{float(min(util))*100:.6f}%，1,876行存在正余量，但没有一行低于90%。这不支持“预算普遍远大于实际使用资本”。原经济预算确实存在且有约束作用；服务也可能受容量/时序/到期前缀限制，不能据最优代表推断所有解的影子价格。')
    report=report.replace('__CHECKS__',f'915条冻结manifest通过；5份模型代码身份通过；55条完整风险向量通过；共享x位于情景循环外；小网络显式枚举与冻结递推核对{checked}个政策—情景值、2个最优覆盖目标；词典序反例精确成立。')
    report=report.replace('__STATUS__','|状态字段|判定|\n|---|---|\n'+'\n'.join(f'|{k}|{v}|' for k,v in statuses.items()))
    references=[(M,'def build('),(M,'remainder=a.numerator'),(B,'def _block('),(S,'def compile_network('),(P,'def load_prospective()'),(D,'def factors('),(D,'def exact_cover('),(D,'j = int(np.argmin(cost))')]
    report=report.replace('__CODE__','\n\n'.join(f'- [{location(p,t)}]({ROOT.as_posix()}/{location(p,t)})' for p,t in references))
    (OUT/'phase22_model_audit.md').write_text(report,encoding='utf-8')
    assert all(digest(p)==h for p,h in before.items()),'Existing source/data/artifact changed'
    result['protected_existing_files_unchanged']=len(before)
    (OUT/'phase22_model_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    table('input_sha256_manifest.csv',[dict(path=str(p.relative_to(ROOT)),sha256=h) for p,h in sorted(before.items())])
    (OUT/'static_check_results.json').write_text(json.dumps(result['pure_static_checks'],ensure_ascii=False,indent=2),encoding='utf-8')
    table('audit_output_sha256_manifest.csv',[dict(path=p.name,sha256=digest(p)) for p in sorted(OUT.iterdir()) if p.is_file()])
    print(json.dumps(dict(statuses=statuses,static_checks=result['pure_static_checks'],protected_files=len(before),Gurobi_calls=0),ensure_ascii=False))

if __name__=='__main__':main()
