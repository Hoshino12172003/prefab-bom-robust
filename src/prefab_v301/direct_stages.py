"""One serial L1/L2/L3 chain per instance. No dispatch, retry or automatic authorization."""
import json
from math import isfinite
from pathlib import Path

import gurobipy as gp
from gurobipy import GRB

from .adapter import require
from .direct_check import matrix, check, witness
from .direct_input import frozen, rational
from .direct_preflight import semantic_hash, normalized


PARAMETERS = (("Threads", "threads"), ("Seed", "seed"), ("TimeLimit", "time_limit_seconds_per_call"),
                      ("MIPGap", "mip_gap"), ("MIPGapAbs", "mip_gap_abs"), ("MemLimit", "solver_mem_gb"),
                      ("SoftMemLimit", "solver_soft_mem_gb"), ("FeasibilityTol", "feasibility_tol"),
                      ("IntFeasTol", "int_feas_tol"))


def configure(model, profile):
    for name, key in PARAMETERS:
        model.setParam(name, float(rational(profile[key])))


class Stages:
    """Consume actual solver attributes OR isolated simulated observations, never both."""
    def __init__(self, direct, calls, *, simulated=False):
        self.d = direct
        self._simulated = simulated
        self.calls = calls
        self.records = []
        self.failure = None
        self.stopped = False
        require(not direct.locks and len(calls) == 3, "fresh three-level model required")
        previous = None
        for j, c in enumerate(calls):
            require(c["stage"] == j+1 and c["objective"] == direct.data.inst.objectives[j]
                    and c["fixture_id"] == direct.data.inst.experiment_id and c["identity"] == direct.identity
                    and c["predecessor"] == previous and c["call_sha256"] == semantic_hash(
                        {k: v for k, v in c.items() if k != "call_sha256"}), "invalid call chain")
            previous = c["call_sha256"]
        self.chain_id = semantic_hash(calls)

    @property
    def simulated(self):
        return self._simulated

    def inspect_stage(self):
        """Check identity before handing off to a separately authorized runner."""
        require(not self.stopped and len(self.records) < 3, "chain closed")
        j = len(self.records)
        d, c = self.d, self.calls[j]
        snap = matrix(d)
        require(semantic_hash(self.calls) == self.chain_id and snap[3] == c["matrix_sha256"]
                and d.data.identity() == d.identity and j == len(d.locks), "identity drift")
        predecessor = None
        for past, call in zip(self.records, self.calls):
            require(past["digest"] == semantic_hash({k: v for k, v in past.items() if k != "digest"})
                    and past["previous"] == predecessor and past["call"] == call["call_sha256"] and past["simulated"] == self.simulated,
                    "prior certificate drift")
            predecessor = past["digest"]
        return snap

    def accept(self, observation=None):
        require(not self.stopped and len(self.records) < 3, "chain closed")
        try:
            snap = self.inspect_stage()
            self.stopped = True
            return self._accept(observation, snap)
        except Exception as exc:
            self.stopped = True
            self.failure = {"stage": len(self.records)+1, "reason": str(exc),
                            "status": observation.get("status") if self.simulated and observation
                            else self.d.model.Status}
            raise

    def _accept(self, observation, snap):
        j = len(self.records)
        d, c = self.d, self.calls[j]
        m = d.model
        if not self.simulated:
            profile = frozen()["run_profile"]
            require(all(getattr(m.Params, name) == float(rational(profile[key])) for name, key in PARAMETERS),
                    "parameter drift")
            require(observation is None and m.Status == GRB.OPTIMAL and m.SolCount > 0, "no certified solver result")
            require(m.ConstrVio <= 1e-8 and m.BoundVio <= 1e-8 and m.IntVio <= 1e-9,
                    "raw constraint residual")
            observation = dict(max_violation=m.MaxVio, status=m.Status, incumbent=m.ObjVal, bound=m.ObjBoundC, gap=m.MIPGap,
                               values=m.getAttr("X"), runtime=m.Runtime, nodes=m.NodeCount)
        require(observation and observation["status"] == GRB.OPTIMAL and observation["gap"] == 0,
                "non-optimal or nonzero gap")
        raw = observation["values"]
        require(len(raw) == len(d.v) and all(isfinite(v) and abs(v-round(v)) <= 1e-9 for v in raw),
                "integer residual")
        values = list(map(round, raw))
        starts = {w: {} for w in ["PRE", *d.data.inst.scenarios]}
        deliveries = {w: {} for w in d.data.inst.scenarios}
        for key, n in zip(d.v, values):
            if key[0] in ("x", "y") and n:
                kind, w, t, k = key
                (starts if kind == "x" else deliveries)[w][t, k] = n
        responses = {w: (starts[w], deliveries[w]) for w in deliveries}
        ledger, levels, traces = witness(d.data, starts["PRE"], responses)
        require(all(ledger.get(k, 0) == v for k, v in zip(d.v, values) if k[0] not in ("z", "b")),
                "physical state drift")
        ticks = check(d, snap, values, levels)
        require(all(abs(observation[k]-ticks) <= 1e-8 for k in ("incumbent", "bound")), "unclosed bound")
        require(levels[j] == rational(c["expected"]), "independent answer mismatch")
        require(all(abs(v) < 2**53 for v in (ticks, *values)), "unsafe numerical magnitude")
        record = normalized(dict(matrix=snap[3], model=d.identity, call=c["call_sha256"], simulated=self.simulated,
            previous=self.records[-1]["digest"] if j else None, stage=j+1, levels=levels,
            solver_version=gp.gurobi.version() if not self.simulated else None,
            rhs={w:s.rhs_sha256 for w,s in d.data.inst.scenarios.items()},
            inventory=[(k[1:],v) for k,v in zip(d.v,values) if k[0]=="I"],
            balances=[(k[1:],v) for k,v in zip(d.v,values) if k[0]=="U"],
            exact_integer_max_residual=0,
            evidence=observation, cost_scale=d.scale, scenario_label="FEASIBLE_TRACE_NOT_EXACT_Q",
            scenarios={w: dict(otd=t.on_time, bd=t.backlog_vehicle_days,
                               unfilled=t.terminal_unfilled, terminal=sorted(t.terminal.items()))
                       for w,t in traces.items()}, worst_otd=[w for w,t in traces.items() if t.on_time == levels[0]],
            worst_bd=[w for w,t in traces.items() if t.backlog_vehicle_days == levels[1]],
            activities=[(w,t,k,n) for w,r in starts.items() for (t,k),n in r.items()],
            deliveries=[(w,t,k,n) for w,r in deliveries.items() for (t,k),n in r.items()]))
        record["digest"] = semantic_hash(record)
        self.records.append(record)
        if j < 2:
            d._advance(levels[j])
            self.stopped = False
        return record

    def save(self, directory):
        folder = Path(directory) / ("simulation" if self.simulated else "solver")
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / (self.chain_id+".json")).open("x", encoding="utf8") as f:
            json.dump(dict(stopped=self.stopped, failure=self.failure, records=self.records), f, indent=2)
