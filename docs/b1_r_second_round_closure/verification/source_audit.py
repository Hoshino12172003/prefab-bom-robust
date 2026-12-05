"""Reread all 12 source sheets and all 139 historical families without model mutation."""
import csv,gzip,hashlib,json,re
from collections import Counter
from pathlib import Path
from pyxlsb import open_workbook
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
OLD=ROOT/'docs/b1_r_integrated_research_audit'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def table(name,rr):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
def dump(name,obj):(OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def xlcol(n):
    s=''
    while n:n,r=divmod(n-1,26);s=chr(65+r)+s
    return s
if __name__=='__main__':
    source=ROOT.parent/'2020_dataset_OfAutomotiveProductionNetwork.xlsb';digest=sha(source)
    assert digest=='1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e'
    (OUT/'evidence').mkdir(exist_ok=True)
    old=list(csv.DictReader((OLD/'parameter_evidence_register.csv').open(encoding='utf-8-sig')))
    assert len(old)==139 and len({x['parameter_id'] for x in old})==139
    data={};headers={};raw_info={};numeric=[]
    identifiers={'product_p','mother','child','node_n','starting_node_i','ending_node_j','group_g','input_product_group_x','output_product_group_y'}
    unit_map={'transportation_size_s':('UNSPECIFIED_LOAD_VOLUME',False),'process_lead_time_l_ij':('source_period',True),
      'capacity_c_ijt':('source_flow_units/source_period',False),'planned_flow':('source_product_or_group_units/source_period',False),
      'input_quantity_in_nxy':('input_units/activity',True),'output_quantity_out_nxy':('output_units/activity',True),
      'alpha_nxy':('operation_control_coefficient',False),'beta_nxy':('operation_control_coefficient',False),
      'individual_input_quantity_q_mc':('child_units/mother_unit',True),'demand_d_npt':('vehicle',True),
      'initial_inventory_I_np0':('material_units',True),'safety_stock':('material_units',True),
      'max_inventory':('source_material_units_capacity',False),'period_t':('source_period_index',True),'initial_flow':('material_units',True)}
    with open_workbook(str(source)) as book:
        for sn in book.sheets:
            with book.get_sheet(sn) as sheet:rr=[tuple(c.v for c in row) for row in sheet.rows(sparse=True)]
            headers[sn]=rr[0];data[sn]=rr[1:]
            for j,h in enumerate(headers[sn]):
                vals=[r[j] for r in data[sn]];pid='RAW_'+sn+'_'+h;isnum=h not in identifiers
                unit,valid=unit_map.get(h,('IDENTIFIER',True))
                raw_info[pid]=dict(sheet=sn,field=h,range=f'{sn}!{xlcol(j+1)}2:{xlcol(j+1)}{len(rr)}',count=len(vals),
                  nonnull=sum(v is not None for v in vals),numeric_count=sum(type(v) in (int,float) for v in vals),
                  unit=unit,unit_valid=valid,numeric_family=isnum,preview=vals[:5],unique=len(set(vals)),
                  min=min((v for v in vals if type(v) in (int,float)),default=None),max=max((v for v in vals if type(v) in (int,float)),default=None))
                if isnum:
                    for i,v in enumerate(vals,2):
                        if type(v) in (int,float):numeric.append(dict(parameter_id=pid,sheet=sn,cell=xlcol(j+1)+str(i),field=h,value=v,unit=unit,source_sha256=digest,current_BTO_assignment='NOT_AUTOMATICALLY_ASSIGNED'))
    with gzip.open(OUT/'evidence/source_numeric_values.csv.gz','wt',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(numeric[0]));w.writeheader();w.writerows(numeric)
    dump('evidence/source_field_checks.json',raw_info)
    bom={}
    for p,c,q in data['BOM']:bom.setdefault(p,[]).append((c,q))
    bev=[r for r in data['demands'] if ('BEV',1.0) in bom[r[1]]]
    bev_groups={(r[0],r[3],tuple(sorted(bom[r[1]]))) for r in bev}
    assert len(data['demands'])==28000 and len(bev)==3003 and len(bev_groups)==28
    assert sorted((c,q) for c,q in bom['BEV'] if c!='BEV')==[('componment_battery1',10.0),('componment_battery2',6.0),('componment_battery3',4.0)]
    caprows=[dict(cell='capacity_at_arc!D'+str(i),origin=r[0],destination=r[1],period=r[2],capacity=r[3]) for i,r in enumerate(data['capacity_at_arc'],2) if 'battery' in r[0]]
    eq17=[dict(cell='max_flow_product_per_arc!E'+str(i),row=r) for i,r in enumerate(data['max_flow_product_per_arc'],2) if r[2]=='D60' and r[3]==65]
    dump('evidence/source_rechecks.json',dict(source_sha256=digest,rows={k:len(v) for k,v in data.items()},BEV=len(bev),BEV_groups_without_release=len(bev_groups),battery_bom=bom['BEV'],arcs=data['arcs'],battery_capacities=caprows,Eq17_rows=eq17,normal_plan_fields=list(headers['max_flow_product_per_arc']),source_numeric_cells=len(numeric)))
    metadata={'schema_version','id','scope','qualification_source','parameter_evidence','nodes','states','activities','orders','resources','plans','history','scenarios','unit','order_mode'}
    decisions={'W','budget','pre','total_pre','pre_capacity'}
    econ={'holding_cost','cost','pipeline_cost','cost_accounting'}
    risks={'capacity','history_delay','release'}
    structural={'terminal','locked','zero_event_order','plan_mode','bound','initial','volume','material','node','interface','post','past_occupation','phase','kind','inputs','outputs','lead','order','max_batch','state','demand','due','weight','quantity','dispatch','arrival','in_initial','occupation','day','amount'}
    out=[];prior=[];trace=[]
    for r in old:
        pid=r['parameter_id'];name=r['parameter_name'];key=name.split('.')[-1];status='BLOCK';nature='UNKNOWN';a=False;b='UNKNOWN';c='UNKNOWN';d='UNKNOWN';e='UNKNOWN';numeric_family=True;dimension='uninstantiated indexed family';loc=r['source_data_field'];value=r['original_value'];issue='No case value and/or physical qualification';unit=r['model_unit']
        if pid.startswith('RAW_'):
            v=raw_info[pid];priority='P0-A';nature='UNKNOWN';a=sha(source)==r['raw_file_sha256'];b=True if v['numeric_family'] else 'NOT_NUMERIC';c=v['unit_valid'];d='CONDITIONAL';e='NOT_CASE_CALIBRATED';dimension=str(v['count'])+' source records';loc=v['range']+' header='+v['field'];unit=v['unit'];numeric_family=v['numeric_family'];status='PASS_SOURCE'
            value=json.dumps(dict(count=v['count'],preview=v['preview'],min=v['min'],max=v['max']),ensure_ascii=False)
            issue='Published public case field; observational origin not established. Source location passes; compiler qualification remains separate.'
            if pid in ['RAW_BOM_mother','RAW_BOM_child','RAW_BOM_individual_input_quantity_q_mc']:issue+=' Preserve 49 self conventions in raw layer; compiled consumption excludes self convention.'
            if key in ['planned_flow','capacity_c_ijt','max_inventory','transportation_size_s','alpha_nxy','beta_nxy']:status='CONDITIONAL';issue+=' Source semantics/physical normalization not a fully qualified B1 resource or common warehouse capacity.'
            if key=='transportation_size_s':issue+=' Source zero is not measured zero physical volume.'
            if pid=='RAW_demands_period_t':issue+=' Due time is NOT BTO release time.'
        elif pid.startswith('MODEL_'):
            if key in metadata and name not in ['a.resources','p.activities','r.unit','s.unit']:priority='P1';numeric_family=False;status='UNKNOWN';issue='Schema metadata/container, not an independent calibrated numeric parameter.'
            elif key in econ:priority='P0-B';status='BLOCK';issue='Active flow/exposure cost contract; source monetary coefficient absent.'
            elif name.startswith('omega.'):priority='P0-C';issue='Actual finite risk calendar/resource mappings require case evidence; schema itself is not a value.'
            elif key in decisions:priority='P0-D';nature='EXPERIMENTAL_DESIGN';issue='Allocation/policy setting requires independent design record, not gross normal resource data.'
            else:priority='P0-A';issue='Input definition present, complete BTO case assignment uninstantiated.'
            if key in ['terminal','locked','phase','kind','material','node','interface','order','state','in_initial','plan_mode','cost_accounting','zero_event_order']:numeric_family=False
            if name=='o.release':issue='Missing BTO release; cannot substitute due or demand date.'
            if name=='n.capacity':issue='Missing shared node storage; raw SKU maximum is not node physical capacity.'
            if name=='r.post':issue='Normal resource capacity may be mapped only after activity coefficients and units verified.'
            if name in ['s.initial','lot.quantity','lot.arrival','a.lead','a.inputs','a.outputs','o.demand','o.due','p.amount']:d='CONDITIONAL';issue+=' A raw source exists but field-to-qualified-state assignment is not closed.'
            if name in ['s.node','s.material','s.initial','a.kind','a.inputs','a.outputs','a.lead','a.order','o.state','o.demand','o.due','lot.state','lot.quantity','lot.arrival','p.day','p.amount','p.activities','a.resources','s.unit','r.unit']:
                status='CONDITIONAL';issue+=' Supporting workbook structure available; not a missing raw field, but source-to-BTO semantic assignment still needs review.'
        else:
            priority={'KIT':'P0-A','BEV_DEMAND':'P0-A','BEV_GROUPS':'P0-A','LABOR23':'P1','HOLD_RATE':'P0-B','W':'P0-D','C_PRE':'P0-D','F_PRE':'P0-D','ALPHA':'P0-B','BETA':'P0-B','BUDGET':'P0-D','GAMMA':'P0-C','DELTA':'P0-D','EPSILON':'P0-D','L1':'P0-C','L2':'P0-C','L3':'P0-C'}[pid]
            nature='DERIVED' if pid in ['KIT','BEV_DEMAND','BEV_GROUPS'] else 'LITERATURE_ASSUMPTION' if pid=='LABOR23' else 'ENGINEERING_ESTIMATE' if pid=='L3' else 'OBSERVED_DATA' if pid=='L2' else 'EXPERIMENTAL_DESIGN' if pid in ['W','C_PRE','F_PRE','ALPHA','BETA','BUDGET','GAMMA','DELTA','EPSILON'] else 'UNKNOWN'
            if pid in ['ALPHA','BETA']:priority='P1';issue='Legacy relative-cost alias; not an active scalar field of frozen BTO. Audit active a.cost and a.pipeline_cost separately.'
            if pid=='GAMMA':priority='P1'
            if r['raw_file_path']!='NULL':
                p=Path(r['raw_file_path']);p=p if p.is_absolute() else ROOT/p
                a=p.is_file() and sha(p)==r['raw_file_sha256']
            if pid in ['KIT','BEV_DEMAND','BEV_GROUPS']:
                b=True;c=True;d=True if pid in ['KIT','BEV_DEMAND'] else 'CONDITIONAL';e='INDEPENDENT_RAW_RECOMPUTATION_ONLY';status='PASS_DERIVATION';dimension='3 coefficients' if pid=='KIT' else '1 scalar';issue='Strict workbook derivation, not evidence of company cost/operating calibration.'
                loc={'KIT':'BOM!A:C mother=BEV; see evidence/source_rechecks.json','BEV_DEMAND':'demands!rows2:28001 joined BOM mother=VIN child=BEV quantity1','BEV_GROUPS':'same rows grouped node,due,full BOM; release absent'}[pid]
                if pid=='BEV_GROUPS':issue+=' 28 is conditional grouping; no unconditional exact BTO aggregation claim.'
            elif pid in ['L2','L3','LABOR23']:
                b=True;c=True;d=False;e='NOT_CURRENT_CASE';status='CONDITIONAL';dimension='external anchor; not BTO coefficient';issue='External source value verified but not transferable as current-case coefficient.'
            else:
                b=False;c='UNDEFINED_UNTIL_VALUE';d='CONDITIONAL_DESIGN_ONLY';e='NOT_CASE_CALIBRATED'
                if pid in ['ALPHA','BETA','HOLD_RATE']:issue='No qualified incremental cost ratio or holding-rate interval; keep numeric baseline NULL.'
                elif pid in ['DELTA','EPSILON']:status='CONDITIONAL';issue='Managerial tolerances defined in same service/cost units; only synthetic breakpoint grid provided this round.'
                elif pid=='GAMMA':status='CONDITIONAL';issue='Optional source-event count/weighted budget, not probability. Not an active BTO scalar; active model reads finite scenarios.'
                elif pid=='W':status='CONDITIONAL';issue='20/21/22 path reachability design only, not observed preparation window.'
        record=dict(r)
        record.update(priority=priority,parameter_dimension=dimension,excel_sheet=raw_info.get(pid,{}).get('sheet','NULL'),exact_source_locator=loc,
          extraction_method='pyxlsb entire sheet and A1 range; every numeric cell in evidence/source_numeric_values.csv.gz' if pid.startswith('RAW_') else 'independent formula check' if status=='PASS_DERIVATION' else 'original field/page record; unfilled coefficients remain NULL',
          source_nature=nature,A_file_sha_verified=a,B_numeric_value_located=b,C_units_semantics_verified=c,D_current_BTO_applicable=d,E_case_calibrated_or_independently_validated=e,
          numeric_family=numeric_family,verified_original_value=value,verified_model_unit=unit,admission_status=status,remaining_issue=issue,
          candidate_numeric_BTO_assignment='NULL',design_reason='see remaining_issue; external anchors never automatically assigned',design_range='NULL unless independent derivation or explicit synthetic protocol',impact='physical feasibility or policy value' if priority!='P1' else 'metadata or excluded proxy')
        out.append(record)
        prior.append({k:record[k] for k in ['parameter_id','parameter_name','priority','numeric_family','parameter_dimension','source_nature','admission_status','remaining_issue']})
        trace.append({k:record[k] for k in ['parameter_id','symbol','model_equation','code_location','parameter_dimension','verified_original_value','original_unit','candidate_base_value','candidate_lower_bound','candidate_upper_bound','raw_file_path','raw_file_sha256','source_author','source_year','source_title','doi','official_url','page_number','table_number','equation_number','excel_sheet','exact_source_locator','extraction_method','conversion_formula','derivation_process','verified_model_unit','sensitivity_requirement','A_file_sha_verified','B_numeric_value_located','C_units_semantics_verified','D_current_BTO_applicable','E_case_calibrated_or_independently_validated','admission_status']})
    table('p0_parameter_priority_register.csv',prior);table('p0_parameter_source_audit.csv',out);table('parameter_value_traceability.csv',trace)
    p0=[r for r in out if r['priority']!='P1']
    dump('verification/parameter_summary.json',dict(definition_families=139,P0_PARAMETER_TOTAL=len(p0),P0_PARAMETER_NUMERIC_FAMILY_TOTAL=sum(r['numeric_family'] for r in p0),
      P0_PARAMETER_VALUE_TOTAL=len(numeric),P0_PARAMETER_VALUE_TOTAL_definition='unique non-ID numeric XLSB cells, including time indices; excludes repeated MODEL aliases and three derived summaries; not count of independent calibrated estimates',
      P0_PARAMETER_SOURCE_COMPLETE=sum(r['admission_status']=='PASS_SOURCE' for r in p0),P0_PARAMETER_DERIVATION_COMPLETE=sum(r['admission_status']=='PASS_DERIVATION' for r in p0),
      P0_PARAMETER_APPLICABILITY_VALID=sum(r['D_current_BTO_applicable'] is True for r in p0),P0_CRITICAL_BLOCKERS=[r['parameter_id'] for r in p0 if r['admission_status']=='BLOCK'],
      PARAMETER_PRIORITY_DISTRIBUTION=dict(Counter(r['priority'] for r in out)),PARAMETER_EVIDENCE_DISTRIBUTION=dict(Counter(r['source_nature'] for r in out)),
      admission_distribution=dict(Counter(r['admission_status'] for r in p0)),A_file_sha_verified=sum(r['A_file_sha_verified'] for r in out),
      B_numeric_value_located_families=sum(r['B_numeric_value_located'] is True for r in out),C_units_semantics_verified_families=sum(r['C_units_semantics_verified'] is True for r in out),
      calibrated_coverage=None,calibrated_coverage_reason='No instantiated fully qualified BTO automotive case; undefined denominator of calibrated assignments, not 0/139.',P0_PARAMETER_GATE='NO_GO',SOURCE_SHA256=digest))
    print(json.dumps(json.loads((OUT/'verification/parameter_summary.json').read_text(encoding='utf-8')),ensure_ascii=False))
