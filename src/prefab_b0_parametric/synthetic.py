"""Predeclared micro fixtures; all numbers are SYNTHETIC_VERIFICATION_ONLY."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from .schema import Preparation, Costs, Charge, Policy, Plan, Profile, STATES
from .verification import MicroRecourse


def exposure_costs(alpha=0,beta=0,**rates):
    kinds = {"C":"NODE_HOLDING","T":"NODE_HOLDING","O":"NODE_HOLDING","U":"TRANSIT_CAPITAL","WIP":"WIP_CAPITAL","V":"TRANSIT_CAPITAL"}
    return Costs(F(alpha),F(beta),tuple(Charge(s,F(rates.get(s,0)),kinds[s]) for s in STATES))


def profile(name="NR",horizon=3,layer=None):
    factors = [tuple(F(1,4) if layer == i else F(1) for _ in range(horizon)) for i in range(3)]
    return Profile(name,tuple(range(1,horizon+1)),*factors)


@dataclass(frozen=True)
class Fixture:
    id: str
    purpose: str
    spec: Preparation
    costs: Costs
    micro: MicroRecourse
    profiles: tuple[Profile, ...]
    expected_service: int
    expected_cost: F
    expected_policies: tuple[Policy, ...]
    mode: str = "P1"


def fixtures():
    base = Preparation(22,1,1,1,F(3),(10,6,4))
    costs = Costs(F(1),F(1))
    micro = MicroRecourse()
    nr = (profile(),)
    zero = (Policy(0,0,0),)
    rows = [
        Fixture("V01","no_buffer",replace(base,allowed=(False,False,False)),costs,micro,nr,0,F(0),zero),
        Fixture("V02","Cell_only",replace(base,window=20,budget=F(1),allowed=(True,False,False)),costs,micro,nr,1,F(1),(Policy(1,0,0),)),
        Fixture("V03","T1_only",replace(base,window=21,budget=F(2),allowed=(False,True,False)),costs,replace(micro,dues=(2,)),nr,1,F(2),(Policy(0,1,0),)),
        Fixture("V04","OEM_only",replace(base,allowed=(False,False,True)),costs,replace(micro,dues=(1,)),nr,1,F(3),(Policy(0,0,1),)),
        Fixture("V05","joint_robust_all_three_layers",base,costs,micro,(*nr,profile("L1",layer=0),profile("L2",layer=1),profile("L3",layer=2)),1,F(3),(Policy(0,0,1),)),
        Fixture("V06","BOM_component_shortage",replace(base,components=(10,5,4)),costs,micro,nr,0,F(0),zero),
        Fixture("V07","insufficient_production_time",replace(base,window=20,allowed=(False,True,False)),costs,micro,nr,0,F(0),zero),
        Fixture("V08","insufficient_transport_time",replace(base,window=21,allowed=(False,False,True)),costs,micro,nr,0,F(0),zero),
        Fixture("V09","insufficient_production_quota",replace(base,production=0,allowed=(False,True,False)),costs,micro,nr,0,F(0),zero),
        Fixture("V10","insufficient_transport_quota",replace(base,transport=0,allowed=(False,False,True)),costs,micro,nr,0,F(0),zero),
        Fixture("V11","L1_still_locks_prepared_components",replace(base,window=20,allowed=(True,False,False)),costs,micro,(profile("L1",layer=0),),0,F(0),zero),
        Fixture("V12","L2_integer_capacity_disruption",replace(base,allowed=(True,False,False)),costs,micro,(profile("L2",layer=1),),0,F(0),zero),
        Fixture("V13","L3_integer_transport_disruption",replace(base,allowed=(False,True,False)),costs,micro,(profile("L3",layer=2),),0,F(0),zero),
        Fixture("V15","equal_service_equal_cost_T1_OEM",replace(base,budget=F(1),allowed=(False,True,True)),Costs(F(0),F(0)),micro,nr,1,F(1),(Policy(0,0,1),Policy(0,1,0))),
        Fixture("V17","pipeline_charge_nonoverlap",replace(base,budget=F(5),allowed=(False,False,True)),exposure_costs(1,1,U=F(1,20),WIP=F(1,2),V=F(1,2)),micro,nr,1,F(5),(Policy(0,0,1),),"P2"),
        Fixture("V18","zero_budget_and_zero_preparation_capacity",replace(base,budget=F(0),production=0,transport=0),costs,micro,nr,0,F(0),zero),
        Fixture("V19","zero_preprocessing_does_not_remove_Cell_option",replace(base,budget=F(1),production=0,transport=0),costs,micro,nr,1,F(1),(Policy(1,0,0),)),
        Fixture("V20","QR_two_T1_P1",Preparation(22,2,2,0,F(2),(20,12,8),(False,True,False),production_rate=1),Costs(F(0),F(0)),replace(micro,dues=(3,3)),nr,2,F(2),(Policy(0,2,0),)),
        Fixture("V21","QR_two_T1_P2_budget_effect",Preparation(22,2,2,0,F(2),(20,12,8),(False,True,False),production_rate=1),exposure_costs(T=1),replace(micro,dues=(3,3)),nr,1,F(1),(Policy(0,1,0),),"P2"),
    ]
    return tuple(rows)


GIVEN_PLANS = {
    "V14": dict(purpose="legal_JIT_OEM",plan=Plan(((-22,1),),((-2,1),),((-1,1),)),
                policy=Policy(0,0,1),exposure=dict(C=0,T=0,O=0,U=20,WIP=1,V=1)),
    "V16": dict(purpose="nonzero_T1_exposure_given_early_plan",plan=Plan(((-22,1),),((-2,1),)),
                policy=Policy(0,1,0),exposure=dict(C=0,T=1,O=0,U=20,WIP=1,V=0)),
}
