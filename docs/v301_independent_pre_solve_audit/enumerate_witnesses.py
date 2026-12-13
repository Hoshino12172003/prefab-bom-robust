"""Exhaustive path certificate for frozen G1/G2 fixtures. Standard library only."""
import argparse
import csv
import json
from collections import Counter
from fractions import Fraction
from itertools import combinations_with_replacement, product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "experiments/configs/v301_direct_validation_manifest.json"
IDS = ("G", "M_A", "M_B")


def load():
    d = json.loads(FIXTURES.read_bytes())
    assert d["execution_authorized"] is False and len(d["calls"]) == 18
    return {f["fixture_id"]: f["full_input"] for f in d["fixtures"]}


def number(x):
    return Fraction(*x["rational"]) if isinstance(x, dict) else Fraction(x)


def actions(paths):
    a = Counter((t, task) for path in paths for t, task in path)
    return [[t, task, q] for (t, task), q in sorted(a.items())]


def metrics(deliveries, f):
    assert all(o["demand"] == 1 for o in f["orders"])
    due = {o["id"]: o["due"] for o in f["orders"]}
    end = len(f["post_days"])
    ot = sum(deliveries.get(o, end) <= d for o, d in due.items())
    bd = sum(max(0, deliveries.get(o, end) - d) for o, d in due.items())
    old = sum(max(0, deliveries.get(o, end) - d - 1) for o, d in due.items())
    return ot, bd, old


def feasible_resource(starts, active, cap):
    totals = Counter()
    for t, task, q in starts:
        for r, x in active[task]["usage"].items():
            totals[r, t] += q*x
    return all(q <= cap(r, t) for (r, t), q in totals.items())


def prep_options(f):
    by_activity = {a["id"]: a for a in f["activity_rows"]}
    days = f["pre_days"]
    assert all(by_activity[a]["lead"] == 1 for a in f["pre_activity_ids"])
    assert f["pre_total_purchase"] == 2 and f["pre_activity_ids"] == ["BUY_G","SHIP_G","MAKE_A","MAKE_B","SHIP_A","SHIP_B"]
    assert f["protection_terminal"] == [["T",p] for p in IDS]
    paths = []
    for s, t in product(days, repeat=2):
        if t < s + 1:
            continue
        basic = [(s, "BUY_G"), (t, "SHIP_G")]
        hold = t - s - 1 - (t + 1)
        cost = Fraction(5, 4) + hold * number(f["holding_cost"])
        paths.append(("G", basic, cost))
        for m in days:
            if m >= t + 1:
                for p in ("A","B"):
                    hold = t-s-1 + m-t-1 - (m+1)
                    cost = Fraction(7, 4) + hold * number(f["holding_cost"])
                    paths.append(("M_"+p, [*basic, (m, "MAKE_"+p)], cost))
    assert len(paths) == 14
    buckets = {}
    for n in range(f["pre_total_purchase"] + 1):
        for combo in combinations_with_replacement(range(len(paths)), n):
            chosen = [paths[i] for i in combo]
            prep = actions(p[1] for p in chosen)
            assert feasible_resource(prep, by_activity, lambda r,t:f["pre_start_capacity"][r][days.index(t)])
            # There is a separate, non-binding 0-minus receipt slot under RECEIPT.
            assert all(q <= f["pre_buy_receipt_capacity"][f["pre_buy_receipt_days"].index("0-" if t+1==0 else t+1)]
                       for t, a, q in prep if a == "BUY_G")
            cost = sum((p[2] for p in chosen), Fraction(0))
            assert cost <= number(f["pre_budget"])
            state = tuple(sum(p[0] == sku for p in chosen) for sku in IDS)
            entries = buckets.setdefault(state, {})
            key = tuple(tuple(s) for s in prep)
            assert entries.setdefault(key, cost) == cost
    return buckets


