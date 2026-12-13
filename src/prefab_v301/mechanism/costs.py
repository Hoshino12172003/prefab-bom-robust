"""Reporting only. POST rates must be supplied independently, including assembly."""
from fractions import Fraction

from ..adapter import require


def account(d, solution, post_rates=None, post_holding=None, source=None):
    """Use a complete, previously checked integer vector keyed like Direct.v."""
    require(solution.keys()==d.v.keys() and all(type(q) is int and q>=0 for q in solution.values()),
            "incomplete ledger")
    require((post_rates is None and post_holding is None) or source, "missing rate provenance")
    i = d.data.inst
    report = {}
    for w in ("PRE",*i.scenarios):
        pre = w=="PRE"
        rows = {k:[] for k in ("purchase","processing","transport","holding")}
        if not pre:
            rows["assembly"] = []
        for key,n in solution.items():
            if key[0] not in ("I","x") or key[1]!=w or (pre and key[2]==0):
                continue
            _,_,_,name = key
            if key[0]=="I":
                kind = "holding"
                rate = i.holding.get(name) if pre else (post_holding or {}).get(name)
            else:
                a = i.activities[name]
                kind = a.kind
                rate = a.pre_cost if pre else (post_rates or {}).get(name)
            require(rate is None or (type(rate) in (int,Fraction) and rate>=0), "invalid price")
            rows[kind].append(None if rate is None else n*rate)
        amounts = {k:None if None in terms else sum(terms) for k,terms in rows.items()}
        report[w] = dict(amounts, source="SYNTHETIC_PRE" if pre else source or "MISSING",
                         basis="PRE" if pre else "RETURNED_RECOURSE",
                         total=None if None in amounts.values() else sum(amounts.values()))
    return report
