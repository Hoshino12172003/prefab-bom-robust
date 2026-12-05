"""B1-P1 independent finite-scenario prototype; importing it creates no solver."""
from .schema import validate_instance
from .direct import build_direct

__all__ = ['validate_instance', 'build_direct']
