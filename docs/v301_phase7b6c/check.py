"""No solver. Run from repo root with python -B docs/v301_phase7b6c/check.py."""
import csv
import sys
from fractions import Fraction
from itertools import product
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "src/prefab_v301"))
from bom_cuts import separate, ceil

if not __debug__:
    raise RuntimeError("Assertions required")

# t=3, due=0 and 3, one car each. Test a single resource prefix.
def cut(h, joint, z, b, gap=2):
    groups = {(0, ceil(2, h)): 1, (3, ceil(1, h)): 1}
    return separate(("w", 3, "r", h), 2, ceil(gap, h), (), groups, z, b, {}, joint)

assert all(cut(h, False, 1, 3) is None for h in (1, 2))
row = cut(1, True, 1, 3)
assert row and row.violation(1, 3, {}) > 0
# Independent box enumeration, including 0,1,2 missing vehicles.
checked = 0
for gap, z, b in product(range(1, 4), range(3), range(6)):
    feasible = any(2*i+j >= gap and i+j <= 2-z and 4*i+j <= b
                   for i, j in product(range(2), repeat=2))
    if feasible:
        assert not any(cut(h, joint, z, b, gap)
                       for h, joint in product((1, 2), (False, True)))
    if (gap, z, b) == (2, 1, 3):
        assert not feasible
    checked += 1
print("prefix cases", checked, "strict separator", row)

with (root / "docs/v301_phase7b6/results.csv").open(encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len({(r["panel"], r["method"]) for r in rows}) == 32
assert sum(r["status"] == "CERTIFIED" for r in rows) == 29
for panel in sorted({r["panel"] for r in rows}):
    arms = {r["method"]: r for r in rows if r["panel"] == panel}
    if any(r["status"] != "CERTIFIED" for r in arms.values()):
        assert panel == "C-L-01-R32" and all(r["status"] == "MEM_LIMIT" for r in arms.values())
        continue
    assert len({tuple(Fraction(r[k]) for k in ("OTD", "BD", "cost")) for r in arms.values()}) == 1
    for arm in ("D", "no_reuse", "no_bounds", "no_rank"):
        if arm not in arms or arms[arm]["resumed"] == "True":
            continue
        a, ref = arms["adaptive"], arms[arm]
        saving = 1 - Fraction(a["wall_s"])/Fraction(ref["wall_s"])
        print(panel, arm, ref["calls"], "->", a["calls"], f"{float(saving):.2%}")
