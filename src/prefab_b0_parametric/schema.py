"""Explicit units and exact rational parameters; unknown is never zero."""
from dataclasses import dataclass
from fractions import Fraction as F

BOM = (10, 6, 4)
LEADS = (20, 1, 1)
STATES = ("C", "T", "O", "U", "WIP", "V")
SYNTHETIC = "SYNTHETIC_VERIFICATION_ONLY"


def integer(value):
    if type(value) is not int or value < 0:
        raise ValueError("nonnegative integer required")
    return value


def rational(value):
    if value is None or isinstance(value, (bool, float)):
        raise ValueError("explicit exact value required; use integer/Fraction/string, not NULL/float")
    result = F(value)
    if result < 0:
        raise ValueError("negative parameter")
    return result


@dataclass(frozen=True, order=True)
class Policy:
    C: int
    T: int
    O: int

    def __post_init__(self):
        for value in (self.C, self.T, self.O):
            integer(value)

    @property
    def totals(self):
        return self.C + self.T + self.O, self.T + self.O, self.O


@dataclass(frozen=True)
class Preparation:
    window: int
    supply: int
    production: int
    transport: int
    budget: F | None
    components: tuple[int, int, int]
    allowed: tuple[bool, bool, bool] = (True, True, True)
    production_rate: int | None = None
    transport_rate: int | None = None
    qualified_receipt_at_0: bool = True
    scope: str = SYNTHETIC

    def __post_init__(self):
        for value in (self.window, self.supply, self.production, self.transport, *self.components):
            integer(value)
        if len(self.components) != 3 or len(self.allowed) != 3 or any(type(a) is not bool for a in self.allowed):
            raise ValueError("three component limits and three support flags required")
        if type(self.qualified_receipt_at_0) is not bool:
            raise ValueError("receipt qualification must be an explicit boolean assumption")
        for value in (self.production_rate, self.transport_rate):
            if value is not None:
                integer(value)
        if self.budget is not None:
            object.__setattr__(self,"budget",rational(self.budget))

    def numeric(self):
        rational(self.budget)
        if not self.qualified_receipt_at_0:
            raise ValueError("unresolved completion/receipt qualification; no free OEM availability")

    @property
    def material_bound(self):
        return min(self.supply, *(q // b for q, b in zip(self.components, BOM)))


@dataclass(frozen=True)
class Charge:
    state: str
    rate: F
    kind: str
    interpretation: str = "SCENARIO_PROXY_NOT_ACTUAL_PAYMENT_OR_WACC"

    def __post_init__(self):
        kinds = {"C":"NODE_HOLDING", "T":"NODE_HOLDING", "O":"NODE_HOLDING",
                 "WIP":"WIP_CAPITAL", "U":"TRANSIT_CAPITAL", "V":"TRANSIT_CAPITAL"}
        if self.state not in kinds or self.kind != kinds[self.state]:
            raise ValueError("state/charge-kind mismatch")
        object.__setattr__(self,"rate",rational(self.rate))
        if self.interpretation != "SCENARIO_PROXY_NOT_ACTUAL_PAYMENT_OR_WACC":
            raise ValueError("this prototype does not certify paid finance, opportunity WACC or real currency")


@dataclass(frozen=True)
class Costs:
    alpha: F | None = None
    beta: F | None = None
    charges: tuple[Charge, ...] = ()
    unit: str = "NORMALIZED_COMPLETE_10_6_4_KIT_REFERENCE"

    def __post_init__(self):
        for key in ("alpha","beta"):
            if getattr(self,key) is not None:
                object.__setattr__(self,key,rational(getattr(self,key)))

    def numeric(self, mode):
        if mode not in ("P0", "P1", "P2"):
            raise ValueError("unknown formulation")
        rational(self.alpha)
        rational(self.beta)
        if self.unit != "NORMALIZED_COMPLETE_10_6_4_KIT_REFERENCE":
            raise ValueError("not a dollar budget or single-cell unit")
        states = [c.state for c in self.charges]
        if mode == "P2":
            if len(states) != 6 or set(states) != set(STATES):
                raise ValueError("P2 requires each of six explicit rates, including intentional zero rates")
        elif self.charges:
            raise ValueError("P0/P1 are base-cost controls; do not silently ignore exposure charges")

    @property
    def terminal_reference(self):
        return F(1), 1 + rational(self.alpha), 1 + rational(self.alpha) + rational(self.beta)


@dataclass(frozen=True)
class Plan:
    # Unique event times; no scenario dimension. Events at0 are receipts only.
    u: tuple[tuple[int, int], ...] = ()
    p: tuple[tuple[int, int], ...] = ()
    f: tuple[tuple[int, int], ...] = ()

    def mappings(self):
        answer = []
        for events in (self.u, self.p, self.f):
            if len({t for t, q in events}) != len(events):
                raise ValueError("duplicate event")
            for t, q in events:
                if type(t) is not int:
                    raise ValueError("integer event time required")
                integer(q)
            answer.append(dict(events))
        return tuple(answer)


@dataclass(frozen=True)
class Profile:
    name: str
    periods: tuple[int, ...]
    release: tuple[F, ...]
    production: tuple[F, ...]
    transport: tuple[F, ...]
    identity: str = SYNTHETIC

    def __post_init__(self):
        object.__setattr__(self,"periods",tuple(self.periods))
        for key in ("release","production","transport"):
            object.__setattr__(self,key,tuple(rational(v) for v in getattr(self,key)))
        if not self.name or not self.periods or any(type(t) is not int or t < 1 for t in self.periods):
            raise ValueError("profile identity/periods missing")
        if any(b != a+1 for a,b in zip(self.periods,self.periods[1:])):
            raise ValueError("consecutive post periods required")
        for factors in (self.release, self.production, self.transport):
            if len(factors) != len(self.periods) or any(not 0 <= rational(v) <= 1 for v in factors):
                raise ValueError("profile dimension/factors")
        if any(a > b for a,b in zip(self.release, self.release[1:])):
            raise ValueError("L1 is cumulative nondecreasing release")
