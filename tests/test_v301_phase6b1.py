"""No dispatch. Only temporary files and unsolved native matrices."""
from tempfile import TemporaryDirectory
from pathlib import Path
import json

import pytest
from prefab_v301.adapter import InputError
from prefab_v301_v2.certify import certify_fixed
from prefab_v301_v2.technical_run import (gp,charge,check_parent,expected_fixed,finish,
    fixed_model,semantic_hash,PROTOCOL,periodic,cases,OUT,digest)


def test_fake():
    with pytest.raises(InputError,match='native only'):
        finish({'status':2},None,None,None,None,None,None)


def test_parent():
    r={'task':['normal','L1'],'ticks':2}
    sha=semantic_hash(r)
    with pytest.raises(InputError):
        check_parent('L2',dict(record=r,sha=sha),'wrong')
    with pytest.raises(InputError):
        check_parent('NR',dict(record=r,sha=sha),sha)
    with pytest.raises(InputError):
        check_parent('L3',None,None)


def test_policy():
    data=list(cases(periodic.build()[1]))[0][1]
    with gp.Env(params={'OutputFlag':0}) as env:
        d=fixed_model(data,env,{},'NR')
        r={'locks':[2,0],'prep':[((-1,'wrong'),1)]}
        with pytest.raises(InputError,match='fixed parent'):
            certify_fixed(d,dict(record=r,sha=semantic_hash(r)),'NR',data)
        d.model.dispose()


def test_fixed_answer():
    item=json.loads(PROTOCOL.read_text())['items'][2]
    expected_fixed(item,'STOP','1')
    with pytest.raises(InputError):
        expected_fixed(item,'STOP','2')
    with pytest.raises(InputError):
        expected_fixed(item,'NR','1')


def test_crash():
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        order=['a','b']
        with pytest.raises(RuntimeError):
            charge(p,order,1,'a',{})
            raise RuntimeError('after debit')
        with pytest.raises(FileExistsError):
            charge(p,order,1,'a',{})
        with pytest.raises(FileNotFoundError):
            charge(p,order,2,'b',{})
        with pytest.raises(InputError):
            charge(p,order,46,'a',{})
        with pytest.raises(InputError):
            charge(p,order,1,'b',{})


def test_settings():
    spec=json.loads(PROTOCOL.read_text())
    assert not spec['execution_authorized']
    for line in (OUT/'SHA256SUMS.txt').read_text().splitlines():
        assert digest(OUT.parents[1]/line[66:])==line[:64]
    with gp.Env(empty=True) as env:
        env.setParam('LogToConsole',0)
        for k,v in spec['params'].items():
            env.setParam(k,v)
        env.start()
        with gp.Model(env=env) as m:
            assert type(m) is gp.Model
            assert all(m.getParamInfo(k)[2]==v for k,v in spec['params'].items())
