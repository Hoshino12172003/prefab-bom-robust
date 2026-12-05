"""Review tables from the implemented contract; no optimization or new research."""
import csv
import json
from fractions import Fraction as F
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from prefab_b1_p1.synthetic import catalog


def table(name,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


if __name__=='__main__':
    fields=[]
    for path,dtype,unit,meaning in [
        ('schema_version','string','ID','B1-P1-0.1; no automatic version migration'),
        ('id','string','ID','instance identity, not model feature'),('scope','string','category','RAW_CASE vs synthetic scope'),
        ('W','integer>=0','day','elapsed preparation window; W+1 date labels'),('H','integer>=1','day','post-reveal horizon'),
        ('budget','rational>=0','declared monetary or normalized unit','same account as secondary objective'),
        ('order_mode','enum','category','BTO only; MTS rejected'),('plan_mode','enum','category','FIXED or UPPER globally before uncertainty'),
        ('cost_accounting','enum','category','FLOW_INCREMENTAL_NO_TERMINAL_VALUE'),
        ('qualification_source','string','source locator','fixed physical and batch qualification'),
        ('zero_event_order','map<phase,list<activity>>','ex-ante ordered subevent IDs','explicit full zero-day topological order; no implicit intraday schedule completion'),
        ('parameter_evidence.*','object','source/category/unit','all active numeric groups have traceable evidence; UNKNOWN blocked'),
        ('nodes[].id','string','ID','legal physical node'),('nodes[].pre_capacity','rational>=0','storage-volume unit','dedicated protective preparation allowance'),
        ('nodes[].capacity','rational>=0','storage-volume unit','common reveal/post capacity includes N+X or F+L'),
        ('states[].id','string','ID','qualified physical/batch label'),('states[].node','string','node ID','fixed physical location'),
        ('states[].material','string','SKU ID','physical grouping across labels'),('states[].unit','string','material unit','explicit unit required'),
        ('states[].volume','rational>=0','volume/material unit','common volume coefficient across physical labels'),
        ('states[].initial','integer>=0','material unit','already qualified normal stock; not borrowed in prep'),
        ('states[].terminal','boolean','qualification','protective endpoint allowed or X=0'),
        ('states[].locked','boolean','qualification','fixed protected cohort class; never chosen by optimizer'),
        ('states[].bound','integer>=0','material unit','finite bound at least independent gross supply proof'),
        ('states[].pre_capacity','integer>=0','material unit','physical SKU dedicated preparation capacity'),
        ('states[].capacity','integer>=0','material unit','physical SKU common storage across all labels'),
        ('states[].holding_cost','rational>=0','cost/(material unit day)','node-only carrying/opportunity charge, no pipeline duplication'),
        ('activities[].id','string','ID','fixed qualified activity'),('activities[].phase','enum','category','PRE or POST'),
        ('activities[].kind','enum','category','PURCHASE PRODUCTION TRANSPORT ASSEMBLY'),
        ('activities[].inputs','map<string,positive integer>','material unit/batch','all inputs consumed together at start'),
        ('activities[].outputs','map<string,positive integer>','material unit/batch','all outputs received together at completion'),
        ('activities[].lead','integer>=0','day','fixed start-to-completion lag; zero still has ordered subevents'),
        ('activities[].max_batch','integer>=0','batch/start slot','finite qualified activity bound'),
        ('activities[].cost','rational>=0','cost/batch','purchase value OR incremental process/transport expenditure by kind'),
        ('activities[].pipeline_cost','rational>=0','cost/(batch day)','pipeline opportunity charge only'),
        ('activities[].resources','map<resource,map<offset,rational>>','resource quantity/batch','fixed daily convolution; S at completion; D at departure'),
        ('activities[].order','order ID or NULL','ID','only POST final assembly, one car batch'),
        ('resources[].id','string','ID','shared resource row'),('resources[].unit','string','declared resource unit','daily available amount in one resource day'),
        ('resources[].interface','enum','category','S supply completion, P production/occupancy, D transport departure'),
        ('resources[].pre','map<day,rational>=0','resource quantity/day slot','exact -W..0 support'),
        ('resources[].total_pre','rational>=0','resource quantity/window','dedicated total preparation quota; not true spare capacity'),
        ('resources[].post','map<day,rational>=0','resource quantity/day slot','gross post and complete occupation tail support'),
        ('resources[].past_occupation','map<day,rational>=0','resource quantity/day slot','known OTHER past jobs; unique history occupation derived separately'),
        ('orders[].id','string','ID','BTO order class; full VIN list in raw compilation'),
        ('orders[].state','state ID','ID','unique completed car state; no cross-order withdrawal'),
        ('orders[].demand','integer>=1','complete vehicles','upper bound; partial class means whole vehicles'),
        ('orders[].release','integer>=1','post day','assembly and delivery eligibility'),('orders[].due','integer>=release','post day','on-time service cutoff'),
        ('orders[].weight','positive integer','weighted service/vehicle','explicit common service unit'),
        ('history[].id','string','ID','unique remaining historical lot'),('history[].state','state ID','ID','qualified destination state'),
        ('history[].quantity','positive integer','material unit','fixed quantity, unchanged by delay'),('history[].dispatch','integer<=0','relative day','past start'),
        ('history[].arrival','integer>=1','relative day','nominal remaining lot arrival'),('history[].in_initial','false','identity constraint','reject double counting'),
        ('history[].occupation','map<resource,rational>=0','resource quantity/material unit','optional fixed continuous occupation'),
        ('plans[].day','integer in1..H','post day','sum all same-day subevents'),('plans[].amount','integer>=0','plan unit','fixed or upper amount, independent model interpretation'),
        ('plans[].activities','map<activity,positive integer>','plan unit/batch','output flow metering, no repeated output allocation'),
        ('scenarios[].id','string','ID','finite nonempty catalog identity'),('scenarios[].capacity','map<resource,map<day,rational>>','resource quantity/day slot','complete capacity profile including tail'),
        ('scenarios[].history_delay','map<lot,integer>=0','day','explicit delay; departure outage alone never creates it'),
        ('scenarios[].release','map<locked state,map<day,rational in[0,1]>>','cumulative fraction','nondecreasing at0..H; floor times protected X'),
        ('fixed_terminal','optional complete map<state,integer>=0','material unit','fixed-policy diagnostic, not scenario-specific policy')]:
        fields.append(dict(field=path,dtype=dtype,unit=unit,semantics=meaning,source_rule='Exact input plus parameter_evidence group and qualification_source; no missing-value imputation'))
    table('instance_schema_fields.csv',fields)
    hypotheses=[];risk=[]
    for c in catalog():
        d=c['instance'];name=d['id']
        theory='T1_STAR' if name=='T1_star' else 'T1_TWO_RISK' if name.startswith('T1_') else 'T2_CLASSICAL_INTEGER' if name.startswith('T2_') else 'T3_REMAINING_CONVERSION' if name.startswith('T3_') else 'NONE_GENERAL_INTERFACE'
        hypotheses.append(dict(instance_id=name,theory_scope=theory,evidence='SYNTHETIC_VERIFICATION_ONLY',
            kit_conversion='ONE_COMPLETE_SHARED_KIT' if theory.startswith('T1') else '10/6/4' if name.startswith('B0_') else 'EXPLICIT_INPUT_OUTPUT_COEFFICIENTS',
            formation_scope='WINDOW_AND_DECLARED_DAILY_OR_TOTAL_RESOURCES',
            recourse_scope='ONLY_ONE_FINAL_COMPLEMENT_FAMILY_PER_RISK' if theory.startswith('T1') else 'BOTH_FINAL_FAMILIES_AVAILABLE; REMAINING_CONVERSION_CAP' if theory.startswith('T3') else 'EXPLICIT_FINITE_SCENARIOS',
            cost_scope='LINEAR_NONNEGATIVE_SYNTHETIC_INCREMENTAL_FLOW_COSTS',
            holding_theory_applicable=False if name in ('legal_JIT','nonzero_exposure','pipeline_cost') else True,
            claim='CONDITIONAL_MATHEMATICAL_REFERENCE_NOT_NOVELTY_CERTIFICATION'))
        resources={r['id']:r for r in d['resources']}
        for w in d['scenarios']:
            changed=[];days=[];severity=[]
            for h,profile in w['capacity'].items():
                for t,cap in profile.items():
                    normal=F(resources[h]['post'][t])
                    if F(cap)!=normal:
                        changed.append(h);days.append(int(t));severity.append(str(1-F(cap)/normal))
            risk.append(dict(instance_id=name,scenario_id=w['id'],source_id='SYNTHETIC_'+w['id'] if changed else 'NOMINAL_OR_EXPLICIT_RELEASE_REFERENCE',
                interfaces=';'.join(sorted({resources[h]['interface'] for h in changed})),
                affected_resources=';'.join(sorted(set(changed))),incidence='1 for listed scenario-source to listed affected resources;0 otherwise',
                onset=min(days) if days else None,duration=len(set(days)) if days else 0,
                severity=';'.join(sorted(set(severity))) if severity else '0',recovery='explicit complete capacity arrays; outside horizon unclaimed',
                combination_rule='FINITE_ENUMERATED_CATALOG; no implicit combinations',
                history_delay_json=json.dumps(w['history_delay'],sort_keys=True),cumulative_release_json=json.dumps(w['release'],sort_keys=True),
                parameter_basis='DESIGN_FACTOR_PREDECLARED_NO_ORACLE_CALIBRATION'))
    table('small_instance_hypotheses.csv',hypotheses);table('risk_parameter_register.csv',risk)
    formulas=list(csv.DictReader((ROOT/'docs/b1_architecture_refinement/formula_index.csv').open(encoding='utf-8-sig')))
    groups=[('direct.py::timeline/schema.py::zero_order','IMPLEMENTED',range(1,3)),
            ('direct.py::build_direct PRE balance,terminal,resources,storage','IMPLEMENTED',range(3,9)),
            ('direct.py exposure and flow cost; replay.py::operational_accounting','IMPLEMENTED',range(9,13)),
            ('direct.py K floor and reveal common storage','IMPLEMENTED',range(13,16)),
            ('direct.py POST balances,resources,stock and BTO demand','IMPLEMENTED',range(16,24)),
            ('replay.py::operational_accounting','DERIVED_RECORDS_NOT_EXTRA_DECISIONS',range(24,26)),
            ('direct.py plan;schema.py history;direct.py shared PRE','IMPLEMENTED',range(26,29)),
            ('execution.py::execute_layers; direct.py all-scenario feasibility','IMPLEMENTED_UNSOLVED',range(29,34)),
            ('execution.py::policy_set_queries','IMPLEMENTED_MOCK_TESTED_NOT_SDK_EXECUTED',[34]),
            ('risk.py::generate_scenarios','SMALL_EXACT_EVENT_IMAGE_TESTED',[35,36]),
            ('risk.py::deduplicate','SAFE_COMPLETE_PARAMETER_EQUALITY_ONLY_NOT_ALL_FEASIBLE_SET_EQUIVALENCE',[37]),
            ('synthetic.py T2_integer_triangle; tests/test_b1_p1.py','CLASSICAL_REFERENCE_ONLY_NO_CUT_SEPARATOR',[38]),
            ('automotive.py conditional groups with all VIN IDs','SOURCE_CONDITIONAL_AGGREGATION_NOT_FULL_CASE_INSTANCE',[39])]
    trace=[]
    for f in formulas:
        index=int(f['formula'].split('.')[-1]);code,status=next((code,status) for code,status,indices in groups if index in indices)
        trace.append(dict(formula=f['formula'],module=f['title'],candidate_source='docs/b1_architecture_refinement/'+f['file'],
                          implementation='src/prefab_b1_p1/'+code,status=status,
                          test_source='tests/test_b1_p1.py;verification/no_solver_test_results.txt',
                          data='synthetic_instances/*.json;automotive_source_compilation.json for source-only structure'))
    table('formula_implementation_traceability.csv',trace)
    leadrows=[dict(source_id='FORD_THESIS_LEAD',url='https://deepblue.lib.umich.edu/bitstream/handle/2027.42/151487/ecesanci_1.pdf?isAllowed=y&sequence=1',
                  access_this_stage='WEB_TOOL_INACCESSIBLE',document_received=False,relation='RELATED_THESIS_NOT_EQUIVALENT_TO_IJPR_MAIN',novelty='UNKNOWN'),
              dict(source_id='CIE_SSRN_LEAD',url='https://papers.ssrn.com/sol3/Delivery.cfm/7a74bffd-15e9-4192-a558-318bc4e0176e-MECA.pdf?abstractid=4516180&mirid=1',
                  access_this_stage='WEB_TOOL_INACCESSIBLE',document_received=False,relation='PREPRINT_VERSION_EQUIVALENCE_UNKNOWN',novelty='UNKNOWN')]
    table('literature_acquisition_leads.csv',leadrows)
    issues=[
        ('P01','BLOCKER','ACTUAL_SOLVER_ACCEPTANCE','No Gurobi initialization, license test or optimize; all matrix/backend exact numerical certification still pending','Explicit separate authorization and independent small-case acceptance'),
        ('P02','HIGH','B0_FULL_EQUIVALENCE','Kit-floor vs component-floor, W endpoint, event peaks and BTO differ; no complete bidirectional state proof','Review cohort-kit mapping and full domain before claiming equality'),
        ('P03','HIGH','REAL_CASE_INSTANCE','Release, plan meaning, prep resources/costs/storage units/supply bounds and numerical B1 risks missing','Separate explicit case-derived assumptions; no automatic imputation'),
        ('P04','BLOCKER','NOVELTY_ACCEPTANCE','Ford/CIE/EJOR main text missing; T1/T3 novelty unknown; T2 integer witness known','Keep UNKNOWN; use lawful source channels'),
        ('P05','MEDIUM','SUPPORTED_DOMAIN','MTS, normally locked stocks, cross-reveal protective pipeline and zero-day cycles unsupported','Reject instances activating unsupported fields; do not silently relax'),
        ('P06','HIGH','FORMAL_EXPERIMENT','Synthetic examples are not evidence of automotive economic calibration or full-network runtime','No formal experiment or algorithm claims'),
        ('P07','MEDIUM','EXECUTION_INFRASTRUCTURE','Real SDK logging/resource/status behavior untested; prototype is not previously certified pilot runner','Future authorized environment preflight and result retention review'),
        ('P08','MEDIUM','AGGREGATION','1286 groups lack source release and future VIN-specific terms','Keep conditional and retain all VIN identities'),
        ('P09','MEDIUM','SCENARIO_EQUIVALENCE','Dedup hashes exact physical parameter functions, not a complete oracle for arbitrary feasible-set equivalence','Safe alias merging only; no unproved dominance deletion'),
        ('P10','HIGH','INTRADAY_DOMAIN','Fixed ex-ante event order may differ from arbitrary split-batch intraday scheduling under tight storage','Review event convention; do not claim complete free-timing projection or physical position advantage')]
    table('open_issues.csv',[dict(issue_id=i,severity=s,scope=c,issue=p,required_action=a,status='OPEN') for i,s,c,p,a in issues])
    print('wrote',len(fields),'schema fields;',len(trace),'formula trace rows;',len(hypotheses),'instance hypothesis rows')
