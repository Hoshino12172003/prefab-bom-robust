"""Freeze a small case-structure pilot without solving any service objective."""
import gc
import json
import math
import sys
import time
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from threading import Event, Thread

from prepare_protocol import ROOT, OUT, sha, read_csv, write_json, csv_out
sys.path.insert(0,str(ROOT / "src"))
from prefab_b0_mechanism.case_adapter import (
    load_automotive_case,risk_sets,build_case_specification,recourse_signature,identity)
from prefab_b0_parametric.schema import Preparation, Costs, Charge, STATES
from prefab_b0_parametric.backend.mapping import backend_code_identity

SCOPE = "PARAMETRIC_PHASE22_STRUCTURE_PILOT"


def md(name,text):
    (OUT / name).write_text(text.strip()+"\n",encoding="utf-8")


def main():
    import psutil
    baseline = json.loads((OUT / "baseline_verification.json").read_text(encoding="utf-8"))
    assert baseline["protected_changes"] == 0
    case = load_automotive_case(ROOT,ROOT.parent / "2020_dataset_OfAutomotiveProductionNetwork.xlsb")
    facts = case.facts
    D,H = facts["BEV_VINs"],len(case.network.periods)
    K = math.ceil(F(D,H))
    assert (D,H,K) == (3003,14,215)
    risk = risk_sets(case)
    risk["SCREEN4"] = ("NR",*(f"L{i}_S3_LONG_GRADUAL" for i in (1,2,3)))
    risk["EXPLICIT"] = ()  # Per-task frozen membership, not a new risk mechanism.
    profile_map = {p.name:p for p in case.profiles}
    assert all(n in profile_map for n in risk["SCREEN4"])
    write_json("frozen_risk_set_membership.json",{k:v for k,v in risk.items() if k != "EXPLICIT"})
    caps = {"|".join(a.key):dict(lead=a.lead,capacity=a.capacity,recipes=a.recipes) for a in case.network.arcs}
    write_json("source_arc_data.json",caps)
    write_json("automotive_case_facts.json",facts)
    frozen_dir = ROOT / "artifacts/v25_phase22_20261110_222857"
    audit = json.loads((frozen_dir / "audit.json").read_text(encoding="utf-8"))
    phase22_entries = len(read_csv(frozen_dir / "sha256_manifest.csv"))
    upstream_entries = sum(len(read_csv(ROOT / p)) for p in audit["frozen_input_manifests"])
    manifest_count = phase22_entries+upstream_entries
    assert manifest_count == 915
    mappings = []
    def mapping(field,value,origin,rule,limits):
        mappings.append(dict(field=field,verified_value=json.dumps(value,ensure_ascii=False,default=str),
            classification="ORIGINAL_CASE_DATA",source_location=origin,adapter_rule=rule,limitation=limits))
    mapping("formal_instance",dict(BEV=D,groups=28,source_orders=28000),"XLSB demands+BOM;source.py:compile_network;Phase22 audit.json",
            "Reuse frozen RSP-C BEV selection;no downsampling","715 is not this baseline;non-BEV demand is excluded by the original case scope")
    mapping("network",{k:facts[k] for k in ("nodes","arcs","arc_periods","compiled_recipes","recipe_inputs","state_keys")},
            "XLSB nodes/arcs/capacity_at_arc/operations/BOM;case_adapter.py:load_automotive_case",
            "All 11 arcs and all nonbattery recipes retained;only assembly recipes select the original28 groups",
            "119 compiled recipes/205 inputs differ from87059 raw BOM rows and from V3 compilation")
    mapping("orders",facts["demand_by_source_period"],"XLSB demands.period_t/product_p;Network.groups",
            "Preserve each VIN,weight,due and full BOM;only truly identical orders aggregate","28 groups retain full heterogeneous deadlines and BOMs")
    mapping("time_boundary",dict(raw_initial=60,post=list(case.network.periods),relative=list(range(1,15)),tau=0),
            "XLSB initial_inventories.period_t;source.py:compile_network;prototype specification",
            "Keep post labels61..74;negative preparation times are relative to raw60","source-period day length remainsNULL;no invented calendar")
    mapping("battery_conversion",dict(component_items=list(__import__('prefab_v25.data',fromlist=['CELL']).CELL),coefficients=[10,6,4],Pack="BEV"),
            "XLSB BOM.individual_input_quantity_q_mc+operations;production arc recipes",
            "One complete10/6/4 kit becomes one Pack;one Pack per BEV","Cell kit is not one electrochemical cell;kit kWh remainsNULL")
    mapping("battery_leads",[20,1,1],"XLSB arcs.process_lead_time_l_ij;source_arc_data.json",
            "supplier_trans→supplier_prod20;production→T1inventory1;T1→zp7 1",
            "Lead20 is upstream material flow,not Pack processing or enterprise warning window")
    mapping("post_production_and_transport_capacity",{k:v for k,v in caps.items() if k in
            ("battery-supplier_prod|battery-supplier_inv","battery-supplier_inv|zp7")},
            "XLSB capacity_at_arc.capacity_c_ijt;group/SKU caps retained",
            "Raw capacities and frozen profile factors only","These are post capacities,not spare preparation resources")
    mapping("normal_nonbattery_credit",{k:facts[k] for k in ("positive_nonbattery_initial_records","nonbattery_initial_total","nonbattery_historical_rows","nonbattery_historical_arrivals","external_keys")},
            "XLSB initial_inventories/initial_flows/nodes_inflow;phase22.py:load_phase22",
            "Preserve exact nonbattery initial/historical/external/bounds","External entries are eligibility,not a measured supply plan")
    mapping("ordinary_battery_credit",{k:facts[k] for k in ("excluded_raw_battery_initial_quantity","excluded_raw_battery_historical_rows","excluded_raw_battery_external_keys")},
            "Phase20 RSP-C;phase22.py:load_phase22;raw XLSB compared in new adapter",
            "Exclude raw1912 initial units,11 historical rows,3 external keys as already frozen",
            "Prototype rejects restoration;adding raw normal battery credit needs a new model,not silent mapping")
    mapping("risk_catalog",dict(manifest_entries=915,phase22_manifest_entries=phase22_entries,upstream_manifest_entries=upstream_entries,
            physical_profiles=55,unique_vectors=55,families=facts["risk_family_counts"]),
            "Phase22 sha256_manifest.csv and formal_managerial_scenario_grid.csv.factor_paths",
            "Copy exact vectors and labels;ALL55 is explicitly designed union of existing profiles",
            "915 is files,not scenarios;16 old service aliases are not automatic B0 identities")
    mapping("L1",dict(parameter="cumulative release K_t=floor(gamma_t*x_C)",material="prepared terminal component kits"),
            "Phase22 direct_diagnostics.py:build;B0 direct.py:floor_lo/floor_hi/locked_bound",
            "No duplicate initial component injection;retain locked+available stock bound","Not a Cell-receipt perturbation;prepared Cell does not bypass risk")
    mapping("L2_L3",dict(L2="production arc capacity multiplier",L3="T1→OEM transportation capacity multiplier"),
            "formal_managerial_scenario_grid.csv.factor_paths;direct.py:capacity",
            "Integer recourse,original lead times and caps unchanged","Stress-test severity/duration/recovery,not observed disruption data")
    mapping("service_objective",dict(primary="max worst integer on-time BEV",secondary="min same normalized preparation expenditure"),
            "Phase22 service rows and B0 direct.py:model.objectives",
            "Late service gets no primary credit;noepsilon;retain R1 ranges","B0 secondary is its own cost account;do not reuse old representative tie rules")
    csv_out("automotive_case_mapping.csv",mappings)
    # New research parameters never overwrite old real-case NULL registers.
    parameters = []
    def parameter(pid,levels,unit,classification,source,meaning):
        parameters.append(dict(parameter_id=pid,levels=json.dumps(levels,default=str),unit=unit,
            source_class=classification,source_or_formula=source,meaning=meaning,
            actual_enterprise_value="NULL",selected_using_new_service_results=False))
    parameter("BOM",[10,6,4],"component/complete-kit","ORIGINAL_CASE_DATA","XLSB BOM+operations","1complete kit→1Pack→1BEV")
    parameter("LEADS",[20,1,1],"source_period","ORIGINAL_CASE_DATA","XLSB arcs","upstream transfer;processing;transport")
    parameter("D",[D],"BEV","ORIGINAL_CASE_DATA","all original3003 BEV VINs","no715subset")
    parameter("K",[K],"complete-kit reference scale","DERIVED_PHYSICAL_BOUND","ceil(D/H)=ceil(3003/14)=215","one-horizon-average-period demand reference;not a resource measurement")
    parameter("W",[19,20,21,22,23],"source_period","DESIGNED_SCENARIO","20/21/22 path breakpoints ±1","not a supplier lead time inferred warning window")
    parameter("S_pre",[K],"kit/window","DESIGNED_SCENARIO","reference K;not a universal upper bound","dedicated protective procurement quota")
    parameter("S_components",[[10*K,6*K,4*K]],"component/window","DERIVED_PHYSICAL_BOUND","b_i*S_pre conditional on designed S_pre","complete physical component requirements")
    parameter("C_pre",[0,math.ceil(K/2),K],"Pack/window","DESIGNED_SCENARIO","0,ceil(K/2),K;given N≤K no more thanK useful production starts","not measured spare capacity")
    parameter("F_pre",[0,math.ceil(K/2),K],"Pack/window","DESIGNED_SCENARIO","0,ceil(K/2),K;F≤P≤N≤K","not measured spare transport")
    parameter("uniform_QR_rates",[math.ceil(K/2)],"Pack/source_period","DESIGNED_SCENARIO","ceil(K/2)=108 uniformly each eligible period","no forbidden dates/minimum dwell;changes Q resource assumptions explicitly")
    parameter("alpha",["0","1/4","1/2"],"kit-reference/Pack processed","DESIGNED_SCENARIO","zero plus fixed quarter/half reference-unit fractions","incremental processing;not inferred from cell/Pack price wedge")
    parameter("beta",["0","1/10","1/5"],"kit-reference/Pack transported","DESIGNED_SCENARIO","zero plus fixed tenth/fifth reference-unit fractions","incremental freight;not a route quote")
    parameter("h_node_common",["0","1/220","1/110"],"kit-reference/(Pack-equivalent*source_period)","DESIGNED_SCENARIO","10% or20% reference-unit per22period exposure","same rate forC/T/O;no assumed location advantage")
    parameter("h_pipeline_U_WIP_V",[["0","0","0"],["1/200","1/100","1/100"],["1/100","1/50","1/50"]],
        "kit-reference/(state-unit*source_period)","DESIGNED_SCENARIO","U full20period charge10%/20%;WIP,V full1period charge1%/2%",
        "explicit synthetic opportunity-cost account;not paid finance/WACC;do not also charge terminal total value")
    parameter("B",["0","1",str(F(K,2)),str(K),str(F(K)*F(27,20))],"complete-kit-reference expenditure","DESIGNED_SCENARIO",
        "zero;one complete-kit acquisition;K/2;K;K*(1+alpha0+beta0),alpha0=1/4,beta0=1/10",
        "fixed OFAT budget across cost changes;not enterprise dollars;last level can formK OEM units only under matching zero-exposure Q assumptions")
    parameter("risk_factors",["EXACT_55_FROZEN_VECTORS"],"dimensionless","ORIGINAL_CASE_DATA",
        "frozen Phase22 scenario catalog;original evidence class remains stress test","ORIGINAL_CASE_DATA means inherited case-model data,not observed real events")
    parameter("industry_proxy_transfer",[],"NULL","INDUSTRY_PROXY","economic evidence51rows/36ledger;no complete transferable cost vector",
        "not used numerically;all enterprise costs/capacity/period-day NULLs preserved")
    csv_out("parametric_scenario_register.csv",parameters)
    bounds = []
    def bound(symbol,formula,value,kind,limitation):
        bounds.append(dict(symbol=symbol,formula=formula,value=str(value) if value is not None else "NULL",
            source_class=kind,source_location="XLSB+case_adapter facts;Preparation schema;free_timing F07-F15",limitation=limitation))
    bound("N_pre","N=x_C+x_T+x_O≤min(S_pre,min_i floor(S_i/b_i),floor B)",K,"DERIVED_PHYSICAL_BOUND","K bound conditional on designed dedicated quota,not enterprise actual capacity")
    bound("P_pre","P=x_T+x_O≤min(N,C_pre);W<21 ⇒P=0",K,"DERIVED_PHYSICAL_BOUND","Q total quotas can concentrate;no fixed production dates")
    bound("F_pre","F=x_O≤min(P,F_pre);W<22⇒F=0",K,"DERIVED_PHYSICAL_BOUND","effective bound depends jointly on production and time")
    bound("component_requirements_at_K","(10,6,4)*215",[2150,1290,860],"DERIVED_PHYSICAL_BOUND","neither amount is a price nor a lead time")
    bound("demand_related_reference","D=3003;one Pack each",D,"ORIGINAL_CASE_DATA","D is service ceiling;not an unconditional cap on all service-optimal surplus inventory")
    bound("component_storage_sufficient_bound","x_C≤min floor(Imax_i/b_i)",min(case.network.inventory_bounds['battery-supplier_prod',i][1]//b for i,b in zip(__import__('prefab_v25.data',fromlist=['CELL']).CELL,(10,6,4))),
        "DERIVED_PHYSICAL_BOUND","original available+locked component bounds remain in every scenario;chosenN≤215 is safely inside")
    bound("OEM_storage","original zp7/BEV upper bound",case.network.inventory_bounds['zp7','BEV'][1],"ORIGINAL_CASE_DATA","T1 SKU upper bound is absent;do not invent a shared warehouse volume")
    bound("P_QR_time","P≤cbar*max(W-20,0)",None,"DERIVED_PHYSICAL_BOUND","necessary bound,not a sufficient joint schedule")
    bound("F_QR_time","F≤fbar*max(W-21,0)",None,"DERIVED_PHYSICAL_BOUND","all periods allowed;pipeline coupling may tighten")
    bound("T_minimum_exposure","H_T≥sum(j//cbar for j=0..x_T-1) when pureT and sufficient material/window",None,"DERIVED_PHYSICAL_BOUND","not mandatory dwell;only a throughput-related lower bound")
    bound("real_preparation_capacity","total normal capacity minus committed schedules",None,"DESIGNED_SCENARIO","normal schedules unavailable;never infer spare capacity from post294")
    csv_out("preparation_resource_bounds.csv",bounds)
    tasks, by_key = [],{}
    configs = {}
    def make_config(**changes):
        c = dict(W=22,S=K,C=K,F=K,B=str(K),alpha="1/4",beta="1/10",h_node="0",pipeline_scale=0,
            production_rate=None,transport_rate=None,support="Full")
        c.update(changes)
        return c
    supports = dict(Full=(True,True,True),No_buffer=(False,False,False),Cell_only=(True,False,False),T1_only=(False,True,False),OEM_only=(False,False,True))
    def materialize(c,mode):
        pre = Preparation(c["W"],c["S"],c["C"],c["F"],F(c["B"]),tuple(b*c["S"] for b in (10,6,4)),
            supports[c["support"]],c["production_rate"],c["transport_rate"],scope=SCOPE)
        if mode == "P2" or mode == "A" and (F(c["h_node"]) or c["pipeline_scale"]):
            scale = c["pipeline_scale"]
            rates = dict(C=F(c["h_node"]),T=F(c["h_node"]),O=F(c["h_node"]),U=F(scale,200),WIP=F(scale,100),V=F(scale,100))
            kinds = dict(C="NODE_HOLDING",T="NODE_HOLDING",O="NODE_HOLDING",U="TRANSIT_CAPITAL",WIP="WIP_CAPITAL",V="TRANSIT_CAPITAL")
            cost = Costs(F(c["alpha"]),F(c["beta"]),tuple(Charge(s,rates[s],kinds[s]) for s in STATES))
        else:
            assert not F(c["h_node"]) and not c["pipeline_scale"]
            cost = Costs(F(c["alpha"]),F(c["beta"]))
        return pre,cost
    def task(stage,experiment,c,mode,risk_set="ALL55",explicit=None):
        members = tuple(explicit) if explicit is not None else risk[risk_set]
        assert members and len(set(members)) == len(members) and set(members) <= set(profile_map)
        effective = dict(c)
        if mode == "A":
            for k in ("W","S","C","F","production_rate","transport_rate"):
                effective.pop(k)
        key = identity(dict(mode=mode,config=effective,risks=members))
        if key not in by_key:
            tid = "OPT_"+str(len(tasks)+1).zfill(3)
            rec = dict(task_id=tid,kind="OPTIMIZATION",stage=stage,experiments=[experiment],model=mode,
                config=c.copy(),scenario_ids=members,risk_set=risk_set,semantic_key=key,
                number_of_scenarios=len(members),scope=SCOPE,
                first_stage_source="EXPLICIT_PARAMETRIC_PREPARATION",R1_range_calls=6,R0_range_calls=0,
                lexicographic_calls=2,R1_aggregate_range_calls=4,joint_enumeration_calls=0,maximum_optimizer_calls=12,
                execution_authorized=False)
            tasks.append(rec);by_key[key]=rec
        rec = by_key[key]
        if experiment not in rec["experiments"]:
            rec["experiments"].append(experiment)
        return rec["task_id"]
    # Stage labels are gates; M1..M5 below are experiment names, not stages.
    center = make_config()
    smoke = [task("Stage_M1","SDK_CASE_SMOKE",center,m,"NR") for m in ("A","P0","P1","P2")]
    smoke.append(task("Stage_M1","CASE_MULTI_RISK_SMOKE",center,"P1","SCREEN4"))
    reach_rows = []
    reach_configs = [("WINDOW_"+str(w),make_config(W=w),"path breakpoint") for w in (19,20,21,22,23)]
    reach_configs += [("PRODUCTION_"+str(q),make_config(C=q),"OFAT production quota") for q in (0,math.ceil(K/2))]
    reach_configs += [("TRANSPORT_"+str(q),make_config(F=q),"OFAT transport quota") for q in (0,math.ceil(K/2))]
    for label,c,reason in reach_configs:
        ids = {m:task("Stage_M2","M1_REACHABILITY",c,m) for m in ("A","P0","P1")}
        reach_rows.append(dict(condition_id=label,W=c["W"],S_pre=c["S"],C_pre=c["C"],F_pre=c["F"],budget=c["B"],
            cost_account="BASE_FLOW_COST",risk_set="ALL55",models_and_task_ids=json.dumps(ids),reason=reason,
            outputs="V_A,V_B0,G_star,R1_ranges,A_R1_reachability,service_overestimate;no presumed sign except relaxation",execution_authorized=False))
    csv_out("M1_reachability_design.csv",reach_rows)
    ablation = []
    for support in supports:
        c = make_config(support=support)
        tid = task("Stage_M2","M2_TERMINAL_ABLATION",c,"P1")
        ablation.append(dict(ablation=support,terminal_support=json.dumps(supports[support]),task_id=tid,
            intermediate_flows="ALL u,p,f retained;only terminalx support constrained",risk_set="ALL55",budget=K,
            outputs="V,G,R1_C/T/O_ranges,V_minus_NoBuffer,V_Full_minus_best_single",control="same resources,costs,risks,post,objectives"))
    csv_out("M2_buffer_ablation_design.csv",ablation)
    train = {}
    cross_rows = []
    for rs in ("L1","L2","L3","ALL55"):
        tid = task("Stage_M2","M3_RISK_MATCHING",center,"P1",rs)
        train[rs] = tid
        for ev in ("L1","L2","L3","ALL55"):
            cross_rows.append(dict(condition_id=rs+"_TO_"+ev,optimization_risk_set=rs,evaluation_risk_set=ev,source_optimization_task=tid,
                fixed_witness="certified minimum-cost R1 witness;freeze every PRE column exceptZ",evaluation_members=json.dumps(risk[ev]),
                output="per-scenario Q matrix;subset min;worst tie sets;target-specialist regret",
                tie_scope="WITNESS_LEVEL if R1 terminal ranges not singleton;not robust performance of whole optimum set",
                maximum_individual_scenario_evaluations=55,execution_authorized=False))
    # Same source fixed plan evaluated once per55 risk, then subsets aggregate.
    evaluation_tasks = []
    for rs,source in train.items():
        for sid in risk["ALL55"]:
            evaluation_tasks.append(dict(task_id="EVAL_"+str(len(evaluation_tasks)+1).zfill(3),kind="FIXED_PREPARATION_EVALUATION",
                stage="Stage_M2",experiments=["M3_CROSS_RISK_MATRIX"],model="P1_FIXED_ALL_PRE",config=center.copy(),
                scenario_ids=(sid,),risk_set="ONE_FROZEN_TRAJECTORY",scope=SCOPE,first_stage_source=source+"::secondary_cost_witness",
                number_of_scenarios=1,R1_range_calls=0,R0_range_calls=0,lexicographic_calls=0,R1_aggregate_range_calls=0,joint_enumeration_calls=0,
                maximum_optimizer_calls=1,execution_authorized=False,
                semantic_key=identity(dict(source_task=source,scenario=sid))))
    for family in ("L1","L2","L3"):
        for duration,recovery in (("SHORT","ABRUPT"),("MEDIUM","ABRUPT"),("LONG","ABRUPT"),("MEDIUM","GRADUAL")):
            sid = f"{family}_S2_{duration}_{recovery}"
            task("Stage_M2","M3_FROZEN_DURATION_RECOVERY_CONTRAST",center,"P1","EXPLICIT",("NR",sid))
    csv_out("M3_cross_risk_evaluation_design.csv",cross_rows)
    economics = []
    def economic(label,c,mode,factor,interaction="NONE"):
        tid = task("Stage_M3","M4_ECONOMIC_SENSITIVITY",c,mode)
        economics.append(dict(condition_id=label,task_id=tid,model=mode,varied_factor=factor,interaction=interaction,
            config=json.dumps(c),risk_set="ALL55",parameter_class="DESIGNED_SCENARIO",scope="conditional normalized research;not observed costs",
            outputs="V,G,R1_ranges,material quantities,exposures;switch only if optimum-set evidence supports it"))
    economic("CENTER_P1",center,"P1","NONE")
    for b in (F(0),F(1),F(K,2),F(K)*F(27,20)):
        economic("B_"+str(b).replace("/","_"),make_config(B=str(b)),"P1","B")
    for a in ("0","1/2"):
        economic("ALPHA_"+a.replace("/","_"),make_config(alpha=a),"P1","alpha")
    for b in ("0","1/5"):
        economic("BETA_"+b.replace("/","_"),make_config(beta=b),"P1","beta")
    for h in ("0","1/220","1/110"):
        economic("NODE_"+h.replace("/","_"),make_config(h_node=h),"P2","h_node_common")
    for scale in (1,2):
        economic("PIPELINE_"+str(scale),make_config(pipeline_scale=scale),"P2","pipeline_scale")
    for w in (22,23):
        qr = dict(W=w,production_rate=math.ceil(K/2),transport_rate=math.ceil(K/2))
        economic("QR_P1_W"+str(w),make_config(**qr),"P1","W,uniform_rates","WINDOW_x_QR")
        economic("QR_P2_W"+str(w),make_config(**qr,h_node="1/220"),"P2","W,uniform_rates,h_node","WINDOW_x_QR_x_EXPOSURE")
    for a in ("0","1/2"):
        for b in ("0","1/5"):
            economic("COST_INTERACTION_"+a.replace("/","_")+"_"+b.replace("/","_"),make_config(alpha=a,beta=b),"P1","alpha,beta","2x2_END_POINT_INTERACTION")
    csv_out("M4_economic_sensitivity_design.csv",economics)
    # Same-account comparisons; extra charges are not disguised as representation effects.
    comparisons = [task("Stage_M3","M5_MATCHED_ZERO_COST_MODELS",center,m) for m in ("A","P0","P1","P2")]
    task("Stage_M3","M5_MATCHED_PIPELINE_RELAXATION",make_config(pipeline_scale=1),"A")
    task("Stage_M3","M5_MATCHED_QR_NODE_RELAXATION",make_config(production_rate=108,transport_rate=108,h_node="1/220"),"A")
    # Only four predeclared central representation models also examine R0 bounds.
    for tid in comparisons:
        rec = next(t for t in tasks if t["task_id"] == tid)
        rec["R0_range_calls"] = 6
        rec["maximum_optimizer_calls"] = 18
    qr_key = next(t["task_id"] for t in tasks if t["model"] == "P2" and t["config"] ==
        make_config(production_rate=108,transport_rate=108,h_node="1/220"))
    diagnostic_tasks = []
    for source in (comparisons[0],comparisons[2],qr_key):
        parent = next(t for t in tasks if t["task_id"] == source)
        diagnostic_tasks.append(dict(task_id="KEY_"+str(len(diagnostic_tasks)+1).zfill(3),kind="JOINT_CONFIGURATION_DIAGNOSTIC",
            stage=parent["stage"],experiments=["M5_PREDECLARED_SMALL_OPTIMAL_FACE_CHECK"],model=parent["model"],
            config=parent["config"].copy(),scenario_ids=parent["scenario_ids"],risk_set=parent["risk_set"],scope=SCOPE,
            first_stage_source=source+"::certified_S_star_C_star_R1_ranges",number_of_scenarios=parent["number_of_scenarios"],
            R1_range_calls=0,R0_range_calls=0,lexicographic_calls=0,R1_aggregate_range_calls=0,joint_enumeration_calls=128,maximum_optimizer_calls=128,
            execution_authorized=False,semantic_key=identity(dict(source=source,optimal_face_limit=128)),
            candidate_rule="ENTIRE_R1_RANGE_BOX_INTERSECT_NECESSARY_RESOURCE_AND_COST_CONDITIONS;MAX128_TOTAL_NOT128_SUBSAMPLE",
            on_candidate_count_exceeded="SKIP_SOLVER_PROBES;RANGE_ONLY;JOINT_SET_UNKNOWN;NO_PARTIAL_SET_CLAIM"))
    stage_order = {"Stage_M1":1,"Stage_M2":2,"Stage_M3":3}
    tasks.sort(key=lambda r:(stage_order[r["stage"]],int(r["task_id"].split('_')[1])))
    kind_order = dict(OPTIMIZATION=0,JOINT_CONFIGURATION_DIAGNOSTIC=1,FIXED_PREPARATION_EVALUATION=2)
    all_tasks = sorted(tasks+evaluation_tasks+diagnostic_tasks,key=lambda t:(stage_order[t["stage"]],kind_order[t["kind"]],int(t["task_id"].split('_')[1])))
    assert len(evaluation_tasks) == 220 and sum(t["joint_enumeration_calls"] for t in all_tasks) == 384
    assert len({t["task_id"] for t in all_tasks}) == len(all_tasks)
    write_json("frozen_pilot_task_specifications.json",all_tasks)
    manifest = []
    for t in all_tasks:
        manifest.append(dict(task_id=t["task_id"],kind=t["kind"],stage=t["stage"],experiments="|".join(t["experiments"]),
            model=t["model"],scope=t["scope"],number_of_scenarios=t["number_of_scenarios"],
            scenario_ids=json.dumps(t["scenario_ids"]),config=json.dumps(t["config"]),
            first_stage_source=t["first_stage_source"],task_specification_sha256=identity(t),
            network_sha256=facts["network_sha256"],risk_catalog_sha256=facts["risk_catalog_sha256"],
            lexicographic_calls=t["lexicographic_calls"],R0_range_calls=t["R0_range_calls"],R1_range_calls=t["R1_range_calls"],
            R1_aggregate_range_calls=t["R1_aggregate_range_calls"],
            joint_enumeration_calls=t["joint_enumeration_calls"],maximum_optimizer_calls=t["maximum_optimizer_calls"],execution_authorized=False))
    csv_out("pilot_task_manifest.csv",manifest)
    # Actual construction of neutral specifications, not solver models/optimization.
    process = psutil.Process()
    peak = [process.memory_info().rss]
    stop = Event()
    def monitor():
        while not stop.wait(0.05):
            peak[0] = max(peak[0],process.memory_info().rss)
    th = Thread(target=monitor,daemon=True);th.start()
    shapes = []
    def measure(label,c,mode,names):
        pre,cost = materialize(c,mode)
        start = time.perf_counter()
        direct = build_case_specification(case,pre,cost,mode,names)
        model = direct.model
        def counts(variable_names,row_records):
            return dict(variables=len(variable_names),integer_variables=sum(model.variables[k]["integer"] for k in variable_names),
                constraints=len(row_records),nonzeros=sum(len(e.terms) for _,e,_ in row_records))
        post_vars = [k for k in model.variables if k.startswith("post|")]
        post_rows = [r for r in model.rows if r[0].startswith("post|")]
        total = counts(list(model.variables),model.rows)
        post = counts(post_vars,post_rows)
        pre_counts = {k:total[k]-post[k] for k in total}
        size = dict(label=label,mode=mode,W=c["W"],scenarios=len(names),**total,
            per_scenario_block={k:v//len(names) for k,v in post.items()},preparation_plus_epigraph=pre_counts,
            build_wall_seconds=time.perf_counter()-start,RSS_after_build=process.memory_info().rss,
            peak_sampled_process_RSS=peak[0])
        assert not any("gurobi" in k.lower() for k in sys.modules)
        if len(names) == 1:
            size["recourse_signature"] = recourse_signature(direct)
        shapes.append(size)
        del direct,model;gc.collect()
        print(json.dumps(dict(static_build=label,**total,seconds=size["build_wall_seconds"])),flush=True)
    try:
        if "--reuse-static-measurements" in sys.argv:
            shapes = json.loads((OUT / "solver_neutral_model_size_measurements.json").read_text(encoding="utf-8"))
            assert len(shapes) == 8 and shapes[-1]["W"] == 23 and shapes[-1]["scenarios"] == 55
        else:
            for m in ("A","P0","P1","P2"):
                measure(m+"_NR",center,m,("NR",))
            assert len({r["recourse_signature"] for r in shapes}) == 1
            measure("P1_SCREEN4",center,"P1",risk["SCREEN4"])
            measure("P1_FAMILY19",center,"P1",risk["L1"])
            measure("P1_ALL55",center,"P1",risk["ALL55"])
            measure("P2_QR_MAX_W23_ALL55",make_config(W=23,production_rate=108,transport_rate=108,h_node="1/220"),"P2",risk["ALL55"])
    finally:
        stop.set();th.join()
    write_json("solver_neutral_model_size_measurements.json",shapes)
    assert len({json.dumps(r["per_scenario_block"],sort_keys=True) for r in shapes}) == 1
    maxshape = shapes[-1]
    count_by_stage = Counter(t["stage"] for t in tasks)
    calls_by_stage = {s:sum(t["maximum_optimizer_calls"] for t in all_tasks if t["stage"] == s) for s in stage_order}
    total_calls = sum(t["maximum_optimizer_calls"] for t in all_tasks)
    protocol = dict(research_scope=SCOPE,baseline_manifest_entries=915,phase22_manifest_entries=phase22_entries,
        upstream_manifest_entries=upstream_entries,frozen_physical_risks=55,source_bev=3003,source_groups=28,
        center_config=center,normalization="one complete10/6/4 kit reference cost=1;not USD",
        original_risk_factors_not_changed=True,real_case_parameters_imputed=False,
        stages=dict(Stage_M0="COMPLETED_STATIC_MAPPING_ONLY",Stage_M1="FIVE_PREDECLARED_CASE_SMOKE_TASKS_AFTER_NEW_BACKEND_ACCEPTANCE",
                    Stage_M2="CORE_MECHANISM_AND_FIXED_FIRST_STAGE_CROSS_RISK",Stage_M3="PARAMETRIC_COSTS_AND_MODEL_SELECTION"),
        planned_optimization_model_tasks=len(tasks),planned_fixed_witness_evaluation_models=220,
        planned_model_tasks=len(all_tasks),planned_conditional_optimal_face_models=3,optimization_tasks_by_stage=dict(count_by_stage),maximum_calls_by_stage=calls_by_stage,
        maximum_optimize_calls=total_calls,lexicographic_calls=2*len(tasks),R1_coordinate_calls=6*len(tasks),R0_coordinate_calls=24,
        R1_aggregate_N_and_P_range_calls=4*len(tasks),
        fixed_policy_recourse_calls=220,joint_configuration_enumeration_call_cap=384,
        routine_calls_without_conditional_faces=total_calls-384,
        maximum_time_limit_sum_seconds=30*total_calls,solver_time_prediction=None,peak_solver_memory_prediction=None,
        measured_maximum_static_variables=maxshape["variables"],measured_maximum_static_constraints=maxshape["constraints"],
        measured_maximum_static_nonzeros=maxshape["nonzeros"],measured_static_peak_process_RSS_bytes=max(r["peak_sampled_process_RSS"] for r in shapes),
        future_solver_parameters=json.loads((ROOT / "docs/phase22_b0_backend_acceptance/solver_execution_config.json").read_text(encoding="utf-8"))["gurobi_parameters"],
        future_available_OS_RAM_start_gate_bytes=8*2**30,future_available_disk_start_gate_bytes=2*2**30,
        limits_scope="Gurobi environment;not total Python process;sampled static RSS not solver peak",
        execution_authorized=False,formal_paper_experiment_authorized=False,
        execution_blockers=["Existing real backend requires synthetic independent references,always enumerates full joint box;new range-only protocol adapter is not implemented",
            "Automotive physical witness checker and recourse-domain exact certificates not independently accepted",
            "No actual case SDK execution or runtime/memory evidence yet;new explicit user authorization required"],
        old_backend_code_sha256=backend_code_identity(),task_manifest_sha256=sha(OUT / "pilot_task_manifest.csv"),
        frozen_task_specifications_sha256=identity(all_tasks))
    write_json("pilot_protocol_identity.json",protocol)
    print(json.dumps(dict(optimization_models=len(tasks),fixed_evaluations=220,conditional_face_models=3,total_models=len(all_tasks),maximum_calls=total_calls,stage_counts=dict(count_by_stage))))


if __name__ == "__main__":
    main()
