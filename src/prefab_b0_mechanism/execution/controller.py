"""Shared session interface with separate automotive and synthetic policies."""
from fractions import Fraction as F
from itertools import product

from prefab_b0_parametric.backend.mapping import check_primal,identity
from prefab_b0_parametric.backend.runtime import translate,run_with_session
from .certification import certify_witness,certify_optimum,CertificationError


def synthetic_policy(compiled,session,config,expected):
    """Retain mandatory independent synthetic references and full joint sets."""
    if expected is None:
        raise ValueError("synthetic references cannot be omitted")
    return run_with_session(compiled,session,config,expected=expected,full_joint_set=True)


def automotive_policy(compiled,session,context,task,*,saved_records=(),commit=None,before_solve=None,raw_commit=None):
    if identity(compiled["original"]) != compiled["model_sha256"]:
        raise ValueError("model identity changed")
    translate(compiled,session)
    records=[];active=[]
    saved={r["stage"]:r for r in saved_records}
    if len(saved) != len(saved_records):
        raise ValueError("duplicate checkpoint stages")
    def stage(label,objective):
        session.set_objective(objective)
        if label in saved:
            record=saved.pop(label)
            if record["objective"] != objective:
                raise ValueError("resumed objective changed")
            snap=record["snapshot"]
        else:
            if before_solve:
                before_solve(label)
            session.solve();snap=session.snapshot()
            record=dict(stage=label,objective=objective,snapshot=snap,statistics=session.statistics())
            if raw_commit:
                raw_commit(record)
        # Matrix check AND a separately implemented physical/cost witness replay.
        original,rounded=check_primal(compiled,snap.get("values",{}),active_rows=active)
        physical=certify_witness(context,original)
        certificate=certify_optimum(snap,objective,rounded)
        if label == "secondary_cost" and F(physical["exact_cost"])*objective["scale"] != certificate["exact_scaled_value"]:
            raise CertificationError([dict(code="MODEL_COST_DIFFERS_FROM_INDEPENDENT_COST")])
        record.update(physical_certificate=physical,optimality_certificate=certificate)
        records.append(record)
        if commit:
            commit(record,records)
        return certificate["exact_scaled_value"],original
    def fix(label,obj,value):
        row=dict(name=label,terms=obj["terms"],sense="=",rhs=value-obj["constant"])
        session.add_row(row);active.append(row)
    def ranges(prefix,aggregate=False):
        exprs={"x_"+s:{compiled["aliases"]["x_"+s]:1} for s in ("C","T","O")}
        if aggregate:
            exprs={"N":{compiled["aliases"]["x_"+s]:1 for s in ("C","T","O")},
                   "P":{compiled["aliases"]["x_"+s]:1 for s in ("T","O")}}
        result={}
        for label,terms in exprs.items():
            result[label]=[stage(prefix+"_"+label+"_"+sense,dict(terms=terms,constant=0,scale=1,sense=sense))[0] for sense in ("min","max")]
        return result
    service,primary=stage("primary_service",compiled["objectives"][0])
    if task["kind"] == "FIXED_PREPARATION_EVALUATION" or task["kind"] == "LEGACY_FIXED_RECOURSE_CROSSCHECK":
        if saved:
            raise ValueError("extra resume stages outside fixed evaluation")
        return dict(service_scaled=service,service_scale=compiled["objectives"][0]["scale"],records=records,primary_witness=primary,
                    independently_certified=True,full_joint_set_known=False)
    fix("fixed_service",compiled["objectives"][0],service)
    r0=ranges("R0") if task["R0_range_calls"] else None
    expense,cost_values=stage("secondary_cost",compiled["objectives"][1])
    fix("fixed_cost",compiled["objectives"][1],expense)
    r1=ranges("R1")
    totals=ranges("R1_AGGREGATE",True)
    if saved:
        raise ValueError("unused/unknown checkpoint stages")
    expected_calls=task["maximum_optimizer_calls"]
    if len(records) != expected_calls:
        raise ValueError("optimization call plan differs from frozen task")
    preparation_values={k:v for k,v in cost_values.items() if not k.startswith("post|") and k != "Z"}
    source=dict(task_id=task["task_id"],certified=True,preparation_values=preparation_values,
        selection="SECONDARY_COST_WITNESS_FROZEN_NOT_RESELECTED_FOR_EVALUATION",
        cost_scaled=expense,cost_scale=compiled["objectives"][1]["scale"],
        original_risk_names=[p["name"] for p in context["profiles"]],context_identity=identity(context),
        independent_preparation_certificate=next(r["physical_certificate"] for r in records if r["stage"] == "secondary_cost"))
    return dict(service_scaled=service,service_scale=compiled["objectives"][0]["scale"],cost_scaled=expense,
        cost_scale=compiled["objectives"][1]["scale"],primary_witness=primary,cost_witness=cost_values,
        fixed_preparation_source=source,fixed_preparation_source_sha256=identity(source),R0_ranges=r0,R1_ranges=r1,
        R1_aggregate_ranges=totals,full_joint_set_known=all(lo == hi for lo,hi in r1.values()),
        full_joint_set_reason="singleton marginal bounds prove singleton projection" if all(lo == hi for lo,hi in r1.values()) else "RANGE_ONLY_NOT_A_JOINT_CARTESIAN_SET",
        records=records,independently_certified=True)


