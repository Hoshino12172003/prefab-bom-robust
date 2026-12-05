"""Mock-testable layered Direct execution and a real-SDK authorization gate.

No Gurobi import/API operation occurs before execute_authorized's hard gate.
"""
import importlib
import hashlib
import json
import math
from pathlib import Path
from time import perf_counter
from .mapping import (compile_model, check_primal, identity, bounded_policy_box, EXACT_DOUBLE_INTEGER,
                      structured_witness,backend_code_identity)

_LIVE_TOKEN = object()


class BackendFailure(RuntimeError):
    def __init__(self,message,records):
        super().__init__(message)
        self.records = records


def translate(compiled,session):
    for variable in compiled["variables"]:
        session.add_variable(variable)
    for row in compiled["rows"]:
        session.add_row(dict(name=row["solver_name"],terms=row["terms"],sense=row["sense"],rhs=row["rhs"]))


def _certify(compiled,snapshot,objective,config,active):
    if snapshot["status"] != "OPTIMAL" or snapshot.get("solution_count",0) < 1:
        raise ValueError("uncertified solver status: "+snapshot["status"])
    original,rounded = check_primal(compiled,snapshot["values"],config["integer_replay_tolerance"],active)
    value = objective["constant"]+sum(v*rounded[k] for k,v in objective["terms"].items())
    if abs(value) > EXACT_DOUBLE_INTEGER:
        raise ValueError("objective outside exact-double integer range")
    reported,bound = snapshot.get("objective_value"),snapshot.get("objective_bound")
    tol = config["scaled_objective_tolerance"]
    if (reported is None or bound is None or not math.isfinite(reported) or not math.isfinite(bound)
            or abs(reported-value) > tol or abs(bound-value) > tol or snapshot.get("gap") != 0):
        raise ValueError("objective/bound/gap failed scaled-integer certification")
    # Equality of costs is ALWAYS the exact scaled integer equality, not this tolerance.
    return value,original


