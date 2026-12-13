"""V3.0.1 Phase 2 BTO and adopted BD regressions. No solver imports."""
from dataclasses import replace

import pytest

from prefab_v301 import InputError, compile_instance, load_candidate
from prefab_v301.adapter import FinishedState
from prefab_v301.direct_preflight import mathematical_body
from prefab_v301.formula import backlog_at_close, backlog_days_for_unit
from prefab_v301.verification import replay, validate_instance


@pytest.fixture(scope="module")
def base():
    return compile_instance(load_candidate("B"), "BASE", "OPEN")


def response(inst, starts, deliveries, modules):
    return replay(inst, "POST", starts, deliveries, scenario="NR", protection=modules)


def two_a_orders(base, *, pooled):
    """Two distinct order ledgers for the same configuration, with optional explicit pooling."""
    a = base.orders["ORDER_A"]
    b = base.orders["ORDER_B"]
    shipment = a.shipment if pooled else ("O", "P_A_SECOND")
    second = replace(a, id=b.id, assembly=b.assembly, members=b.members, quantity=1,
                     release=1, due=4, shipment=shipment)
    producer = replace(base.activities[a.assembly], id=b.assembly, order_id=b.id,
                       outputs=((shipment, 1),))
    states = base.states - {b.shipment} | {shipment}
    finished = {a.shipment: FinishedState(a.product_config, None if pooled else a.id)}
    if not pooled:
        finished[shipment] = FinishedState(a.product_config, second.id)
    return replace(base, states=states, state_caps={s: 24 for s in states},
                   opening_lots=tuple(lot for lot in base.opening_lots if lot.state in states),
                   orders={a.id: replace(a, quantity=1), b.id: second},
                   activities={**base.activities, b.assembly: producer}, finished_states=finished)


def test_A_only_B_assembly_cannot_deliver_A(base):
    # B's material did not produce any stock of A's configuration.
    with pytest.raises(InputError, match="negative BTO stock"):
        response(base, {(0, "ASSEMBLE_B"): 1}, {(0, "ORDER_A"): 1}, {("O", "M_B"): 1})


def test_A_original_cross_configuration_alias_rejected_even_in_standalone_replay(base):
    a, b = base.orders["ORDER_A"], base.orders["ORDER_B"]
    corrupt = replace(base, orders={**base.orders, a.id: replace(a, shipment=b.shipment)},
                      activities={**base.activities, a.assembly: replace(base.activities[a.assembly],
                                                                         outputs=((b.shipment, 1),))},
                      finished_states={b.shipment: FinishedState(b.product_config, None)})
    with pytest.raises(InputError, match="ownership or configuration"):
        validate_instance(corrupt)
    with pytest.raises(InputError, match="ownership or configuration"):
        response(corrupt, {(0, b.assembly): 1}, {(0, a.id): 1}, {("O", "M_B"): 1})


def test_B_one_pooled_vehicle_cannot_be_allocated_twice(base):
    compatible = two_a_orders(base, pooled=True)
    validate_instance(compatible)
    # Both orders may draw the pool after release, but share one inventory balance.
    with pytest.raises(InputError, match="negative BTO stock"):
        response(compatible, {(1, "ASSEMBLE_A"): 1},
                 {(1, "ORDER_A"): 1, (1, "ORDER_B"): 1}, {("O", "M_A"): 1})


def test_C_each_configuration_draws_its_own_qualified_stock(base):
    trace = response(base, {(0, "ASSEMBLE_A"): 1, (0, "ASSEMBLE_B"): 1},
                     {(0, "ORDER_A"): 1, (0, "ORDER_B"): 1}, {("O", "M_A"): 1, ("O", "M_B"): 1})
    assert trace.on_time == 2
    assert not {("O", "P_A"), ("O", "P_B")} & trace.terminal.keys()


def test_D_two_completed_units_in_compatible_pool_can_go_to_two_orders(base):
    compatible = two_a_orders(base, pooled=True)
    validate_instance(compatible)
    trace = response(compatible, {(0, "ASSEMBLE_A"): 2},
                     {(1, "ORDER_A"): 1, (3, "ORDER_B"): 1}, {("O", "M_A"): 2})
    assert (trace.on_time, trace.backlog_vehicle_days, trace.terminal_unfilled) == (2, 0, 0)
    assert ("O", "P_A") not in trace.terminal
    body = mathematical_body(compatible)
    assert len(body["pooled_finished_configurations"]) == 1
    assert body["orders"][0][4] == body["orders"][1][4]
    assert body["orders"][0][3] != body["orders"][1][3]


def test_E_same_configuration_different_dates_keeps_dedicated_states_by_default(base):
    dedicated = two_a_orders(base, pooled=False)
    validate_instance(dedicated)
    trace = response(dedicated, {(0, "ASSEMBLE_A"): 1, (1, "ASSEMBLE_B"): 1},
                     {(3, "ORDER_A"): 1, (3, "ORDER_B"): 1}, {("O", "M_A"): 2})
    assert (trace.on_time, trace.backlog_vehicle_days) == (1, 1)
    with pytest.raises(InputError, match="negative BTO stock"):
        response(dedicated, {(0, "ASSEMBLE_A"): 2},
                 {(3, "ORDER_A"): 1, (3, "ORDER_B"): 1}, {("O", "M_A"): 2})


def test_E_compatible_pooled_orders_keep_release_and_deadline_identity(base):
    compatible = two_a_orders(base, pooled=True)
    with pytest.raises(InputError, match="illegal delivery day"):
        response(compatible, {(0, "ASSEMBLE_A"): 1}, {(0, "ORDER_B"): 1}, {("O", "M_A"): 1})


def test_F_assembly_consumption_and_delivery_quantity_must_balance(base):
    with pytest.raises(InputError, match="insufficient stock"):
        response(base, {(0, "ASSEMBLE_A"): 2}, {(0, "ORDER_A"): 2}, {("O", "M_A"): 1})
    with pytest.raises(InputError, match="negative BTO stock"):
        response(base, {(0, "ASSEMBLE_A"): 1}, {(0, "ORDER_A"): 2}, {("O", "M_A"): 1})


def test_F_wrong_bom_cannot_create_a_qualified_vehicle(base):
    assembly = base.activities["ASSEMBLE_A"]
    bad = replace(base, activities={**base.activities, assembly.id: replace(assembly, inputs=assembly.inputs[:1])})
    with pytest.raises(InputError, match="direct BOM"):
        validate_instance(bad)


@pytest.mark.parametrize(("delivered", "expected"), [(2, 0), (3, 1), (4, 2), (None, 3)])
def test_bd_manual_close_schedule(delivered, expected):
    # Independent manual sequence for due day 2 and observation boundary 5.
    close = {2: (0, 0, 0), 3: (1, 0, 0), 4: (1, 1, 0), None: (1, 1, 1)}[delivered]
    assert sum(close) == expected
    assert sum(backlog_at_close(t, 2, u) for t, u in enumerate(close, 2)) == expected
    assert backlog_days_for_unit(delivered, 2, 5) == expected
