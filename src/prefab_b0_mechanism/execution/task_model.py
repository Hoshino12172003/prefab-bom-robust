"""Bind frozen task data to the shared solver-neutral model builder."""
import json
from dataclasses import asdict
from fractions import Fraction as F
from types import SimpleNamespace
from prefab_b0_parametric.schema import Preparation,Costs,Charge,STATES
from prefab_b0_parametric.linear import Expr
from prefab_b0_mechanism.case_adapter import build_case_specification,fix_preparation,network_payload,identity
from .storage import verify_fixed_source
from .legacy_recourse import legacy_specification

SUPPORTS=dict(Full=(True,True,True),No_buffer=(False,False,False),Cell_only=(True,False,False),T1_only=(False,True,False),OEM_only=(False,False,True))


def task_inputs(case,task):
    c=task["config"]
    pre=Preparation(c["W"],c["S"],c["C"],c["F"],F(c["B"]),tuple(b*c["S"] for b in (10,6,4)),SUPPORTS[c["support"]],
        c["production_rate"],c["transport_rate"],scope="PARAMETRIC_PHASE22_STRUCTURE_PILOT")
    mode=task["model"]
    charge_mode=mode == "P2" or mode == "A" and (F(c["h_node"]) or c["pipeline_scale"])
    rates=dict(C=F(c["h_node"]),T=F(c["h_node"]),O=F(c["h_node"]),U=F(c["pipeline_scale"],200),WIP=F(c["pipeline_scale"],100),V=F(c["pipeline_scale"],100))
    kinds=dict(C="NODE_HOLDING",T="NODE_HOLDING",O="NODE_HOLDING",U="TRANSIT_CAPITAL",WIP="WIP_CAPITAL",V="TRANSIT_CAPITAL")
    costs=Costs(F(c["alpha"]),F(c["beta"]),tuple(Charge(s,rates[s],kinds[s]) for s in STATES) if charge_mode else ())
    profiles={p.name:p for p in case.profiles}
    selected=tuple(profiles[n] for n in task["scenario_ids"])
    build_mode="P1" if mode in ("P1_FIXED_ALL_PRE","LEGACY_FIXED_RECOURSE") else mode
    context=json.loads(json.dumps(dict(network=network_payload(case.network),preparation=asdict(pre),costs=asdict(costs),
        mode=build_mode,profiles=[asdict(p) for p in selected],network_identity=case.facts["network_sha256"],
        risk_catalog_sha256=case.facts["risk_catalog_sha256"]),default=str))
    return pre,costs,selected,build_mode,context


def task_model(case,task,*,source=None,source_sha256=None,root=None,template_cache=None):
    pre,costs,selected,build_mode,context=task_inputs(case,task)
    if task["kind"] == "LEGACY_FIXED_RECOURSE_CROSSCHECK":
        frozen=verify_fixed_source(source,task["first_stage_source"].split("::")[0],source_sha256)
        model,_=legacy_specification(root,case.network,selected)
        x=[frozen["x_"+s] for s in ("C","T","O")]
        for s,q in zip(("C","T","O"),x):
            model.row("fixed_legacy|"+s,Expr({"x_"+s:F(1)}),"=",q)
        context.update(mode="LEGACY_FIXED_RECOURSE",fixed_policy=x,
            fixed_preparation_exposure=source["independent_preparation_certificate"]["exposure"],
            fixed_source_sha256=source_sha256)
        return model,context
    if task["kind"] == "FIXED_PREPARATION_EVALUATION" and template_cache is not None:
        key=identity(context)
        direct=SimpleNamespace(model=template_cache.get(key,lambda:build_case_specification(case,pre,costs,build_mode,task["scenario_ids"]).model))
    else:
        direct=build_case_specification(case,pre,costs,build_mode,task["scenario_ids"])
    if task["kind"] == "FIXED_PREPARATION_EVALUATION":
        frozen=verify_fixed_source(source,task["first_stage_source"].split("::")[0],source_sha256)
        fix_preparation(direct,frozen)
        context["fixed_source_sha256"]=source_sha256
    return direct.model,context