def run_with_session(compiled,session,config,expected=None,record_sink=None,full_joint_set=True):
    """Session injection is for mocks; real entry is separately hard-gated below."""
    if identity(compiled["original"]) != compiled["model_sha256"]:
        raise ValueError("original specification identity changed after compilation")
    translate(compiled,session)
    records,active = [],[]
    def stage(label,objective,allow_infeasible=False):
        session.set_objective(objective)
        start = perf_counter()
        session.solve()
        snapshot = session.snapshot()
        snapshot["statistics"] = session.statistics()
        record = dict(stage=label,objective=objective,wall_seconds=perf_counter()-start,
                      snapshot=snapshot,model_sha256=compiled["model_sha256"])
        records.append(record)
        if record_sink:
            record_sink(record)
        if allow_infeasible and snapshot["status"] == "INFEASIBLE" and snapshot.get("solution_count",0) == 0:
            return None,None
        return _certify(compiled,snapshot,objective,config,active)
    def fix(label,terms,rhs):
        row = dict(name=label,terms=terms,sense="=",rhs=rhs)
        session.add_row(row)
        active.append(row)
    def ranges(layer):
        result = {}
        for source in ("x_C","x_T","x_O"):
            bounds = []
            for sense in ("min","max"):
                objective = dict(terms={compiled["aliases"][source]:1},constant=0,scale=1,sense=sense)
                value,_ = stage(layer+"_"+source+"_"+sense,objective)
                if expected and layer+"_ranges" in expected:
                    target = expected[layer+"_ranges"][source][0 if sense == "min" else 1]
                    if value != target:
                        raise ValueError("range reference mismatch;stop immediately: "+layer+"_"+source+"_"+sense)
                bounds.append(value)
            result[source] = tuple(bounds)
        return result
    try:
        service,primary_values = stage("primary_service",compiled["objectives"][0])
        if expected and service != expected["service_scaled"]:
            raise ValueError("primary reference mismatch;stop before further tasks")
        first = compiled["objectives"][0]
        fix("fix_primary",first["terms"],service-first["constant"])
        r0 = ranges("R0")
        cost,cost_values = stage("secondary_cost",compiled["objectives"][1])
        if expected and cost != expected["cost_scaled"]:
            raise ValueError("cost reference mismatch;reference must not be rewritten")
        second = compiled["objectives"][1]
        fix("fix_cost",second["terms"],cost-second["constant"])
        r1 = ranges("R1")
        policies = None
        if full_joint_set:
            policies = []
            zero = dict(terms={},constant=0,scale=1,sense="min")
            for index,x in enumerate(bounded_policy_box(compiled,config["joint_policy_box_limit"])):
                names = []
                for source,q in zip(("x_C","x_T","x_O"),x):
                    name = "fix_policy_"+source
                    fix(name,{compiled["aliases"][source]:1},q)
                    names.append(name)
                try:
                    value,_ = stage("joint_"+str(index),zero,True)
                    if value is not None:
                        policies.append(x)
                    if expected and "R1" in expected and ((value is not None) != (tuple(x) in {tuple(p) for p in expected["R1"]})):
                        raise ValueError("joint-policy reference mismatch: "+str(x))
                finally:
                    for name in names:
                        session.remove_row(name)
                    active[:] = [r for r in active if r["name"] not in names]
        if expected:
            for key,actual in (("R0_ranges",r0),("R1_ranges",r1)):
                if key in expected and {k:tuple(v) for k,v in expected[key].items()} != actual:
                    raise ValueError("range reference mismatch: "+key)
            if "R1" in expected and policies is not None and sorted(map(tuple,expected["R1"])) != sorted(policies):
                raise ValueError("joint-set reference mismatch")
        return dict(service_scaled=service,cost_scaled=cost,service_scale=first["scale"],cost_scale=second["scale"],
                    primary_witness=primary_values,cost_witness=cost_values,R0_ranges=r0,R1_ranges=r1,
                    primary_trajectory=structured_witness(primary_values),cost_trajectory=structured_witness(cost_values),
                    R1_policies=policies,joint_set_complete=policies is not None,
                    representative_policy_selected=False,records=records,statistics=session.statistics(),
                    certification="SOLVER_STATUS_PLUS_EXACT_PRIMAL;SYNTHETIC_REFERENCE_MATCH_REQUIRED")
    except Exception as error:
        raise BackendFailure(str(error),records) from error


class GurobiSession:
    """Thin adapter, constructed with a live SDK ONLY after authorization (or mock)."""
    def __init__(self,sdk,model,*,_token=None):
        if getattr(sdk,"__name__",None) == "gurobipy" and _token is not _LIVE_TOKEN:
            raise PermissionError("real SDK sessions must be created by the authorized entry")
        self.sdk,self.model,self.columns,self.constraints = sdk,model,{},{}

    def add_variable(self,record):
        self.columns[record["solver_name"]] = self.model.addVar(lb=record["lb"],
            ub=self.sdk.GRB.INFINITY if record["ub"] is None else record["ub"],
            vtype=self.sdk.GRB.INTEGER,name=record["solver_name"])

    def _expr(self,terms):
        return self.sdk.LinExpr(list(terms.values()),[self.columns[k] for k in terms])

    def add_row(self,row):
        expression = self._expr(row["terms"])
        comparison = expression == row["rhs"] if row["sense"] == "=" else expression <= row["rhs"]
        self.constraints[row["name"]] = self.model.addConstr(comparison,name=row["name"])

    def remove_row(self,name):
        self.model.remove(self.constraints.pop(name))
        self.model.update()

    def set_objective(self,objective):
        sense = self.sdk.GRB.MAXIMIZE if objective["sense"] == "max" else self.sdk.GRB.MINIMIZE
        self.model.setObjective(self._expr(objective["terms"])+objective["constant"],sense)

    def solve(self):
        self.model.optimize()

    def snapshot(self):
        status = next((label for label in ("OPTIMAL","INFEASIBLE","TIME_LIMIT","MEM_LIMIT","SUBOPTIMAL","INTERRUPTED","NUMERIC")
                       if getattr(self.sdk.GRB,label,None) == self.model.Status),str(self.model.Status))
        count = self.model.SolCount
        def attr(name):
            try:
                return getattr(self.model,name)
            except (AttributeError,self.sdk.GurobiError):
                return None
        return dict(status=status,solution_count=count,objective_value=attr("ObjVal") if count else None,
                    objective_bound=attr("ObjBound"),gap=attr("MIPGap") if count else None,
                    solver_runtime=attr("Runtime"),nodes=attr("NodeCount"),
                    values={k:v.X for k,v in self.columns.items()} if count else {})

    def statistics(self):
        self.model.update()
        return dict(variables=self.model.NumVars,constraints=self.model.NumConstrs,nonzeros=self.model.NumNZs)


