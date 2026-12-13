"""Phase 5B pre-solve controls. No dispatch."""
import pytest
from prefab_v301.adapter import InputError
from prefab_v301.direct_check import vector
from scripts import v301_phase5b as b


def test_thresholds():
    result = b.verify()
    assert (result["checked"],result["strict"],result["peak_sets"])==(34596,6804,899)
    assert b.certificate(2,"OPEN")== (3,25,96)


def test_closed_and_limit():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        check_limit(b.Path(tmp))


def check_limit(tmp_path):
    for n in [0,2,61]:
        with pytest.raises(InputError):
            b.reserve(tmp_path,n,{})
    b.reserve(tmp_path,1,{})
    with pytest.raises(InputError):
        b.reserve(tmp_path,1,{})
    b.save(tmp_path/"closed.json",{})
    with pytest.raises(InputError):
        b.reserve(tmp_path,2,{})


def test_recovery_drift():
    data = b.restricted(1,"P3")
    data.inst.scenarios["A_OPEN"].post_caps["ASM_B"]=(0,0,6,6,6,6,6,6)
    with pytest.raises(InputError):
        b.embedding(data,1,"P3")


def test_replay_three_stages():
    data = b.restricted(4,"P1")
    with b.gp.Env(params={"OutputFlag":0}) as env:
        d = b.build(data,env)
        prep = {(-2,"BUY_G"):4,(-1,"SHIP_G"):4}
        paths = {p+"_OPEN":({(0,"MAKE_"+p):4,(1,"SHIP_"+p):4,(2,"ASSEMBLE_"+p):4},
                            {(2,"ORDER_"+p):4}) for p in "AB"}
        x,_,_ = b.witness(data,prep,paths)
        for j,val in enumerate((4,24,80)):
            snap = b.matrix(d)
            stats = dict(Status=2,SolCount=1,MIPGap=0,IntVio=0,BoundVio=0,ConstrVio=0,
                         X=vector(d,x),ObjVal=val,ObjBound=val,ObjBoundC=val)
            assert b.certify(d,snap,stats,j,4,"P1")["raw"]==val
            for bad in (dict(Status=9),dict(ObjBoundC=val+1),dict(X=[0]*len(x))):
                with pytest.raises(InputError):
                    b.certify(d,snap,dict(stats,**bad),j,4,"P1")
            if j<2:
                d._advance(val)
        d.model.dispose()
