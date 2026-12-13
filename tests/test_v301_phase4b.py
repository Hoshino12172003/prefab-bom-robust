"""G2 matrix clocks and execution controls, never optimize."""
from pathlib import Path
from tempfile import TemporaryDirectory
import pytest
import gurobipy as gp

from prefab_v301.adapter import InputError
from prefab_v301.direct_audit import reference
from scripts import v301_phase4b as run
from scripts.v301_phase4b_results import accept_g1


def test_archived_g1():
    assert len(accept_g1())==6


def test_reservations():
    m,calls=run.inputs()
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for n,c in [(1,m["calls"][0]),(2,calls[1]),(13,calls[0])]:
            with pytest.raises(InputError):
                run.reserve(folder,calls,n,dict(call=c["call_sha256"]))
        row=dict(call=calls[0]["call_sha256"])
        run.reserve(folder,calls,1,row)
        with pytest.raises(InputError):
            run.reserve(folder,calls,1,row)
        with pytest.raises(InputError):
            run.reserve(folder,calls,2,dict(call=calls[1]["call_sha256"],previous="bad"))


@pytest.mark.parametrize("idx",range(4))
def test_clocks_and_replay(idx):
    m,calls=run.inputs()
    row=run.frozen()["fixtures"][idx+2]
    f=row["full_input"]
    with gp.Env(params={"OutputFlag":0}) as env:
        d=run.Direct(run.fixture(row),env)
        run.configure(d.model,m["profile"])
        seq=run.Stages(d,calls[3*idx:3*idx+3],simulated=True)
        for key,var in d.v.items():
            if key[0]!="x" or key[-1]!="BUY_G":
                continue
            _,block,t,_=key
            slots=[k[2] for k,c in d.rows.items() if k[:2]==("day",block) and k[3]=="BUY"
                   and d.model.getCoeff(c,var)]
            assert slots==[t+int(idx>=2)]
            assert d.model.getCoeff(d.rows["flow",block,t+1,("U","G")],var)==-1
            assert d.model.getCoeff(d.rows["flow",block,t,("U","G")],var)==0
            assert d.model.getCoeff(d.rows["total",block,"BUY"],var)==1
            assert d.model.getCoeff(d.rows["budget",],var)==(16 if block=="PRE" else 0)
        v,levels=reference(d,row)
        for stage in range(3):
            ticks=int(levels[stage]*(16 if stage==2 else 1))
            rec=seq.accept(dict(status=2,values=v,incumbent=ticks,bound=ticks,gap=0))
            assert run.independent(f,rec)["levels"]==list(map(str,levels))
        d.model.dispose()


def test_zero_incumbent_requires_bound():
    m,calls=run.inputs()
    row=run.frozen()["fixtures"][2]
    with gp.Env(params={"OutputFlag":0}) as env:
        d=run.Direct(run.fixture(row),env)
        seq=run.Stages(d,calls[:3],simulated=True)
        v,_=reference(d,row)
        with pytest.raises(InputError,match="unclosed bound"):
            seq.accept(dict(status=2,values=v,incumbent=0,bound=1,gap=0))
        assert seq.stopped and not d.locks
        d.model.dispose()

