"""Given arithmetic witnesses only: no optimal-policy search or solver imports."""
import ast
import csv
import json
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
STAGES = ("C", "T", "O", "U", "WIP", "V")


def ledger(window, u, p, f):
    """Replay supplied protected flows on the source-period time convention."""
    for actions, lead in ((u, 20), (p, 1), (f, 1)):
        for start, amount in actions.items():
            if type(start) is not int or type(amount) is not int or amount < 0:
                raise ValueError("integer nonnegative quantities and fixed integer dates required")
            if not -window <= start < 0 or start + lead > 0:
                raise ValueError("outside preparation window or unfinished at revelation")
    stock = [0, 0, 0]
    exposure = dict.fromkeys(STAGES, 0)
    trajectory = {}
    for day in range(-window, 1):
        stock[0] += u.get(day - 20, 0) - p.get(day, 0)
        stock[1] += p.get(day - 1, 0) - f.get(day, 0)
        stock[2] += f.get(day - 1, 0)
        if min(stock) < 0:
            raise ValueError("material used before actual arrival or completion")
        pipeline = [sum(amount for start, amount in actions.items() if start <= day < start + lead)
                    for actions, lead in ((u, 20), (p, 1), (f, 1))]
        all_stock = dict(zip(STAGES, [*stock, *pipeline]))
        if sum(all_stock.values()) != sum(amount for start, amount in u.items() if start <= day):
            raise ValueError("material genealogy is not conserved")
        trajectory[day] = all_stock
        if day < 0:
            for stage in STAGES:
                exposure[stage] += all_stock[stage]
    if any(trajectory[0][key] for key in ("U", "WIP", "V")):
        raise ValueError("cross-boundary pipeline not permitted in B0")
    return dict(terminal=tuple(stock), exposure=exposure, trajectory=trajectory,
                quantities=(sum(u.values()), sum(p.values()), sum(f.values())),
                genealogy_time=sum(-start * amount for start, amount in u.items()))


def jit(window, c, t, o):
    u = {day: amount for day, amount in [(-20, c), (-21, t), (-22, o)] if amount}
    p = {day: amount for day, amount in [(-1, t), (-2, o)] if amount}
    f = {-1: o} if o else {}
    return ledger(window, u, p, f)


def compressed_exposure(result, events):
    return {key: sum(result["trajectory"][start][key] * (end - start)
                     for start, end in zip(events, events[1:])) for key in STAGES}


