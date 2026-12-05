"""Direct MILP translation and gated execution; importing creates no SDK state."""
from .mapping import compile_model, check_primal, exact_value, bounded_policy_box
from .runtime import execute_authorized, run_with_session, GurobiSession

VERSION = "b0-direct-backend-0.1"
