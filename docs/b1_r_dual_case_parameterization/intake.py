"""Read original XLSB only; preserve every raw row and all inherited P0 families."""
import csv,gzip,hashlib,json,sys
from collections import Counter,defaultdict
from pathlib import Path
from pyxlsb import open_workbook
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
ORIGINAL=Path('D:/chatgpt/供给侧BOM/prefab-bom-robust')
SOURCE=ORIGINAL.parent/'2020_dataset_OfAutomotiveProductionNetwork.xlsb'
EXPECTED='1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e'
URL='https://data.mendeley.com/datasets/pr3sdy5vp3/1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(name,obj):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def table(name,rr):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def main():
    assert sha(SOURCE)==EXPECTED
    data={};headers={};inventory=[]
    with open_workbook(str(SOURCE)) as b:
        for sn in b.sheets:
            with b.get_sheet(sn) as s:
                it=iter(s.rows(sparse=True));headers[sn]=[c.v for c in next(it)]
                data[sn]=[[c.v for c in r] for r in it]
            inventory.append(dict(sheet=sn,rows=len(data[sn]),fields=json.dumps(headers[sn]),
              source_file=str(SOURCE),source_sha256=EXPECTED,version='1 / 2020-05-09',license='CC BY 4.0',
              source_nature='REAL_BUSINESS_BASED_SIMULATION_COMPLETED; Q21 Section4.7/Table8',
              URL=URL,unit='day for periods/leads; item for quantities; capacity units depend on operation; volume unknown',
              applicability='RAW_SOURCE_IDENTIFIED; BTO mapping conditional',
              missing_fields='No observed release/PRE resources/shared warehouse volume/monetary costs/risk calendars'))
    with gzip.open(OUT/'evidence/automotive_raw_snapshot.json.gz','wt',encoding='utf-8') as f:
        json.dump(dict(source_sha256=EXPECTED,DOI='10.17632/pr3sdy5vp3.1',license='CC BY 4.0',
          attribution='Andre Moetz, Mathias Quetschlich, Boris Otto; Mendeley Data V1, 2020-05-09',headers=headers,tables=data),f,ensure_ascii=False)
    products={r[0]:r[1] for r in data['products']};cars={r[1] for r in data['demands']}
    assert len(products)==28049 and len(cars)==28000 and len(products)-len(cars)==49
    parents=defaultdict(set);graph=defaultdict(list)
    for p,c,q in data['BOM']:
        if p!=c:
            graph[p].append((c,int(q)))
            if p not in cars:parents[c].add(p)
    def depth(p,stack=()):
        assert p not in stack
        return max([0]+[1+depth(c,stack+(p,)) for c,q in graph[p]])
    depthmax=max(map(depth,products))
    compiled_path=ORIGINAL/'docs/b1_p1_prototype/automotive_source_compilation.json'
    compiled=json.loads(compiled_path.read_text(encoding='utf-8'))
    assert compiled['source_sha256']==EXPECTED
    assert compiled['sheet_rows']=={s:len(r) for s,r in data.items()}
    # Raw plans are preserved; an equality in Q21 is not silently turned into an upper bound.
    match=[i for i,r in enumerate(data['max_flow_product_per_arc'],2)
           if r[2]=='D60' and r[3]==65 and r[4]==40]
    history=[];leads={(i,j):int(l) for i,j,l,g in data['arcs']}
    for row,(i,j,p,t,q) in enumerate(data['initial_flows'],2):
        arrival=int(t)+leads[i,j]
        history.append(dict(raw_row=row,origin=i,destination=j,material=p,dispatch=int(t),quantity=int(q),
          arrival=arrival,arrival_relative=arrival-60,formula='arrival=dispatch+arc_lead; relative=arrival-60',
          evidence_type='PASS_DERIVATION',source_sha256=EXPECTED,
          disposition='MATURED_BOUNDARY_RECONCILIATION_REQUIRED' if arrival<=60 else 'POST_HORIZON' if arrival>74 else 'ONE_POST_REVEAL_ARRIVAL'))
    table('automotive_data_inventory.csv',inventory)
    table('evidence/automotive_history_derivation.csv',history)
    arc_summary=[]
    for i,j,lead,group in data['arcs']:
        cap=[(row,r[2],r[3]) for row,r in enumerate(data['capacity_at_arc'],2) if r[:2]==[i,j]]
        arc_summary.append(dict(origin=i,destination=j,lead_days=lead,group=group,
          capacity_values=json.dumps(sorted({r[2] for r in cap})),
          source_rows=','.join(str(r[0]) for r in cap),source_field='capacity_at_arc!capacity_c_ijt',
          unit='SOURCE_OPERATION_CAPACITY_UNIT; resource conversion conditional',source_sha256=EXPECTED))
    table('evidence/automotive_arc_capacity_summary.csv',arc_summary)
    stats=dict(products=len(products),VIN_orders=len(cars),nonVIN_materials=len(products)-len(cars),
      nodes=len(data['nodes']),arcs=len(data['arcs']),BOM_rows=len(data['BOM']),
      identity_rows=sum(p==c for p,c,q in data['BOM']),max_BOM_depth=depthmax,
      shared_bottom_components_between_distinct_subassemblies=sum(len(v)>1 for v in parents.values()),
      history_rows=len(history),history_disposition=dict(Counter(r['disposition'] for r in history)),
      all_transportation_size_zero=all(r[2]==0 for r in data['products']),
      capacity_ranges=[min(r[3] for r in data['capacity_at_arc']),max(r[3] for r in data['capacity_at_arc'])],
      Eq17_D60_t65_quantity40_raw_rows=match,compilation_sha256=sha(compiled_path))
    assert stats['shared_bottom_components_between_distinct_subassemblies']==0
    dump('evidence/source_identity.json',dict(source_file=str(SOURCE),sha256=EXPECTED,statistics=stats,
      raw_snapshot='evidence/automotive_raw_snapshot.json.gz',raw_snapshot_sha256=sha(OUT/'evidence/automotive_raw_snapshot.json.gz'),
      compiled_file=str(compiled_path),compiled_sha256=sha(compiled_path),compiled_rows_matched=True))
    prior=[r for r in rows(ROOT/'docs/b1_r_second_round_closure/p0_parameter_source_audit.csv') if r['priority']!='P1']
    assert len(prior)==114 and Counter(r['admission_status'] for r in prior)==dict(PASS_SOURCE=42,PASS_DERIVATION=3,CONDITIONAL=32,BLOCK=37)
    table('evidence/inherited_114_parameter_families.csv',prior)
    dump('evidence/intake_summary.json',dict(stats=stats,inherited_P0_families=114,
      inherited_status_counts=dict(Counter(r['admission_status'] for r in prior)),
      prior_P0_results_changed=False,source_coverage_definition='identified source families / inherited 114; not empirical calibration',
      actual_enterprise_numeric_calibration_coverage=None))
    # Case A is a complete source manifest with explicit NULL unknowns, not a fake solvable instance.
    topics=['order_release','normal_plan','PRE_capacity','shared_storage','procurement_cost','incremental_processing_cost',
      'transport_cost','holding_cost','budget','supply_loss','processing_loss','transport_loss','risk_duration','recovery']
    dump('automotive_candidate_manifest.json',dict(identity='AUTOMOTIVE_BTO_SEMI_EMPIRICAL_CANDIDATE',
      scope='SOURCE_STRUCTURE_PLUS_EXPLICIT_NULLS; NO_NEW_G_TO_DEDICATED_RECIPES',source=URL,DOI='10.17632/pr3sdy5vp3.1',
      source_sha256=EXPECTED,license='CC BY 4.0',source_nature='REAL_BUSINESS_BASED_SIMULATION_COMPLETED',
      snapshot='evidence/automotive_raw_snapshot.json.gz',snapshot_sha256=sha(OUT/'evidence/automotive_raw_snapshot.json.gz'),
      statistics=stats,unresolved_BTO_parameter_assignments={k:None for k in topics},
      raw_plan_data_available=dict(product_rows=len(data['max_flow_product_per_arc']),group_rows=len(data['max_flow_group_per_arc']),
        locator='snapshot.tables.max_flow_product_per_arc and max_flow_group_per_arc; values preserved'),
      source_plan_semantics=dict(interpretation='FIXED_IN_ORIGINAL_PAPER',location='Q21 p154 Eq17',
         BTO_admission='CONDITIONAL; full row/aggregation/time mapping required; UPPER is a separate DESIGN sensitivity'),
      time_mapping=dict(reveal_original=60,post_days='61..74 -> 1..14',formula='tau=t-60'),
      cost_accounting='FLOW_INCREMENTAL_NO_TERMINAL_VALUE',
      readiness='BLOCK_REAL_BTO_INSTANCE; CANDIDATE_DESIGN_OVERLAYS_ONLY',execution_authorized=False))
    print(json.dumps(stats,ensure_ascii=False,indent=2))
if __name__=='__main__':
    (OUT/'evidence').mkdir(exist_ok=True);main()
