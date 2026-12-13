"""Independent event-ledger verifier. No imports from the certificate generator or production."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "experiments/configs/v301_direct_validation_manifest.json"


def exact(x):
    return Fraction(*x["rational"]) if isinstance(x, dict) else Fraction(x)


def fingerprint(x):
    return sha256(json.dumps(x, sort_keys=True, separators=(",",":"),ensure_ascii=False).encode()).hexdigest()


def event_line(f, phase, opens, starts, deliveries, scene=None):
    """Charge daily capacity up front, then verify physical stock independently."""
    pre=phase=="PRE"
    days=f["pre_days"] if pre else f["post_days"]
    final=0 if pre else days[-1]
    acts={a["id"]:a for a in f["activity_rows"]}
    orders={o["id"]:o for o in f["orders"]}
    byday=defaultdict(list)
    load=Counter()
    count_buy=0
    fee=Fraction()
    for day,aid,q in starts:
        a=acts[aid]
        assert type(q) is int and q>0 and day in days and day+a["lead"]<=final
        if pre:
            assert aid in f["pre_activity_ids"]
            fee+=exact(a["prep_incremental_cost"])*q
        elif aid.startswith("ASSEMBLE_"):
            order=next(o for o in orders.values() if o["assembly"]==aid)
            assert day>=order["release"]
        for r,n in a["usage"].items():
            t=day+(f["materialized_purchase_charge_offset"] if r=="BUY" else 0)
            load[r,t]+=n*q
        if aid=="BUY_G":
            count_buy+=q
        byday[day].append((a,q))
    assert count_buy<=f["pre_total_purchase" if pre else "post_total_purchase"]
    for (r,t),n in load.items():
        if pre and r=="BUY" and f["materialized_purchase_charge_offset"]:
            cap=f["pre_buy_receipt_capacity"][f["pre_buy_receipt_days"].index("0-" if t==0 else t)]
        else:
            bound=f["pre_start_capacity"] if pre else f["post_caps"][scene]
            cap=bound[r][days.index(t)]
        assert n<=cap
    balances=Counter(opens)
    pipeline=defaultdict(Counter)
    close=[]
    due={o:x["due"] for o,x in orders.items()}
    remaining={o:x["demand"] for o,x in orders.items()}
    otd=bd=bd_old=0
    legal={tuple(v) for v in f["legal_states"]}

    def check():
        assert balances.keys()<=legal and all(0<=q<=f["item_cap"] for q in balances.values())
        for n in f["nodes"]:
            assert sum(v for (p,_),v in balances.items() if n==p)<=f["node_cap"]

    for day in [*days,0] if pre else days:
        received=pipeline.pop(day,Counter())
        balances.update(received)
        check()
        for a,q in sorted(byday[day],key=lambda row:row[0]["lead"]):
            for n,p,u in a["inputs"]:
                assert balances[n,p]>=q*u
                balances[n,p]-=q*u
            out=pipeline[day+a["lead"]] if a["lead"] else balances
            for n,p,u in a["outputs"]:
                out[n,p]+=q*u
            check()
        for oid,when in deliveries.items():
            if when==day:
                dest=tuple(orders[oid]["delivery_state"])
                assert not pre and day>=orders[oid]["release"]
                assert balances[dest]>=1 and remaining[oid]>=1
                balances[dest]-=1
                remaining[oid]-=1
                otd+=int(day<=due[oid])
        close.append({"day":"0-" if pre and day==0 else day,
                      "arrivals":[[*k,q] for k,q in sorted((+received).items())],
                      "in_hand":[[*k,q] for k,q in sorted((+balances).items())],
                      "pipeline":[[t,*k,q] for t,lot in sorted(pipeline.items()) for k,q in sorted((+lot).items())]})
        if pre:
            if day<0:
                fee+=sum(balances.values())*exact(f["holding_cost"])
        else:
            bd+=sum(n for o,n in remaining.items() if due[o]<=day)
            bd_old+=sum(n for o,n in remaining.items() if due[o]<day)
    assert not any(pipeline.values())
    if pre:
        assert (+balances).keys()<={tuple(v) for v in f["protection_terminal"]}
        assert fee<=f["pre_budget"]
    return +balances,fee,(otd,bd,bd_old),close


def all_post_dates(f, sc, opening):
    """Enumerate event states by day, a different search from the material-token paths."""
    assert f["post_total_purchase"]==0
    state=tuple(sorted(tuple(s) for s in f["legal_states"]))
    si={v:i for i,v in enumerate(state)}
    orders=sorted(f["orders"],key=lambda o:o["id"])
    ids={o["id"]:i for i,o in enumerate(orders)}
    table=sorted((a for a in f["activity_rows"] if a["id"]!="BUY_G"),key=lambda a:a["lead"])
    caps=f["post_caps"][sc]
    horizon=f["post_days"]
    zero=(0,)*len(state)
    buffer={(tuple(opening[v] for v in state),zero,(-1,-1))}
    for day in horizon:
        following=set()
        for carry,arrived,dates in buffer:
            stock=tuple(a+b for a,b in zip(carry,arrived))
            def starts(i,inventory,pipe,used):
                if i==len(table):
                    candidates=[o for o in orders if dates[ids[o["id"]]]==-1 and day>=o["release"]
                                and inventory[si[tuple(o["delivery_state"])]]>0]
                    for sel in product((False,True),repeat=len(candidates)):
                        s=list(inventory); d=list(dates)
                        for keep,o in zip(sel,candidates):
                            if keep:
                                s[si[tuple(o["delivery_state"])]]-=1
                                d[ids[o["id"]]]=day
                        following.add((tuple(s),pipe,tuple(d)))
                    return
                a=table[i]
                lim=0
                if day+a["lead"]<=horizon[-1]:
                    lim=min([inventory[si[n,p]]//q for n,p,q in a["inputs"]]+
                            [(caps[r][day]-used[r])//q for r,q in a["usage"].items()])
                for q in range(lim+1):
                    s=list(inventory); p=list(pipe); u=used.copy()
                    for n,k,nq in a["inputs"]:
                        s[si[n,k]]-=q*nq
                    dest=p if a["lead"] else s
                    for n,k,nq in a["outputs"]:
                        dest[si[n,k]]+=q*nq
                    for r,n in a["usage"].items():
                        u[r]+=q*n
                    starts(i+1,tuple(s),tuple(p),u)
            starts(0,stock,zero,Counter())
        buffer=following
    return {tuple((o["id"],d) for o,d in zip(orders,ds) if d!=-1) for _,_,ds in buffer}


def all_pre_schedules(f):
    """Enumerate dated aggregate actions directly, without labeling material tokens."""
    table=[a for a in f["activity_rows"] if a["id"] in f["pre_activity_ids"]]
    days=f["pre_days"]
    allowed={tuple(k) for k in f["protection_terminal"]}
    assert all(a["lead"]==1 for a in table)
    found=set()

    def next_day(day_i, opening, purchased, plan):
        if day_i==len(days):
            if (+opening).keys()<=allowed:
                found.add(tuple(sorted(plan)))
            return
        day=days[day_i]
        caps={r:n[day_i] for r,n in f["pre_start_capacity"].items()}

        def assign(i, stock, receipts, left, bought, starts):
            if i==len(table):
                next_day(day_i+1, +stock+receipts, bought, starts)
                return
            a=table[i]
            aid=a["id"]
            limit=min([stock[n,p]//q for n,p,q in a["inputs"]] + [left[r]//q for r,q in a["usage"].items()])
            if aid=="BUY_G":
                limit=min(limit,f["pre_total_purchase"]-bought)
            for q in range(limit+1):
                s=stock.copy(); dest=receipts.copy(); remaining=left.copy()
                for n,p,m in a["inputs"]:
                    s[n,p]-=q*m
                for n,p,m in a["outputs"]:
                    dest[n,p]+=q*m
                for r,m in a["usage"].items():
                    remaining[r]-=q*m
                assign(i+1,s,dest,remaining,bought+(q if aid=="BUY_G" else 0),
                       starts+[(day,aid,q)] if q else starts)

        assign(0,opening,Counter(),caps,purchased,plan)

    next_day(0,Counter(),0,[])
    return found


def verify(out,manifest):
    fixtures={r["fixture_id"]:r for r in manifest["fixtures"]}
    for r in fixtures.values():
        assert fingerprint(r["full_input"])==r["math_sha256"]
        assert fingerprint(r["analytic_reference"])==r["reference_sha256"]
    assert not manifest["execution_authorized"] and all(not r["execution_authorized"] for r in manifest["calls"])
    g1=json.loads((out/"G1_OPTIMALITY_CERTIFICATE.json").read_bytes())
    pre_count=0
    post_count=0
    for key,entry in g1.items():
        f=fixtures[key]["full_input"]
        ref=fixtures[key]["analytic_reference"]
        assert entry["first_stage_vectors"]==10
        independent_pre=all_pre_schedules(f)
        assert entry["timed_PRE_count"]==len(independent_pre)==108
        assert independent_pre=={tuple(tuple(t) for t in p["starts"])
                                 for e in entry["policies"] for p in e["all_PRE_schedules"]}
        assert {tuple(e["terminal"]) for e in entry["policies"]}=={
            (g,a,b) for g,a,b in product(range(3),repeat=3) if g+a+b<=2}
        quantities=[]
        for e in entry["policies"]:
            stock=+Counter(dict(zip([("T","G"),("T","M_A"),("T","M_B")],e["terminal"])))
            for row in e["all_PRE_schedules"]:
                terminal,fee,_,_=event_line(f,"PRE",{},row["starts"],{})
                assert terminal==stock and fee==Fraction(row["cost"])
                terminal2,fee2,_,_=event_line({**f,"materialized_purchase_charge_offset":1},
                                              "PRE",{},row["starts"],{})
                assert terminal2==terminal and fee2==fee
                pre_count+=1
            assert Fraction(e["minimum_PRE_cost"])==Fraction(5*e["terminal"][0]+7*sum(e["terminal"][1:]),4)
            closed={}
            for sc,traces in e["attainable_deliveries_by_scenario"].items():
                opening=stock+Counter({(n,k):q for n,k,q in f["normal_opening"]})
                actual=all_post_dates(f,sc,opening)
                assert actual=={tuple(sorted(t["delivery_dates"].items())) for t in traces}
                for t in traces:
                    _,_,m,_=event_line(f,"POST",opening,t["starts"],t["delivery_dates"],sc)
                    assert m==(t["OTD"],t["BD"],t["BD_original"])
                    post_count+=1
                closed[sc]=[(t["OTD"],t["BD"]) for t in traces]
            floor=min(max(o for o,b in pairs) for pairs in closed.values())
            bd=max(min(b for o,b in pairs if o>=floor) for pairs in closed.values())
            assert (floor,bd)==(e["worst_OTD"],e["worst_BD_at_own_floor"])
            quantities.append((floor,bd,Fraction(e["minimum_PRE_cost"]),e["terminal"]))
        best=min((-z,b,c) for z,b,c,_ in quantities)
        assert (-best[0],best[1],best[2])==(ref["z1"],ref["z2"],exact(ref["z3"]))
        for i in (1,2,3):
            val=entry[f"level_{i}"]["value"]
            assert exact(val)==exact(ref[f"z{i}"])
            assert entry[f"level_{i}"]["policies"]==ref[f"level_{i}_policies"]
        assert entry["old_BD_on_level_1_face"]==0
        print(key,"complete event-time feasible delivery sets agree across every terminal vector in both scenarios",
              "(original-PDF BD:",entry["old_BD_on_level_1_face"],")")
    print(f"G1 verified {pre_count} PRE traces in both clocks; {post_count} POST scenario/date witnesses")
    scenario_days=defaultdict(set); grouped=defaultdict(list); ledger=[]
    with (out/"G2_CLOCK_ENUMERATION.csv").open(encoding="utf-8-sig",newline="") as csvfile:
        rows=list(csv.DictReader(csvfile))
    for r in rows:
        f=fixtures[r["fixture_id"]]["full_input"]
        t=int(r["start"]) if r["start"] else None
        pre=r["phase"]=="PRE"
        sc=r["scenario"]
        off=f["materialized_purchase_charge_offset"]
        key=(r["fixture_id"],sc)
        assert t not in scenario_days[key]
        scenario_days[key].add(t)
        if t is None:
            condition="FEASIBLE_NO_PURCHASE"
        elif pre:
            d=t+off
            cap=(f["pre_buy_receipt_capacity"][f["pre_buy_receipt_days"].index("0-" if d==0 else d)]
                 if off else f["pre_start_capacity"]["BUY"][f["pre_days"].index(d)])
            fee=1+exact(f["holding_cost"])*(-t-1)
            condition="QUOTA_ZERO" if not cap else ("OVER_PRE_BUDGET" if fee>f["pre_budget"] else "FEASIBLE")
        elif t+1 not in f["post_days"]:
            condition="FINISH_BEYOND_H"
        else:
            condition="FEASIBLE" if f["post_caps"][sc]["BUY"][t+off] else "QUOTA_ZERO"
        assert r["feasibility"]==condition
        if not condition.startswith("FEASIBLE"):
            continue
        st,fee,_,before=event_line(f,"PRE",{},json.loads(r["PRE_starts"]),{})
        assert fee==Fraction(r["capacity_cost_PRE"])
        opening=st+Counter({(n,k):q for n,k,q in f["normal_opening"]})
        _,_,m,after=event_line(f,"POST",opening,json.loads(r["POST_starts"]),json.loads(r["deliveries"]),sc)
        assert m==tuple(int(r[k]) for k in ["OTD","BD","BD_original"])
        grouped[r["fixture_id"]].append((sc,t,fee,m))
        ledger.append({"fixture_id":r["fixture_id"],"scenario":sc,"choice":t,
                       "PRE":before,"POST":after})
    for (key,sc),days in scenario_days.items():
        f=fixtures[key]["full_input"]
        assert days=={None,*f["pre_days" if f["test_type"]=="BOUNDARY_BUDGET" else "post_days"]}
    for fid,rs in grouped.items():
        ref=fixtures[fid]["analytic_reference"]
        f=fixtures[fid]["full_input"]
        if f["test_type"]=="RISE_CLOCK":
            per_scene=[]
            old_scene=[]
            for sc in f["post_caps"]:
                m=min((-o,b) for s,_,_,(o,b,_) in rs if s==sc)
                per_scene.append((-m[0],m[1]))
                old_scene.append(min((-o,old) for s,_,_,(o,_,old) in rs if s==sc)[1])
            level=(min(o for o,b in per_scene),max(b for o,b in per_scene),0)
            old_bd=max(old_scene)
        else:
            optimum=min((-o,b,c) for _,_,c,(o,b,_) in rs)
            level=(-optimum[0],optimum[1],optimum[2])
            old_bd=min((-o,old,c) for _,_,c,(o,_,old) in rs)[1]
        assert level==(ref["z1"],ref["z2"],exact(ref["z3"]))
        assert old_bd==int(fid=="B_BUY_BOUNDARY_RECEIPT")
        print(fid,"clock placements and feasible traces verified",tuple(str(x) for x in level),
              "(original-PDF BD:",old_bd,")")
    print(f"G2 verified {len(rows)} legal/rejected date entries, including {len(ledger)} feasible inventory ledgers")
    return ledger


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    ap.add_argument("--write-ledger",action="store_true")
    a=ap.parse_args()
    manifest=json.loads(MANIFEST.read_bytes())
    ledger=verify(a.output,manifest)
    if a.write_ledger:
        with (a.output/"G2_INVENTORY_LEDGER.json").open("x",encoding="utf-8") as f:
            json.dump(ledger,f,indent=2)
            f.write("\n")


if __name__=="__main__":
    main()