def candidate_face(ranges,context,cost_scaled,cost_scale,limit=128):
    """A complete NECESSARY-condition superset, or no probes at all."""
    if limit != 128:
        raise ValueError("frozen candidate limit is exactly128")
    spec,costs=context["preparation"],context["costs"]
    budget=F(cost_scaled,cost_scale);candidates=[]
    for x in product(*(range(ranges["x_"+s][0],ranges["x_"+s][1]+1) for s in ("C","T","O"))):
        c,t,o=x;n=c+t+o;p=t+o
        if context["mode"] != "A" and (n > spec["supply"] or p > spec["production"] or o > spec["transport"] or
                any(b*n > q for b,q in zip((10,6,4),spec["components"]))):
            continue
        if any(q and not allowed for q,allowed in zip(x,spec["allowed"])):
            continue
        base=F(n)+F(costs["alpha"])*p+F(costs["beta"])*o
        if base > budget or not costs["charges"] and base != budget:
            continue
        candidates.append(x)
        if len(candidates) > limit:
            return dict(status="RANGE_ONLY_JOINT_UNKNOWN",candidates=[],probes_allowed=False,
                        reason="more_than128_necessary_candidates;no_subsampling")
    return dict(status="COMPLETE_NECESSARY_SUPERSET",candidates=candidates,probes_allowed=True)


def probe_joint_face(compiled,session,context,parent_result,candidates,commit=None,*,before_solve=None):
    translate(compiled,session)
    active=[];records=[]
    for label,obj,value in (("fixed_service",compiled["objectives"][0],parent_result["service_scaled"]),
                            ("fixed_cost",compiled["objectives"][1],parent_result["cost_scaled"])):
        row=dict(name=label,terms=obj["terms"],sense="=",rhs=value-obj["constant"])
        session.add_row(row);active.append(row)
    policies=[]
    for index,x in enumerate(candidates):
        fixed=[]
        for s,q in zip(("C","T","O"),x):
            row=dict(name="probe_"+s,terms={compiled["aliases"]["x_"+s]:1},sense="=",rhs=q)
            session.add_row(row);fixed.append(row)
        try:
            objective=dict(terms={},constant=0,scale=1,sense="min")
            session.set_objective(objective)
            if before_solve:
                before_solve("joint_"+str(index))
            session.solve();snapshot=session.snapshot()
            record=dict(stage="joint_"+str(index),policy=x,snapshot=snapshot,statistics=session.statistics())
            if snapshot["status"] == "INFEASIBLE" and snapshot.get("solution_count",0) == 0:
                record["certification"]="INFEASIBLE_EXCLUSION_BY_NATIVE_SOLVER"
            else:
                original,rounded=check_primal(compiled,snapshot["values"],active_rows=active+fixed)
                record["physical_certificate"]=certify_witness(context,original)
                record["optimality_certificate"]=certify_optimum(snapshot,objective,rounded)
                policies.append(x)
            records.append(record)
            if commit:
                commit(record,records)
        finally:
            for row in fixed:
                session.remove_row(row["name"])
    return dict(R1_joint_policies=policies,full_joint_set_known=True,records=records)