def service_envelope(f, state, sc):
    """Project each inventory token onto its full, possibly delayed, single-order path."""
    f_orders = {o["id"]: o for o in f["orders"]}
    by_activity = {a["id"]: a for a in f["activity_rows"]}
    horizon = f["post_days"]
    available = [p for p, q in zip(IDS, state) for _ in range(q)]
    eligible = []
    for token in available:
        candidates = [(None, None, ())]
        for part in f_orders:
            if token != "G" and token != "M_"+part:
                continue
            for made in (horizon if token == "G" else [None]):
                for ship, assemble, deliver in product(horizon, repeat=3):
                    if made is not None and ship < made + 1 or assemble < ship + 1 or deliver < assemble:
                        continue
                    if assemble < f_orders[part]["release"]:
                        continue
                    a = ([(made, "MAKE_"+part)] if made is not None else []) + [
                        (ship, "SHIP_"+part), (assemble, "ASSEMBLE_"+part)]
                    candidates.append((part, deliver, a))
        eligible.append(candidates)
    envelope = {}
    for selection in product(*eligible):
        delivered = {p:t for p,t,a in selection if p is not None}
        if len(delivered) != sum(p is not None for p,t,a in selection):
            continue
        starts = actions(a for p,t,a in selection)
        if not feasible_resource(starts, by_activity, lambda r,t:f["post_caps"][sc][r][t]):
            continue
        envelope.setdefault(tuple(sorted(delivered.items())), starts)
    assert envelope
    return envelope


def g1(fixtures):
    data = {}
    for id, f in fixtures.items():
        if f["test_type"] != "T3_THREE_LEVEL":
            continue
        buckets = prep_options(f)
        entries = []
        for state, plans in sorted(buckets.items()):
            witnesses = {}
            floors = {}
            for sc in f["post_caps"]:
                envelopes = service_envelope(f, state, sc)
                traces = []
                for dates, starts in sorted(envelopes.items()):
                    v = metrics(dict(dates), f)
                    traces.append({"delivery_dates": dict(dates), "starts": starts,
                                   "OTD":v[0], "BD":v[1], "BD_original":v[2]})
                witnesses[sc] = traces
                floors[sc] = max(row["OTD"] for row in traces)
            z = min(floors.values())
            b = max(min(t["BD"] for t in rs if t["OTD"] >= z) for rs in witnesses.values())
            c = min(plans.values())
            reps = {}
            for sc, traces in witnesses.items():
                reps[sc] = min((t for t in traces if t["OTD"] >= z),
                               key=lambda t:(t["BD"],-t["OTD"],sum(t["delivery_dates"].values())))
            entries.append({"terminal":state,"feasible":True,"worst_OTD":z,"worst_BD_at_own_floor":b,
                            "minimum_PRE_cost":str(c),"representative_recourse":reps,
                            "all_PRE_schedules":[{"starts":p,"cost":str(fee)} for p,fee in sorted(plans.items())],
                            "attainable_deliveries_by_scenario":witnesses})
        z = max(e["worst_OTD"] for e in entries)
        first = [e for e in entries if e["worst_OTD"] == z]
        b = min(e["worst_BD_at_own_floor"] for e in first)
        second = [e for e in first if e["worst_BD_at_own_floor"] == b]
        c = min(Fraction(e["minimum_PRE_cost"]) for e in second)
        third = [e for e in second if Fraction(e["minimum_PRE_cost"]) == c]
        data[id] = {"constants":{"H":len(f["post_days"]),"due":2},"policies":entries,
                    "first_stage_vectors":len(entries),"timed_PRE_count":sum(len(e["all_PRE_schedules"]) for e in entries),
                    "old_BD_on_level_1_face":min(max(min(t["BD_original"] for t in ts if t["OTD"]>=z)
                                                     for ts in e["attainable_deliveries_by_scenario"].values())
                                                 for e in first),
                    "level_1":{"value":z,"policies":[e["terminal"] for e in first]},
                    "level_2":{"value":b,"policies":[e["terminal"] for e in second]},
                    "level_3":{"value":str(c),"policies":[e["terminal"] for e in third],
                               "timed_ties":[p for e in third for p in e["all_PRE_schedules"] if Fraction(p["cost"])==c]}}
    return data


def forward(s, days, buy):
    pathway = []
    if buy:
        pathway.append([s,"BUY_G",1])
        s += 1
    for act in ("SHIP_G","MAKE_A","SHIP_A"):
        if s+1 not in days:
            return pathway, {}
        pathway.append([s,act,1])
        s += 1
    if s in days:
        return [*pathway,[s,"ASSEMBLE_A",1]], {"A":s}
    return pathway,{}


