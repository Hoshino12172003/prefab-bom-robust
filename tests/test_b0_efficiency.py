import pytest
from prefab_b0_efficiency.timing import Timers


def test_preserves_return():
    t=Timers(); assert t.wrap(lambda x:x+1,"test")(2)==3
    assert len(t.records)==1 and t.calls==0


def test_exception_propagates_and_is_timed():
    t=Timers()
    def fail(): raise ValueError("kept")
    with pytest.raises(ValueError,match="kept"): t.wrap(fail,"test")()
    assert len(t.records)==1


def test_cap_before_native_invocation():
    t=Timers(1); native=[]
    f=t.wrap(lambda:native.append(1),"native",optimize=True);f()
    with pytest.raises(RuntimeError,match="cap"): f()
    assert native==[1] and t.calls==1


def test_restores_frozen_functions():
    from prefab_b0_mechanism.execution import controller
    original=controller.check_primal
    with Timers().installed(): assert controller.check_primal is not original
    assert controller.check_primal is original


def test_false_authorization_before_sdk():
    from prefab_b0_mechanism.execution.runner import execute_authorized
    with Timers().installed(), pytest.raises(PermissionError):
        execute_authorized(None,None,None,None,{},None,None,None)


def test_native_failure_is_still_counted():
    t=Timers()
    def fail(): raise RuntimeError("native failure")
    with pytest.raises(RuntimeError):t.wrap(fail,"native",optimize=True)()
    assert t.calls==1
