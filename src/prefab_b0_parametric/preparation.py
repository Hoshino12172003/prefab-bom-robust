"""Exact free-timing material replay and one-acquisition cost ledger."""
from dataclasses import dataclass
from fractions import Fraction as F
from .schema import BOM, STATES, Costs, Plan, Policy, Preparation, rational


@dataclass(frozen=True)
class Prepared:
    policy: Policy
    totals: tuple[int, int, int]
    states: dict[int, dict[str, int]]
    exposure: dict[str, int]


def replay(spec: Preparation, plan: Plan):
    spec.numeric()
    u, p, f = plan.mappings()
    for mapping, lead in zip((u,p,f), (20,1,1)):
        if any(not -spec.window <= t < 0 or t+lead > 0 for t,q in mapping.items() if q):
            raise ValueError("outside preparation window or unfinished at reveal")
    n, production, transport = (sum(m.values()) for m in (u,p,f))
    if n > spec.material_bound or production > spec.production or transport > spec.transport:
        raise ValueError("preparation quota or individual BOM component shortage")
    for mapping, rate in ((p,spec.production_rate),(f,spec.transport_rate)):
        if rate is not None and any(q > rate for q in mapping.values()):
            raise ValueError("uniform per-period preparation rate exceeded")
    states, exposure = {}, dict.fromkeys(STATES,0)
    c = t1 = o = 0
    for s in range(-spec.window,1):
        c += u.get(s-20,0)
        t1 += p.get(s-1,0)
        o += f.get(s-1,0)
        c -= p.get(s,0)
        t1 -= f.get(s,0)
        if min(c,t1,o) < 0:
            raise ValueError("consume before arrival/completion; BOM or material balance violated")
        row = dict(C=c,T=t1,O=o,U=sum(q for r,q in u.items() if r <= s < r+20),
                   WIP=sum(q for r,q in p.items() if r <= s < r+1),
                   V=sum(q for r,q in f.items() if r <= s < r+1))
        states[s] = row
        if s < 0:
            for key in STATES:
                exposure[key] += row[key]
    policy = Policy(c,t1,o)
    if any(q and not allowed for q,allowed in zip((c,t1,o),spec.allowed)):
        raise ValueError("terminal buffer support excluded")
    if any(states[0][s] for s in ("U","WIP","V")) or policy.totals != (n,production,transport):
        raise ValueError("cross-reveal pipeline or terminal flow mismatch")
    assert (exposure["U"],exposure["WIP"],exposure["V"]) == (20*n,production,transport)
    assert sum(exposure.values()) == sum(-r*q for r,q in u.items())
    return Prepared(policy,(n,production,transport),states,exposure)


def aggregate_feasible(spec, policy):
    """P0 projection is exact only under Q, without added rate/calendar limits."""
    spec.numeric()
    if spec.production_rate is not None or spec.transport_rate is not None:
        raise ValueError("P0/Q is not a rate-constrained P1/QR projection")
    n,p,f = policy.totals
    return (n <= spec.material_bound and p <= spec.production and f <= spec.transport
            and all(allowed or q == 0 for q,allowed in zip((policy.C,policy.T,policy.O),spec.allowed))
            and (n == 0 or spec.window >= 20) and (p == 0 or spec.window >= 21)
            and (f == 0 or spec.window >= 22))


def jit_plan(policy):
    u = {-20:policy.C,-21:policy.T,-22:policy.O}
    p = {-1:policy.T,-2:policy.O}
    return Plan(tuple((s,q) for s,q in sorted(u.items()) if q),
                tuple((s,q) for s,q in sorted(p.items()) if q), ((-1,policy.O),) if policy.O else ())


def cost_ledger(costs: Costs, mode: str, prepared: Prepared):
    costs.numeric(mode)
    n,p,f = prepared.totals
    acquisition, processing, transport = F(n), rational(costs.alpha)*p, rational(costs.beta)*f
    charges = {charge.state:rational(charge.rate)*prepared.exposure[charge.state] for charge in costs.charges}
    return dict(acquisition=acquisition, processing=processing, transport=transport,
                exposure_charges=charges, total=acquisition+processing+transport+sum(charges.values(),F(0)))


def structural_bounds(spec):
    spec.numeric()
    n = min(spec.material_bound, rational(spec.budget).__floor__()) if spec.window >= 20 else 0
    p = min(n,spec.production) if spec.window >= 21 else 0
    f = min(p,spec.transport) if spec.window >= 22 else 0
    if spec.production_rate is not None:
        p = min(p,spec.production_rate*max(0,spec.window-20))
        f = min(f,p)
    if spec.transport_rate is not None:
        f = min(f,spec.transport_rate*max(0,spec.window-21))
    return dict(N=n,P=p,F=f,component_requirements=tuple(b*n for b in BOM),
                interpretation="Necessary upper bounds,not an enterprise quota or sufficient joint schedule")
