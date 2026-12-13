"""Run from repository root with src on PYTHONPATH. No imputed releases."""
import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
from pyxlsb import open_workbook
from prefab_v301.adapter import load_candidate, compile_instance

out = Path(__file__).parent
cand = load_candidate('A')
d = cand.data
path = Path('../2020_dataset_OfAutomotiveProductionNetwork.xlsb')
assert hashlib.sha256(path.read_bytes()).hexdigest() == d['sources_sha256'][path.as_posix()]
with open_workbook(str(path)) as book:
    for key, table in d['raw_source'].items():
        with book.get_sheet(key) as sheet:
            rows = sheet.rows()
            assert [c.v for c in next(rows)] == table['columns'][1:], key
            for idx, (actual, ref) in enumerate(zip(rows, table['rows'], strict=True), 2):
                assert [idx]+[c.v for c in actual] == ref, (key,idx)
raw = {k:v['rows'] for k,v in d['raw_source'].items()}
bom = defaultdict(Counter)
for _,parent,part,q in raw['BOM']:
    if parent != part:
        bom[parent][part] += q
need = defaultdict(Counter)
vin = {}
for _,node,order,q,t in raw['demands']:
    assert order not in vin and q == 1 and node == 'zp8'
    vin[order] = t
    need[t].update(bom[order])
i = compile_instance(cand,'BASE','zero')
assert len(vin)==sum(o.quantity for o in i.orders.values())==28000
assert len(i.orders)==1286 and d['original_order_release']['value'] is None
seen = set()
for o in i.orders.values():
    assert o.quantity == len(o.members)
    recipe = Counter({s[1]:q for s,q in i.activities[o.assembly].inputs})
    for v in o.members:
        assert v not in seen and vin[v]==o.due+61 and recipe==bom[v]
        seen.add(v)
assert seen==vin.keys()
lead = {(u,v):l for _,u,v,l,_ in raw['arcs']}
sup = defaultdict(Counter)
for _,n,p,q,_,_,t in raw['initial_inventories']:
    assert t == 60
    sup[60][n,p]+=q
for _,u,v,p,t,q in raw['initial_flows']:
    sup[t+lead[u,v]][v,p]+=q
assert len(sup) and min(sup)==60
with (out/'materials.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['source_day','component','due_units','opening_zp7_day60','historical_receipts_zp7','cumulative_min_new_receipts_for_all_on_time'])
    parts=sorted(set().union(*need.values()))
    cumulative=Counter()
    for t in sorted(need):
        for p in parts:
            opening=sup[60]['zp7',p]
            arrivals=sup[t]['zp7',p]
            cumulative[p]+=need[t][p]-arrivals
            w.writerow([t,p,need[t][p],opening,arrivals,max(0,cumulative[p]-opening)])
print('verified',len(raw),len(vin),len(parts),len(seen),sum(n['BEV'] for n in need.values()))
# Earliest physical availability under nominal published arc capacities.
# All components of each kit are consumed at the same processing start.
caps = {(u+'->'+v,t):q for _,u,v,t,q in raw['capacity_at_arc']}
prod, depot, oem = 'battery-supplier_prod','battery-supplier_inv','zp7'
assert lead[prod,depot]==lead[depot,oem]==1 and lead['battery-supplier_trans',prod]==20
assert sorted(bom['BEV'].values())==[4,6,10]
assert max(need)-min(need)<20
assert sup[61][depot,'BEV']==159
assert all(i.post_nominal_caps[r][t-61]==cap for (r,t),cap in caps.items())
def bound(name, capacity):
    stock = sup[60].copy()
    due = made = sent = 0
    for t in sorted(need):
        stock.update(sup[t])
        stock[depot,'BEV']+=made
        stock[oem,'BEV']+=sent
        kits = min(stock[prod,p]//q for p,q in bom['BEV'].items())
        made = min(kits,capacity[prod+'->'+depot,t])
        for p,q in bom['BEV'].items():
            stock[prod,p]-=made*q
        sent = min(stock[depot,'BEV'],capacity[depot+'->'+oem,t])
        stock[depot,'BEV']-=sent
        due+=need[t]['BEV']
        available=stock[oem,'BEV']
        yield name,t,need[t]['BEV'],due,kits,made,sent,available,max(0,due-available)

def save_bounds(file, panels):
    with (out/file).open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['panel','day','due','cum_due','kits_before_make','make_start','ship_start','cum_oem_supply_ceiling','cum_due_shortfall_floor'])
        for name,cap in panels.items():
            rows=list(bound(name,cap))
            w.writerows(rows)
            peak=max(r[-1] for r in rows)
            print(name,peak,[r[1] for r in rows if r[-1]==peak],sum(r[-1] for r in rows),rows[-1][-1])
save_bounds('source_bound.csv',{'SOURCE_NOMINAL':caps})

