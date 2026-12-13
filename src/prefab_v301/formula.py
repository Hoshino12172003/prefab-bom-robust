"""The adopted V3.0.1 backlog day convention."""

BD_FORMULA_VERSION = "V301_BD_EOD_INCLUSIVE_DUE_V1"
BD_CLOCK = "sum end-of-day balance over each due day through H-1 inclusive"


def backlog_at_close(day: int, due: int, unfilled: int) -> int:
    """Count one vehicle-day per outstanding unit at a chargeable close."""
    return unfilled if day >= due else 0


def backlog_days_for_unit(delivery_day: int | None, due: int, horizon: int) -> int:
    """Count chargeable closes prior to delivery, or through the last close."""
    return max(0, (horizon if delivery_day is None else delivery_day) - due)