def g2(fixtures):
    rows=[]
    for fid,f in fixtures.items():
        if f["test_type"] == "T3_THREE_LEVEL":
            continue
        off=f["materialized_purchase_charge_offset"]
        pre=f["test_type"]=="BOUNDARY_BUDGET"
        for sc,cap in f["post_caps"].items():
            dates=(f["pre_days"] if pre else f["post_days"])
            for t in [None,*dates]:
                finish=None if t is None else t+1
                charged=None if t is None else t+off
                slot="0-" if pre and charged==0 else charged
                available=None
                reason=""
                fee=Fraction(0)
                prep,post,delivery=[],[],{}
                if t is None:
                    reason="FEASIBLE_NO_PURCHASE"
                elif pre:
                    available=(f["pre_buy_receipt_capacity"][f["pre_buy_receipt_days"].index(slot)]
                               if off else f["pre_start_capacity"]["BUY"][f["pre_days"].index(t)])
                    fee=Fraction(1)+number(f["holding_cost"])*max(0,-finish)
                    reason="QUOTA_ZERO" if not available else ("OVER_PRE_BUDGET" if fee>f["pre_budget"] else "FEASIBLE")
                    if reason=="FEASIBLE":
                        prep=[[t,"BUY_G",1]]
                        post,delivery=forward(0,f["post_days"],False)
                elif finish not in f["post_days"]:
                    reason="FINISH_BEYOND_H"
                else:
                    available=cap["BUY"][charged]
                    reason="QUOTA_ZERO" if not available else "FEASIBLE"
                    if reason=="FEASIBLE":
                        post,delivery=forward(t,f["post_days"],True)
                m=metrics(delivery,f) if reason.startswith("FEASIBLE") else (None,None,None)
                rows.append({"fixture_id":fid,"scenario":sc,"phase":"PRE" if pre else "POST",
                             "start":t,"receipt":"0-" if pre and finish==0 else finish,"charge_slot":slot,
                             "daily_buy_cap":available,"capacity_cost_PRE":str(fee),
                             "feasibility":reason,"OTD":m[0],"BD":m[1],"BD_original":m[2],
                             "arrival_inventory_delta":(["U","G",1] if reason=="FEASIBLE" else []),
                             "PRE_starts":prep,"POST_starts":post,"deliveries":delivery})
    return rows


def write_csv(path, rows):
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]))
        w.writeheader()
        for row in rows:
            w.writerow({k:json.dumps(v,separators=(",",":")) if isinstance(v,(tuple,list,dict)) else v for k,v in row.items()})


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    ff=load()
    cert=g1(ff)
    with (args.output/"G1_OPTIMALITY_CERTIFICATE.json").open("x", encoding="utf-8") as stream:
        json.dump(cert,stream,indent=2)
        stream.write("\n")
    write_csv(args.output/"G1_COMPLETE_ENUMERATION.csv",[
        {"fixture_id":id,"g":e["terminal"][0],"m_a":e["terminal"][1],"m_b":e["terminal"][2],
         "worst_case_OTD":e["worst_OTD"],"worst_case_BD_at_own_OTD_floor":e["worst_BD_at_own_floor"],
         "PRE_cost_minimum":e["minimum_PRE_cost"],"feasible":e["feasible"],"PRE_timed_schedules":len(e["all_PRE_schedules"]),
         "least_cost_PRE_starts":next(p["starts"] for p in e["all_PRE_schedules"] if p["cost"]==e["minimum_PRE_cost"]),
         "attaining_recourse":e["representative_recourse"]}
        for id,c in cert.items() for e in c["policies"]])
    rows=g2(ff)
    write_csv(args.output/"G2_CLOCK_ENUMERATION.csv",rows)
    print(f"G1: {sum(c['first_stage_vectors'] for c in cert.values())} terminal rows; "
          f"{sum(c['timed_PRE_count'] for c in cert.values())} timed PRE schedules")
    print(f"G2: {len(rows)} calendar/ordering rows, including no-order and rejected entries")
    for fid,c in cert.items():
        print(fid, [(c[f"level_{i}"]["value"],c[f"level_{i}"]["policies"]) for i in range(1,4)])


if __name__=="__main__":
    main()