class TemporalMathTests(unittest.TestCase):
    def test_01_zero_window_has_only_zero_given_flow(self):
        self.assertEqual(jit(0, 0, 0, 0)["terminal"], (0, 0, 0))

    def test_02_component_path20(self):
        self.assertEqual(jit(20, 1, 0, 0)["terminal"], (1, 0, 0))
        with self.assertRaises(ValueError):
            jit(19, 1, 0, 0)

    def test_03_t1_path21(self):
        self.assertEqual(jit(21, 0, 1, 0)["terminal"], (0, 1, 0))
        with self.assertRaises(ValueError):
            jit(20, 0, 1, 0)

    def test_04_oem_path22(self):
        self.assertEqual(jit(22, 0, 0, 1)["terminal"], (0, 0, 1))
        with self.assertRaises(ValueError):
            jit(21, 0, 0, 1)

    def test_05_jit_all_three_site_exposures_zero(self):
        result = jit(22, 2, 3, 4)
        self.assertEqual(result["terminal"], (2, 3, 4))
        self.assertEqual([result["exposure"][s] for s in ("C", "T", "O")], [0, 0, 0])

    def test_06_all_quantity_identities(self):
        self.assertEqual(jit(22, 2, 3, 4)["quantities"], (9, 7, 4))

    def test_07_pipeline_exposures_not_zero(self):
        h = jit(22, 2, 3, 4)["exposure"]
        self.assertEqual([h[s] for s in ("U", "WIP", "V")], [180, 7, 4])

    def test_08_material_time_partition_identity(self):
        result = ledger(24, {-24: 1}, {-3: 1}, {-1: 1})
        self.assertEqual(sum(result["exposure"].values()), result["genealogy_time"])
        self.assertEqual(result["genealogy_time"], 24)

    def test_09_same_t1_endpoint_different_holding(self):
        late = jit(23, 0, 1, 0)
        early = ledger(23, {-23: 1}, {-3: 1}, {})
        self.assertEqual(late["terminal"], early["terminal"])
        self.assertEqual((late["exposure"]["T"], early["exposure"]["T"]), (0, 2))

    def test_10_same_oem_endpoint_different_transport_time(self):
        late = jit(24, 0, 0, 1)
        early = ledger(24, {-24: 1}, {-4: 1}, {-3: 1})
        self.assertEqual(late["terminal"], early["terminal"])
        self.assertEqual((late["exposure"]["O"], early["exposure"]["O"]), (0, 2))

    def test_11_external_opportunities_can_force_wait_without_min_dwell(self):
        result = ledger(24, {-24: 1}, {-3: 1}, {-1: 1})
        self.assertEqual([result["exposure"][s] for s in ("C", "T", "O")], [1, 1, 0])

    def test_12_wip_cannot_be_shipped_as_completed_stock(self):
        with self.assertRaises(ValueError):
            ledger(21, {-21: 1}, {-1: 1}, {-1: 1})

    def test_13_arrival_after_reveal_is_not_first_stage(self):
        with self.assertRaises(ValueError):
            ledger(20, {-19: 1}, {}, {})
        with self.assertRaises(ValueError):
            ledger(22, {-22: 1}, {-2: 1}, {0: 1})

    def test_14_event_grid_requires_real_time_widths(self):
        result = ledger(24, {-24: 1}, {-4: 1}, {-1: 1})
        events = [-24, -4, -3, -1, 0]
        self.assertEqual(compressed_exposure(result, events), result["exposure"])
        self.assertEqual(sum(result["trajectory"][e]["T"] for e in events[:-1]), 1)
        self.assertEqual(result["exposure"]["T"], 2)

    def test_15_missing_dispatch_event_breaks_compression(self):
        result = ledger(24, {-24: 1}, {-4: 1}, {-1: 1})
        self.assertNotEqual(compressed_exposure(result, [-24, -4, -3, 0]), result["exposure"])

    def test_16_coarse_grid_can_create_false_positive_wait(self):
        coarse_events = {-24, -4, -3, -1, 0}
        coarse = ledger(24, {-24: 1}, {-4: 1}, {-1: 1})
        exact = jit(24, 0, 0, 1)
        self.assertEqual(coarse["terminal"], exact["terminal"])
        self.assertEqual((coarse["exposure"]["T"], exact["exposure"]["T"]), (2, 0))
        self.assertFalse({-22, -2, -1, 0}.issubset(coarse_events))

    def test_17_source_calendar_not_subject_to_universal22_plateau(self):
        # Hypothetical sole supply opportunity, not a proposed empirical parameter.
        self.assertEqual(ledger(24, {-24: 1}, {-2: 1}, {-1: 1})["terminal"], (0, 0, 1))
        with self.assertRaises(ValueError):
            ledger(22, {-24: 1}, {-2: 1}, {-1: 1})

    def test_18_p0_jit_construction_unchanged_beyond22(self):
        values = [jit(w, 2, 3, 4) for w in (22, 23, 30)]
        self.assertTrue(all(r["terminal"] == values[0]["terminal"] and r["exposure"] == values[0]["exposure"] for r in values))

    def test_19_terminal_instant_not_an_extra_holding_period(self):
        result = jit(21, 0, 1, 0)
        self.assertEqual(result["trajectory"][0]["T"], 1)
        self.assertEqual(result["exposure"]["T"], 0)

    def test_20_bom_unit_and_kit_fee_conversion(self):
        h_i = [F(1, 10), F(1, 5), F(3, 10)]
        b_i = [10, 6, 4]
        h_kit = sum(b * h for b, h in zip(b_i, h_i))
        hc = ledger(24, {-24: 1}, {-3: 1}, {-1: 1})["exposure"]["C"]
        self.assertEqual(h_kit * hc, sum(h * b * hc for h, b in zip(h_i, b_i)))

    def test_21_fixed_lead_fee_components_are_collinear(self):
        n, p, f = jit(22, 2, 3, 4)["quantities"]
        # Distinct positive coefficient ledgers with identical aggregate costs.
        cost_a = 10*n + 1*(20*n) + 4*p + 1*p + 6*f + 1*f
        cost_b = 20*n + F(1, 2)*(20*n) + 3*p + 2*p + 5*f + 2*f
        self.assertEqual(cost_a, cost_b)

    def test_22_positive_holding_fee_changes_given_schedule_cost_only(self):
        early = ledger(23, {-23: 1}, {-3: 1}, {})
        late = jit(23, 0, 1, 0)
        self.assertEqual(3 * (early["exposure"]["T"] - late["exposure"]["T"]), 6)
        self.assertEqual(early["terminal"], late["terminal"])

    def test_23_archived_tie_is_not_a_new_optimal_set_calculation(self):
        path = ROOT / "docs/phase22_model_extension_design/archived_economic_tie_evidence.csv"
        with path.open(encoding="utf-8-sig", newline="") as stream:
            row = next(csv.DictReader(stream))
        self.assertEqual(row["Q"], "280")
        for name in ("witness_a", "witness_b"):
            c, t, o = ast.literal_eval(row[name])
            self.assertEqual(c + F(27, 19) * (t + o), F(row["cost"]))
        self.assertNotEqual(row["witness_a"], row["witness_b"])

    def test_24_no_gurobi_imported(self):
        self.assertFalse(any(m == "gurobipy" or m.startswith("gurobipy.") for m in sys.modules))


def witness_records():
    specifications = [
        ("P0_JIT_C2_T3_O4", 22, {-20: 2, -21: 3, -22: 4}, {-1: 3, -2: 4}, {-1: 4}),
        ("SAME_T_ENDPOINT_EARLY", 23, {-23: 1}, {-3: 1}, {}),
        ("SAME_T_ENDPOINT_JIT", 23, {-21: 1}, {-1: 1}, {}),
        ("SAME_O_ENDPOINT_EARLY", 24, {-24: 1}, {-4: 1}, {-3: 1}),
        ("SAME_O_ENDPOINT_JIT", 24, {-22: 1}, {-2: 1}, {-1: 1}),
        ("HYPOTHETICAL_OPPORTUNITIES_FORCE_WAIT", 24, {-24: 1}, {-3: 1}, {-1: 1}),
        ("ARTIFICIAL_COARSE_EVENT_WAIT", 24, {-24: 1}, {-4: 1}, {-1: 1})]
    records = []
    for key, window, u, p, f in specifications:
        result = ledger(window, u, p, f)
        records.append(dict(witness_id=key, classification="GIVEN_MATHEMATICAL_WITNESS_NOT_FORMAL_EXPERIMENT",
                            window=window, u=u, p=p, f=f, terminal=result["terminal"], exposure=result["exposure"],
                            quantities=result["quantities"], genealogy_time=result["genealogy_time"],
                            Oracle_Q="NOT_COMPUTED", optimality="NOT_CLAIMED", empirical_parameter="NOT_ASSIGNED"))
    return records


if __name__ == "__main__":
    unittest.main(verbosity=2)
