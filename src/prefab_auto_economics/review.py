"""Offline crosscheck against user-supplied files. No remote access or solve."""
import csv
import json
import sys
from hashlib import sha256
from pathlib import Path
from fractions import Fraction as F

from openpyxl import load_workbook
from prefab_v301_v2.design import OUT, prepare
from prefab_v301_v2.model import ROOT, inputs, periodic, replay
from .prices import jit, automotive, ticks, rates

DEST=ROOT/'docs/v301_phase6a6b'


def near(actual,expected):
    assert abs(F(str(actual))-expected)<F(1,10**10),(actual,expected)


def review(folder):
    files=sorted(folder.glob('Phase6A6*'))
    md,js,xl=[next(p for p in files if p.suffix==ext) for ext in ('.md','.json','.xlsx')]
    description=md.read_text(encoding='utf-8-sig')
    data=json.loads(js.read_text(encoding='utf-8-sig'))
    assert data['base_sha']=='63a8040b3517cab736413d9a8642ab03ae57ec57'
    assert not data['execution_authorized'] and not data['enterprise_calibrated']
    w=load_workbook(xl,data_only=True)
    assert len(w.worksheets)==7
    links=[w['证据'][f'E{j}'].hyperlink.target for j in range(6,32)]
    assert links==data['source_keys']
    with (ROOT/'docs/v301_casea_replay/parameters.csv').open(encoding='utf-8-sig') as f:
        fields=list(csv.DictReader(f))
    assert [r['field'] for r in fields]==[w['字段'][f'B{j}'].value for j in range(6,23)]
    assert all(r['企业值']=='NULL' for r in fields)
    freight=data['freight']
    assert freight==dict(rate_USD_mile=2.46,miles_each=439,assumed_units_per_truck=[30,24],surcharge=0)
    assert data['hold_total_annual_scenarios']==[.0737,.1,.2,.3]
    assert data['pipeline_annual_scenarios']==[0,.0737,.126]
    for col,n in zip('CD',[30,24]):
        assert [w['运费'][col+str(j)].value for j in range(6,10)]==[439,2.46,n,0]
        near(w['运费'][col+'10'].value,F(439*246,100*n))
    with (OUT/'resources.csv').open() as f:
        resources=list(csv.DictReader(f))
    assert len(resources)==len(data['resources'])==32
    assert len(data['cases'])==2
    b=periodic.build()[1]
    rows=[]
    for j,c in enumerate(data['cases']):
        name=c['name']
        assert name==('LFP75','NMC94')[j]
        col='CD'[j]
        materials,bought,manufacturing,integration,total,assembly=[
            w['成本'][col+str(t)].value for t in range(6,12)]
        assert materials+bought+manufacturing+integration==total and w['成本'][col+'14'].value==0
        assert '|对OEM总价|7164|9052|' in description and '|其中模组及包装配|96|112|' in description
        for scope,amount in [('assembly',assembly),('integrated',assembly+integration)]:
            base=total-amount
            # USD per truck, divided by load before normalization.
            inbound=F(35998,1000)
            outbound=F(449975,10000)
            unit=(total+inbound+outbound)/base
            assert unit==jit(name,scope)
            assert rates(name,scope)==(F(1,20),inbound/(20*base),F(amount,base),outbound/base)
            near(w['成本'][col+('17' if scope=='assembly' else '18')].value,F(amount,base))
            if scope=='assembly':
                prepaid=51*(unit+F(737*20,10000*365))
                for k,v in zip(('kit_usd_proxy','buy_each','inbound_each','make_pack','outbound_pack',
                                'unit_jit','B51','B51_upstream_prepay','assembly_plus_integration_ratio'),
                               (base,*rates(name,scope),unit,51*unit,prepaid,F(amount+integration,base-integration))):
                    near(c[k],v)
                for t,v in zip((8,10,11,12,16,18,19),(*rates(name,scope),unit,51*unit,prepaid)):
                    near(w['换算']['DE'[j]+str(t)].value,v)
                assert f'{float(unit*51):.6f}' in description
            for idx,(row,ref) in enumerate(zip(resources,data['resources']),6):
                limits=tuple(int(row[k]) for k in ('buy','inbound','make','ship'))
                n=int(row['packs'])
                assert n==min(limits[0]//20,limits[1]//20,*limits[2:])==ref['historical_path_packs']
                assert row['case']==ref['case']
                assert tuple(v.value for v in w['资源'][idx][1:7])==(row['case'],*limits,n)
                if scope=='assembly':
                    near(ref['budgets_by_case'][j],unit*n)
                    near(w['资源']['IJ'[j]+str(idx)].value,unit*n)
                d=automotive(inputs(b,limits=limits),name,scope,F(1,10),unit*n)
                i=d.inst
                p=replay(i,'PRE',prepare(i,n),{})
                assert p.terminal.get(('zp7','BEV'),0)==n and p.prep_cost==unit*n
                rows.append([name,scope,base,row['case'],n,str(unit),str(unit*n/2),str(unit*n),
                             float(unit*n),ticks(i),*[min(n,int(v/unit)) for v in (F('37.6125'),F('75.225'))]])
    with (DEST/'paths.csv').open('w',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow('chemistry scope proxy_USD resource packs unit half full display_full scale path_low path_high'.split())
        out.writerows(rows)
    (DEST/'sources.json').write_text(json.dumps(dict(files={p.name:sha256(p.read_bytes()).hexdigest()
        for p in (md,js,xl)},sources=links,execution_authorized=False),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(len(rows),'reference paths checked')


if __name__=='__main__':
    review(Path(sys.argv[1]))