def execute_authorized(model,config,authorization,work_dir,expected=None):
    """The sole real-SDK entry. False authorization refuses before import/Env/Model."""
    compiled = compile_model(model)
    if authorization.get("execution_authorized") is not True:
        raise PermissionError("SOLVER_EXECUTION_AUTHORIZED=FALSE;no SDK import or API call")
    if (compiled["model_sha256"] not in authorization.get("allowed_model_sha256",())
            or authorization.get("solver_config_sha256") != identity(config)):
        raise PermissionError("authorization does not cover this frozen model/config identity")
    if expected is None or not {"service_scaled","cost_scaled","R0_ranges","R1_ranges","R1"} <= set(expected):
        raise ValueError("frozen independent synthetic reference required before any SDK call")
    if authorization.get("allowed_reference_sha256",{}).get(compiled["model_sha256"]) != identity(expected):
        raise PermissionError("independent reference is outside frozen authorization identity")
    if authorization.get("backend_code_sha256") != backend_code_identity():
        raise PermissionError("backend source identity changed or authorization not pinned")
    work_dir = Path(work_dir)
    if not work_dir.is_absolute() or not str(work_dir).isascii():
        raise ValueError("unique absolute ASCII solver work directory required for logs/model evidence")
    work_dir.mkdir(parents=True,exist_ok=False)
    def safe(value):
        if isinstance(value,float) and not math.isfinite(value):
            return str(value)
        if isinstance(value,dict):
            return {key:safe(v) for key,v in value.items()}
        if isinstance(value,(tuple,list)):
            return [safe(v) for v in value]
        return value
    def write(name,payload):
        with (work_dir / name).open("x",encoding="utf-8") as stream:
            json.dump(safe(payload),stream,ensure_ascii=False,indent=2,allow_nan=False)
    write("original_spec.json",compiled["original"])
    write("integer_mapping.json",compiled)
    try:
        sdk = importlib.import_module("gurobipy")
        version = tuple(sdk.gurobi.version())
        if version != tuple(config["required_solver_version"]):
            raise RuntimeError("solver version mismatch;do not silently change frozen parameters")
        with sdk.Env(empty=True) as env:
            env.setParam("LogFile",str(work_dir / "solver.log"))
            env.setParam("OutputFlag",1)
            env.setParam("LogToConsole",0)
            env.start()
            with sdk.Model("B0_direct_independent",env=env) as native:
                for key,value in config["gurobi_parameters"].items():
                    native.setParam(key,value)
                session = GurobiSession(sdk,native,_token=_LIVE_TOKEN)
                def sink(record):
                    index = len(list(work_dir.glob("stage_*.json")))
                    write(f"stage_{index:04d}.json",record)
                    native.write(str(work_dir / f"stage_{index:04d}.mps"))
                result = run_with_session(compiled,session,config,expected,sink,True)
                result.update(solver_version=version,model_sha256=compiled["model_sha256"],
                              real_optimizer_calls=len(result["records"]),expected_reference_verified=expected is not None)
                write("result.json",result)
        artifacts = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(work_dir.iterdir()) if p.is_file()}
        write("sha256_manifest.json",artifacts)  # Env/Model/log are already closed here.
        return result
    except Exception as error:
        write("failure.json",dict(error=str(error),type=type(error).__name__,model_sha256=compiled["model_sha256"],
                                  records=getattr(error,"records",[]),certified=False))
        raise
