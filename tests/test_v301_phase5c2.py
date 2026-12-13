"""Read-only archival and negative control checks."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from prefab_v301.adapter import InputError
from scripts import v301_phase5c2 as r
from scripts.v301_phase5c2_results import direct, simple, propagate


def test_approved_panel():
    rows = r.scope()
    assert len({(x["k"],x["policy"],x["budget_ticks"]) for x in rows})==320
    assert Counter(x["action"] for x in rows)==dict(EXACT_HISTORY=20,DIRECT=66,
            NESTED_CERTIFICATE=194,ONLY_ZERO=20,PROVED_INFEASIBLE=20)
    assert set(r.EXTRA)<={x["id"] for x in rows if x["action"]=="DIRECT"}


def test_limit():
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for n in [0,2,199]:
            with pytest.raises(InputError):
                r.reserve(folder,n,{})
        r.reserve(folder,1,{})
        with pytest.raises(InputError):
            r.reserve(folder,1,{})


def test_archive_and_transfer():
    rows = {x["id"]:x for x in r.scope()}
    with r.gp.Env(params={"OutputFlag":0}) as env:
        parents = direct(env,r.old,rows,[])
        assert len(parents)==20
        for row in rows.values():
            if row["action"] in ("PROVED_INFEASIBLE","ONLY_ZERO"):
                simple(env,row)
            if row.get("parent") in parents:
                parent = parents[row["parent"]]
                assert propagate(env,row,parent)["objective_match"]
        for change in (dict(k=2),dict(policy="OPEN"),dict(budget_ticks=129),dict(budget_ticks=20)):
            with pytest.raises(InputError):
                propagate(env,dict(rows["K1-P1-B112"],**change),parents["K1-P1-B128"])
