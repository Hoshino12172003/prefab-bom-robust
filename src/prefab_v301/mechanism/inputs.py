"""Case B only. Derive the L.2 panel separately from the intact full panel."""
import json
from dataclasses import replace

from ..adapter import ROOT, Scenario, compile_instance, load_candidate, require
from ..direct_input import Input
from ..direct_preflight import semantic_hash

CONFIG = ROOT / "experiments/configs/v301_phase5b_witness.json"
DOMAINS = ("P1","P2","P3","OPEN","ZERO")


def domain(data, name):
    i = data.inst
    p = i.terminal
    require(i.case == "B" and p.id == "OPEN" and name in DOMAINS
            and not p.min_shared and not p.min_modules and p.fixed_shared is None
            and p.fixed_total is None and p.allowed <= p.shared | p.modules, "need open Case B")
    allowed = {"P1": p.shared, "P2": p.modules, "ZERO": frozenset()}.get(name, p.allowed)
    return replace(data, inst=replace(i, terminal=replace(
        p, id=name, allowed=p.allowed & allowed, min_shared=int(name=="P3"),
        min_modules=int(name=="P3"))))


def restricted(k, name):
    c = json.loads(CONFIG.read_text(encoding="utf8"))
    i = compile_instance(load_candidate(c["case"]), c["base"], "OPEN")
    require(type(k) is int and k in c["k"] and not c["execution_authorized"]
            and i.pre_totals["BUY"] == c["N"] and i.budget == c["budget"]
            and len(i.pre_days) == c["W"] and len(i.post_days) == c["H"]
            and all((o.quantity,o.due,o.release)==(c["D"],c["due"],0) for o in i.orders.values())
            and c["restore_closed_assembly_day"] == c["due"]+1, "witness drift")
    scenarios = {}
    for product in c["open_products"]:
        w = product+"_OPEN"
        caps = dict(i.post_nominal_caps)
        caps["PROC"] = (k, *caps["PROC"][1:])
        blocked = "ASM_B" if product=="A" else "ASM_A"
        caps[blocked] = tuple(0 if t<c["restore_closed_assembly_day"] else n
                              for t,n in enumerate(caps[blocked]))
        scenarios[w] = Scenario(w, semantic_hash(caps), (blocked+"_CLOSED", f"PROC0_{k}"), caps)
    p = i.terminal
    settings = dict(i.settings, risk_panel=c["id"], post_buy_total=c["post_buy_total"],
                    terminal_O_allowed=False, terminal_node=c["terminal_node"], k=k)
    for field in ("g_evt","risk_duration","risk_availability","recovery"):
        settings.pop(field)
    i = replace(i, settings=settings, experiment_id=f"{c['id']}_{k}",
                experiment_sha256=semantic_hash([i.experiment_sha256,c,k]),
                terminal=replace(p, allowed=frozenset(s for s in p.allowed if s[0]==c["terminal_node"])),
                scenarios=scenarios, post_totals=dict(i.post_totals, BUY=c["post_buy_total"]))
    return domain(Input(i,c["clock"],frozenset({"BUY"}),{},{}), name)
