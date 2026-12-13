"""Reproduce scoped adapter findings using synthetic in-memory inputs only."""
from dataclasses import replace

from prefab_v301 import InputError, compile_instance, load_candidate
from prefab_v301.adapter import verify_sources
from prefab_v301.verification import joint_objectives, replay, validate_instance

a,b=load_candidate("A"),load_candidate("B")
print("verified fixed source identities:",len(verify_sources(a)))
base=compile_instance(b,"BASE","OPEN")
assert len({o.shipment for o in base.orders.values()})==len(base.orders)
oa,ob=base.orders["ORDER_A"],base.orders["ORDER_B"]
collision=replace(
    base,
    orders={**base.orders,oa.id:replace(oa,shipment=ob.shipment)},
    activities={**base.activities,oa.assembly:replace(base.activities[oa.assembly],outputs=((ob.shipment,1),))},
)
validate_instance(collision)
t=replay(collision,"POST",{(0,ob.assembly):1},{(0,oa.id):1},scenario="NR",protection={("O","M_B"):1})
assert t.on_time==1
print("BTO-SHARED-STATE: validation accepts duplicated order shipment state; only B assembly credits an A delivery")

try:
    joint_objectives(base,{},{
        s:({(0,oa.assembly):1},{(0,oa.id):1}) for s in base.scenarios
    })
except InputError as exc:
    print("JOINT-REPLAY: rejects missing prepared material:",str(exc))
else:
    raise AssertionError("forged protection reached a joint response")

bad={**b.data,"decision_timing":{**b.data["decision_timing"],"resource_rule":"charge daily purchase on receipt"}}
try:
    compile_instance(replace(b,data=bad),"BASE","OPEN")
except InputError as exc:
    assert "unsupported resource timing" in str(exc)
    print("RECEIPT: intentionally unavailable in adapter:",str(exc))
else:
    raise AssertionError("unsupported receipt clock was silently accepted")
