"""Integer-scaled SDK plan and exact audit of the unscaled original rows."""
import hashlib
import json
import math
from fractions import Fraction as F
from itertools import product
from pathlib import Path

EXACT_DOUBLE_INTEGER = 2**53-1


def identity(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def backend_code_identity():
    root = Path(__file__).resolve().parents[1]
    return identity({p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*.py"))})


def structured_witness(values):
    """Keep all columns and additionally label every stored pre/post state."""
    output = dict(original_columns=values,terminal_inventory={k:values["x_"+k] for k in ("C","T","O")},
                  preparation_flows=[],preparation_states=[],component_states=[],exposures={},recourse={})
    for name,value in values.items():
        parts = name.split("|")
        if parts[0] == "pre":
            target = "preparation_flows" if parts[1] in ("u","p","f") else "preparation_states"
            output[target].append(dict(kind=parts[1],period=int(parts[2]),quantity=value))
        elif parts[0] == "pre_component":
            output["component_states"].append(dict(item=parts[1],period=int(parts[2]),quantity=value))
        elif name.startswith("H_"):
            output["exposures"][name[2:]] = value
        elif parts[0] == "post":
            output["recourse"].setdefault(parts[1],[]).append(dict(kind=parts[2],index=parts[3:],quantity=value))
    return output


def _integer(value):
    if type(value) is not int or abs(value) > EXACT_DOUBLE_INTEGER:
        raise ValueError("outside exact integer SDK coefficient range")
    return value


def _expression(raw,aliases):
    values = [F(raw["constant"]),*(F(v) for v in raw["terms"].values())]
    scale = math.lcm(*(v.denominator for v in values))
    return dict(scale=scale,constant=_integer(int(F(raw["constant"])*scale)),
                terms={aliases[k]:_integer(int(F(v)*scale)) for k,v in raw["terms"].items() if F(v)})


def compile_model(model):
    original = model.to_dict() if hasattr(model,"to_dict") else model
    aliases = {name:f"v{i:06d}" for i,name in enumerate(original["variables"])}
    variables = []
    for name,spec in original["variables"].items():
        if spec["integer"] is not True:
            raise ValueError("version0.1 certification requires integer columns/objective lattice")
        lb = _integer(math.ceil(F(spec["lb"])))
        ub = None if spec["ub"] is None else _integer(math.floor(F(spec["ub"])))
        if ub is not None and lb > ub:
            raise ValueError("empty integer column domain")
        variables.append(dict(source_name=name,solver_name=aliases[name],lb=lb,ub=ub,stage=spec["stage"],integer=True))
    rows = []
    for index,row in enumerate(original["rows"]):
        expr = _expression(row["expression"],aliases)
        if row["sense"] not in ("=","<="):
            raise ValueError("unsupported row sense")
        rows.append(dict(source_name=row["name"],solver_name=f"r{index:06d}",sense=row["sense"],
                         terms=expr["terms"],rhs=_integer(-expr["constant"]),scale=expr["scale"]))
    objectives = []
    for row in original["objectives"]:
        expr = _expression(row["expression"],aliases)
        objectives.append(dict(**expr,sense=row["sense"]))
    if len(objectives) != 2 or [o["sense"] for o in objectives] != ["max","min"]:
        raise ValueError("exactly two separately executed objective layers required")
    return dict(version="b0-direct-backend-0.1",original=original,model_sha256=identity(original),aliases=aliases,
                variables=variables,rows=rows,objectives=objectives,
                statistics=dict(variables=len(variables),constraints=len(rows),nonzeros=sum(len(r["terms"]) for r in rows)))


def exact_value(expression,assignment):
    return F(expression["constant"])+sum((F(v)*assignment[k] for k,v in expression["terms"].items()),F(0))


def check_primal(compiled,values,integer_tolerance="1/1000000000",active_rows=()):
    """Round integer candidates only, then test original rational data exactly."""
    expected = {v["solver_name"] for v in compiled["variables"]}
    if set(values) != expected:
        raise ValueError("missing/extra solver witness columns")
    rounded = {}
    for key,value in values.items():
        if isinstance(value,float) and not math.isfinite(value):
            raise ValueError("nonfinite solver witness")
        value = F(str(value))
        nearest = round(value)
        if abs(value-nearest) > F(integer_tolerance):
            raise ValueError("integer residual: "+key)
        rounded[key] = _integer(nearest)
    original_values = {v["source_name"]:rounded[v["solver_name"]] for v in compiled["variables"]}
    for key,spec in compiled["original"]["variables"].items():
        value = original_values[key]
        if value < F(spec["lb"]) or spec["ub"] is not None and value > F(spec["ub"]):
            raise ValueError("original variable bound: "+key)
    for row in compiled["original"]["rows"]:
        residual = exact_value(row["expression"],original_values)
        if residual != 0 if row["sense"] == "=" else residual > 0:
            raise ValueError("original exact row: "+row["name"])
    for row in active_rows:
        lhs = sum(coef*rounded[k] for k,coef in row["terms"].items())
        if lhs != row["rhs"] if row["sense"] == "=" else lhs > row["rhs"]:
            raise ValueError("fixed exact layer/policy row: "+row["name"])
    return original_values,rounded


def bounded_policy_box(compiled,limit=1000):
    variables = {v["source_name"]:v for v in compiled["variables"]}
    intervals = []
    for key in ("x_C","x_T","x_O"):
        v = variables[key]
        if v["ub"] is None:
            raise ValueError("joint set cannot be certified with an unbounded policy box")
        intervals.append(range(v["lb"],v["ub"]+1))
    if math.prod(len(r) for r in intervals) > limit:
        raise ValueError("joint-set box too large;range diagnostics are not a complete joint set")
    return tuple(product(*intervals))
