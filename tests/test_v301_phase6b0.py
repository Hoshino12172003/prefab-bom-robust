import json
from hashlib import sha256
import pytest
from prefab_v301.adapter import InputError
from prefab_v301.direct_check import witness, vector
from prefab_v301_v2.model import gp, mixed, KIT, RAW, V2, PANELS, inputs
from prefab_v301_v2.design import periodic, cases, prepare, OUT
from prefab_v301_v2.certify import recover, fixed_model, reserve, optimal


@pytest.fixture(scope='module')
def data():
    return periodic.build()[1]


def test_panels(data):
    for panel,names in PANELS.items():
        i=inputs(data,panel=panel).inst
        assert tuple(i.scenarios)==names
        assert all(i.scenarios[w]==data.scenarios[w] for w in names)
    assert len(data.plan)==385 and data.plan_mode=='UPPER'


def test_fragments():
    s={('zp7','BEV'):1}
    for j,(sku,n) in enumerate(KIT.items()):
        s[RAW[j%2],sku]=n
    assert not mixed(s)
    for node in RAW:
        for sku,n in KIT.items():
            s[node,sku]=n
    assert mixed(s)
    s.pop(('zp7','BEV'))
    assert not mixed(s)


@pytest.mark.parametrize('idx',range(10))
def test_matrix(data,idx):
    label,d,target=list(cases(data))[idx]
    i=d.inst
    item=json.loads((OUT/'technical.json').read_text())['items'][idx]
    assert d.identity()==item['input']
    o=next(iter(i.orders.values()))
    ship='battery-supplier_inv::zp7::BEV'
    with gp.Env(params={'OutputFlag':0}) as env:
        m=V2(d,env)
        assert m.model.SolCount==0
        with pytest.raises(InputError):
            optimal(m)
        if not target:
            with pytest.raises(InputError):
                fixed_model(d,env,{},'NR')
            m.model.dispose()
            return
        prep=prepare(i,1) if target[2] else {}
        if label=='strict':
            for sku,q in KIT.items():
                prep[-1,'BUY@battery-supplier_trans:'+sku]=q
        resp={}
        for w in i.scenarios:
            late=w=='STOP' and not prep
            days={1:1,3:1} if late else {1:2}
            x={(t,o.assembly):q for t,q in days.items()}
            if not prep:
                x[2 if late else 0,ship]=1
            resp[w]=(x,{(t,o.id):q for t,q in days.items()})
        s,obj,_=witness(d,prep,resp)
        assert obj==target
        if label=='strict':
            s['present',0]=s['present',3]=1
        vals=vector(m,s)
        for j in range(3):
            if j:
                m._advance(obj[j-1])  # structural test only
            assert recover(m,vals)['value']==str(target[j])
        with pytest.raises(InputError):
            recover(m,[0]*len(vals))
        m.model.dispose()
        f=fixed_model(d,env,prep,'NR')
        assert all(v.LB==v.UB==prep.get(k[2:],0) for k,v in f.v.items() if k[:2]==('x','PRE'))
        f.model.dispose()


def test_closed():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as folder:
        check_gate(Path(folder))


def check_gate(tmp_path):
    p=OUT/'technical.json'
    with pytest.raises(InputError):
        reserve(tmp_path,p,sha256(p.read_bytes()).hexdigest(),('normal','L1'))
    assert not list(tmp_path.iterdir())

    from prefab_v301_v2.certify import persist, finish, semantic_hash
    mock=tmp_path/'mock.json'
    spec=json.loads(p.read_text())
    spec['execution_authorized']=True
    persist(mock,spec)
    key=sha256(mock.read_bytes()).hexdigest()
    path=reserve(tmp_path,mock,key,('normal','L1'))
    with pytest.raises(FileExistsError):
        reserve(tmp_path,mock,key,('normal','L1'))
    with pytest.raises(FileNotFoundError):
        reserve(tmp_path,mock,key,('normal','L2'))
    r=dict(task=['normal','L1'],mock=True,parent=None)
    finish(path,dict(record=r,sha=semantic_hash(r)))
    assert reserve(tmp_path,mock,key,('normal','L2')).name=='2'


def test_full_calendar(data):
    from prefab_v301_casea.model import redundant_assembly
    from fractions import Fraction
    from generate import events
    assert len(redundant_assembly(data))==3858
    members=[v for o in data.orders.values() for v in o.members]
    assert len(members)==len(set(members))==84000
    for o in data.orders.values():
        assert o.release==0 and len(o.members)==o.quantity and 0<=o.due<42
        assert data.activities[o.assembly].inputs==o.required_inputs
    for s in data.scenarios.values():
        assert len(s.events)<=1
        for r,cap in data.post_nominal_caps.items():
            assert len(cap)==65
            expected=list(cap)
            for name in s.events:
                event=events[name]
                if r==event['resource']:
                    for day,ratio in enumerate(event['availability_ratio_exact_by_day']):
                        expected[day]=int(cap[day]*Fraction(*ratio))
            assert tuple(expected)==s.post_caps[r]


def test_forbidden(data):
    d=inputs(data,'Raw-only')
    from prefab_v301.verification import replay
    with pytest.raises(InputError):
        replay(d.inst,'PRE',prepare(d.inst,1),{})
