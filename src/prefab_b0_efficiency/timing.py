"""Targeted timers, never a global Python profile callback."""
from contextlib import contextmanager
from functools import wraps
from time import perf_counter
from unittest.mock import patch


class Timers:
    def __init__(self, cap=30):
        self.cap, self.calls, self.task, self.records = cap, 0, "SETUP", []

    def wrap(self, function, category, *, optimize=False):
        @wraps(function)
        def measured(*args, **kwargs):
            if optimize:
                if self.calls >= self.cap:
                    raise RuntimeError("supplemental optimize cap reached")
                self.calls += 1
            begin = perf_counter()
            try:
                return function(*args, **kwargs)
            finally:
                self.records.append(dict(task=self.task, phase=category, seconds=perf_counter()-begin))
        return measured

    @contextmanager
    def installed(self):
        from contextlib import ExitStack
        from prefab_b0_mechanism.execution import runner, controller, storage
        with ExitStack() as stack:
            for module, name, category in ((runner,"compile_model","integer_mapping"),
                    (controller,"translate","SDK_translation"),(controller,"check_primal","exact_matrix"),
                    (controller,"certify_witness","physical_cost_service"),(controller,"certify_optimum","optimality"),
                    (runner,"digest","archive_hash"),(runner,"atomic_json","atomic_metadata_write")):
                stack.enter_context(patch.object(module,name,self.wrap(getattr(module,name),category)))
            for name, category in (("snapshot","witness_extraction"),("export_model","model_export")):
                if hasattr(runner.ScopedSession,name):
                    stack.enter_context(patch.object(runner.ScopedSession,name,self.wrap(getattr(runner.ScopedSession,name),category)))
            stack.enter_context(patch.object(runner.ScopedSession,"solve",self.wrap(runner.ScopedSession.solve,"native_optimize_wall",optimize=True)))
            yield
