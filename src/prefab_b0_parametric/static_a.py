"""Static prepositioned-inventory relaxation, distinct from economic objective A."""
from dataclasses import replace
from fractions import Fraction as F
from .schema import BOM, Costs, STATES, rational
from .direct import build_direct
from .linear import Expr


def build_static_a(network,profiles,spec,costs,mode="P1"):
    spec.numeric()
    costs.numeric(mode)
    bound = int(rational(spec.budget))
    surrogate = replace(spec,window=22,supply=bound,production=bound,transport=bound,
                        components=tuple(b*bound for b in BOM),production_rate=None,transport_rate=None)
    direct = build_direct(network,profiles,surrogate,Costs(costs.alpha,costs.beta),"P0")
    model,refs = direct.model,direct.refs
    model.metadata.update(formulation="STATIC_A_RELAXATION",source_comparator_mode=mode,
        scope_of_relaxation="drop preparation window/quotas/rates;retain support,risk,service,budget,cost account",
        node_exposure="free nonnegative relaxation,not fabricated physical holding")
    if mode == "P2":
        c,t,o = refs["x"]
        n,p,f = c+t+o,t+o,o
        exposure = {s:model.var("H_"+s) for s in STATES}
        for state,value in (("U",20*n),("WIP",p),("V",f)):
            model.row("static_pipeline_"+state,exposure[state],"=",value)
        expense = refs["cost"]+sum((rational(charge.rate)*exposure[charge.state] for charge in costs.charges),Expr())
        model.rows = [row for row in model.rows if row[0] != "pre_budget"]
        model._row_names.remove("pre_budget")
        model.row("pre_budget",expense,"<=",spec.budget)
        refs.update(cost=expense,exposure=exposure)
        model.objectives[1] = ("min",expense)
    return direct
