"""Deterministic raw-field provenance; no solver imports or parameter imputation."""
import ast,csv,gzip,hashlib,json,sys,urllib.request
from collections import Counter,defaultdict
from pathlib import Path
from pyxlsb import open_workbook
ROOT=Path(__file__).resolve().parents[4];OUT=ROOT/'docs/b1_r_integrated_research_audit';E=OUT/'evidence/parameter'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def table(n,rows):
    with (OUT/n).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def md(n,s):(OUT/n).write_text(s,encoding='utf-8')
def js(n,s):(OUT/n).write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':
    E.mkdir(parents=True,exist_ok=True);source=ROOT.parent/'2020_dataset_OfAutomotiveProductionNetwork.xlsb'
    assert sha(source)=='1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e'
    data={};headers={};lineage=[]
    with open_workbook(str(source)) as w:
        for name in w.sheets:
            with w.get_sheet(name) as s:
                rows=[tuple(c.v for c in row) for row in s.rows(sparse=True)]
                headers[name]=rows[0];data[name]=rows[1:]
                lineage.extend(dict(sheet=name,row=i,field_names=json.dumps(rows[0]),row_sha256=hashlib.sha256(json.dumps(row,ensure_ascii=False).encode()).hexdigest()) for i,row in enumerate(rows[1:],2))
    with gzip.open(E/'raw_row_lineage.csv.gz','wt',encoding='utf-8',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(lineage[0]));wr.writeheader();wr.writerows(lineage)
    bom=defaultdict(list)
    for p,c,q in data['BOM']:bom[p].append((c,q))
    bev=[r for r in data['demands'] if any(c=='BEV' for c,q in bom[r[1]])]
    groups=Counter((r[0],r[3],tuple(sorted(bom[r[1]]))) for r in bev)
    caps=[dict(origin=r[0],destination=r[1],period=r[2],capacity=r[3],source_row=i) for i,r in enumerate(data['capacity_at_arc'],2) if 'battery' in r[0] or 'battery' in r[1]]
    js('evidence/parameter/raw_reinspection.json',dict(source_sha256=sha(source),sheet_rows={s:len(v) for s,v in data.items()},BEV_orders=len(bev),BEV_aggregate_groups=len(groups),battery_capacity_rows=caps,
        battery_BOM=bom['BEV'],arcs=data['arcs'],raw_rows=len(lineage),raw_field_headers=headers))
    sources=[('TOYOTA_SYSTEM23','Toyota production order system malfunction','Toyota',2023,'https://global.toyota/en/newsroom/corporate/39732568.html','paragraphs2-4','other OEM operations; not current case','B'),
        ('TOYOTA_RESUME23','Scheduled resumption of operations','Toyota',2023,'https://global.toyota/en/newsroom/corporate/39708309.html','paragraphs1-3','28lines/14plants; no case loss fraction','B'),
        ('MAERSK24','Europe Market Update May2024','Maersk',2024,'https://www.maersk.com/news/articles/2024/05/08/europe-market-update-may','Key Ports Update paragraph2','ocean route-market estimate, not T1-OEM roadarc','B'),
        ('IEA25','Global EV Outlook2025 electric vehicle batteries','IEA',2025,'https://www.iea.org/reports/global-ev-outlook-2025/electric-vehicle-batteries','battery price paragraphs','industry market pack values, not component procurement','B'),
        ('CHUO23','FY2024 second-quarter media briefing','Toyota',2023,'https://global.toyota/pages/news/images/2023/11/financial_results/20231101_financial_results_01_en.pdf','PDFpage8 Q11','supplier accident qualitatively confirmed; no quant capacity loss','B')]
    register=[]
    for sid,title,author,year,url,loc,scope,grade in sources:
        target=E/(sid+('.pdf' if '.pdf' in url else '.html'));status='DOWNLOADED'
        try:
            if not target.exists():
                with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=20) as response:target.write_bytes(response.read())
            digest=sha(target);path=target.relative_to(ROOT).as_posix()
        except Exception as exc:status='LOCAL_DOWNLOAD_FAILED_WEB_TEXT_REVIEWED';digest='NULL';path='NULL'
        register.append(dict(source_id=sid,source_title=title,author=author,year=year,official_url=url,original_location=loc,applicability=scope,evidence_grade=grade,
            retrieval_date='2026-12-05',raw_file_path=path,raw_file_sha256=digest,access_status=status))
    for sid in ('ANL24','ANL22'):
        p=ROOT/f'docs/phase22_b0_economic_cost_evidence/sources/{sid}.pdf'
        register.append(dict(source_id=sid,source_title='Cost Analysis and Projections for U.S.-Manufactured Automotive Lithium-ion Batteries' if sid=='ANL24' else 'A Manual for BatPaC v5.0',author='Knehr et al.;Argonne',year=2024 if sid=='ANL24' else 2022,
            official_url='https://publications.anl.gov/anlpubs/2024/01/187177.pdf' if sid=='ANL24' else 'https://publications.anl.gov/anlpubs/2022/07/176234.pdf',original_location='printedp24/PDF27Table15;printedp36/PDF39Table19' if sid=='ANL24' else 'p106ff Tables9.4,9.6',applicability='engineering model assumptions not company marginalcost',evidence_grade='C',retrieval_date='2026-12-05',raw_file_path=p.relative_to(ROOT).as_posix(),raw_file_sha256=sha(p),access_status='EXISTING_ORIGINAL_REREAD_NO_REDOWNLOAD'))
    register.insert(0,dict(source_id='XLSB',source_title=source.name,author='Quetschlich et al. data authors',year=2020,official_url='https://doi.org/10.17632/pr3sdy5vp3.1',original_location='12 named sheets; physical Excel row andfield',applicability='public case-inspired data not fully observed enterprise records',evidence_grade='A',retrieval_date='2026-12-05',raw_file_path=str(source),raw_file_sha256=sha(source),access_status='ALL12_SHEETS_REREAD'))
    table('source_document_register.csv',register)
    fields='parameter_id symbol parameter_name model_equation code_location parameter_category original_value original_unit candidate_base_value candidate_lower_bound candidate_upper_bound model_unit source_type source_author source_year source_title source_journal doi official_url page_number table_number equation_number source_data_field evidence_excerpt retrieval_date raw_file_path raw_file_sha256 conversion_formula derivation_process applicability_assessment evidence_grade sensitivity_requirement conflicting_sources validation_status'.split()
    evidence=[];inventory=[]
    def add(pid,name,category,value='NULL',unit='NULL',grade='BLOCK',sourceid=None,field='NULL',formula='NONE',low='NULL',high='NULL',code='src/prefab_b1_p1/schema.py',meaning='Not calibrated for current case'):
        s=next((x for x in register if x['source_id']==sourceid),{})
        row={k:'NULL' for k in fields};row.update(parameter_id=pid,symbol=name,parameter_name=name,model_equation='see code constraint family; B1R.01-39',code_location=code,parameter_category=category,
            original_value=value,original_unit=unit,candidate_base_value=value if grade in ('A','D') else 'NULL',candidate_lower_bound=low,candidate_upper_bound=high,model_unit=unit,
            source_type=sourceid or 'MISSING',source_author=s.get('author','NULL'),source_year=s.get('year','NULL'),source_title=s.get('source_title','NULL'),official_url=s.get('official_url','NULL'),source_data_field=field,
            evidence_excerpt=meaning,retrieval_date='2026-12-05',raw_file_path=s.get('raw_file_path','NULL'),raw_file_sha256=s.get('raw_file_sha256','NULL'),conversion_formula=formula,derivation_process=formula,
            applicability_assessment=meaning,evidence_grade=grade,sensitivity_requirement='required for transferred/design parameters' if grade not in ('A','D') else 'source identity and semantic validation',validation_status='SOURCE_AVAILABLE_NOT_FULL_CASE_CALIBRATION' if grade!='BLOCK' else 'UNRESOLVED')
        evidence.append(row);inventory.append(dict(parameter_id=pid,name=name,category=category,grade=grade,has_numeric_case_value=grade in ('A','D') and value!='NULL',definition_source=code))
    for sheet,hs in headers.items():
        for col,field in enumerate(hs):
            vals=[r[col] for r in data[sheet]];isid=field in ['product_p','mother','child','period_t','node_n','starting_node_i','ending_node_j','group_g','input_product_group_x','output_product_group_y']
            unit='identifier' if isid else 'source field unit; see unit audit'
            value=f'ARRAY[{len(vals)}]; element(sheet,row,{field}); rawrowlineage SHA'
            add('RAW_'+sheet+'_'+field,field,'PHYSICAL_SOURCE_FIELD',value,unit,'A','XLSB',f'{sheet}!rows2:{len(vals)+1}/{field}',meaning='Public source field only; no missing B1 qualification invented')
    schema=ast.parse((ROOT/'src/prefab_b1_p1/schema.py').read_text(encoding='utf-8'))
    for node in ast.walk(schema):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='exact_keys' and len(node.args)>1 and isinstance(node.args[1],ast.Constant):
            owner=ast.unparse(node.args[0]);keys=node.args[1].value.split()
            for key in keys:
                pid='MODEL_'+owner+'_'+key
                if any(x['parameter_id']==pid for x in inventory):continue
                add(pid,owner+'.'+key,'MODEL_INPUT_SCHEMA',code=f'src/prefab_b1_p1/schema.py:{node.lineno}',meaning='Required schema definition; raw mapping does not supply all case values')
    extra=[('KIT','complete_battery_kit_BOM','PHYSICAL_DERIVED','10/6/4 ->1 BEV Pack','component count/Pack','D','XLSB','BOM mother=BEV','read three raw component coefficients'),
        ('BEV_DEMAND','BEV demand','PHYSICAL_DERIVED',str(len(bev)),'vehicle','D','XLSB','demands joined BOM childBEV','count distinct BEV VIN'),
        ('BEV_GROUPS','conditional BEV aggregation','PHYSICAL_DERIVED',str(len(groups)),'groups','D','XLSB','demands/BOM','group by due,node,completeBOM; release missing'),
        ('LABOR23','BatPaC labor assumption','ECONOMIC_PROXY','25;50','USD2023/worker_hour','C','ANL24','printedp24Table15','25 authorestimate;50 negotiation sensitivity;not marginalPackcost'),
        ('HOLD_RATE','inventory holding rate','ECONOMIC','NULL','currency/(item*day)','BLOCK',None,'NULL','missing ownership/value/capital/storage split'),
        ('W','preparation window','DESIGN','NULL','day','E',None,'NULL','20/21/22 structural path breakpoints, not enterprise observation'),
        ('C_PRE','dedicated preparation production quota','DESIGN','NULL','activity resource units','E',None,'NULL','not gross normal capacity or real spare capacity'),
        ('F_PRE','dedicated preparation transport quota','DESIGN','NULL','activity resource units','E',None,'NULL','requires explicit allocation, not gross normal transport capacity'),
        ('ALPHA','incremental processing ratio','ECONOMIC_DESIGN','NULL','relative completekit cost','E',None,'NULL','symbolic ratio only; noncell price wedge not pure processing'),
        ('BETA','incremental transport ratio','ECONOMIC_DESIGN','NULL','relative completekit cost','E',None,'NULL','case mass/distance/tariff missing'),
        ('BUDGET','preparation monetary budget','ECONOMIC','NULL','samebase currency','BLOCK',None,'NULL','no enterprise budget observed'),
        ('GAMMA','risk combination budget','RISK_DESIGN','NULL','event budget units','E',None,'NULL','optional B1 set parameter, not probability; U0 unchanged'),
        ('DELTA','service relaxation','PREFERENCE','NULL','weighted service units','E',None,'NULL','decision preference, not observation'),
        ('EPSILON','cost relaxation','PREFERENCE','NULL','same cost units','E',None,'NULL','decision preference, not epsilon objective weight'),
        ('L1','supply shortfall severity','RISK','NULL','supply units/period','BLOCK',None,'NULL','component-specific observed reduction unavailable'),
        ('L2','plant closure stress anchor','RISK_PROXY','2023-08-29;resume2023-08-30','calendar dates','B','TOYOTA_SYSTEM23','paragraph3','observed dates; not inferred loss fraction for batteryPack'),
        ('L3','ocean capacity estimate stress anchor','RISK_PROXY','15-20% duringQ2 2024','route-market aggregate fraction','B','MAERSK24','Key Ports Update paragraph2','not directly transferable to T1OEMroadarc ordelay mapping')]
    for x in extra:add(*x[:8],formula=x[8],meaning=x[8])
    # Every literal is inventoried separately to avoid silently treating control constants as empirical parameters.
    constants=[]
    for rel in ['src/prefab_b1_p1/schema.py','src/prefab_b1_p1/direct.py','src/prefab_b1_p1/risk.py','src/prefab_b1_p1/execution.py']:
        tree=ast.parse((ROOT/rel).read_text(encoding='utf-8'))
        for n in ast.walk(tree):
            if isinstance(n,ast.Constant) and type(n.value) in (int,float):constants.append(dict(file=rel,line=n.lineno,literal=repr(n.value),classification='FORMULATION_OR_VALIDATION_CONTROL_NOT_EMPIRICAL_OBSERVATION'))
    table('evidence/parameter/hardcoded_literal_inventory.csv',constants)
    direct=(ROOT/'src/prefab_b1_p1/direct.py').read_text(encoding='utf-8').splitlines()
    def loc(needle):return 'src/prefab_b1_p1/direct.py:'+str(next(i for i,s in enumerate(direct,1) if needle in s))
    for r in evidence:
        name=r['parameter_name'];field=r['source_data_field'];rule=None
        if field.startswith('capacity_at_arc!') or name.endswith(('.pre','.post','.past_occupation','.occupation','.capacity')):rule=("m.row(f'resource|",'resource|phase|omega|h|t: sum(k*q)+history_occupation <= scenario_capacity')
        if field.startswith(('BOM!','operations!')) or name.endswith(('.inputs','.outputs')):rule=("m.row(f'post_balance|",'pre_balance/post_balance: I_after = I_before + activity_outputs - activity_inputs - deliveries + arrivals')
        if field.startswith(('max_flow_product_per_arc!','max_flow_group_per_arc!')) or name.startswith('p.'):rule=("m.row(f'plan|",'plan|omega|i: sum(activity_coefficient*q) = amount (FIXED) or <=amount (UPPER)')
        if field.startswith('initial_inventories!') or name.endswith('.initial'):rule=("previous = {s: item['initial']",'reveal initial free stock = normal_initial + K0 or X; locked remainder shares physicalcapacity')
        if field.startswith('initial_flows!') or name.startswith('lot.') or name.endswith('.history_delay'):rule=("if t == lot['arrival']",'post_balance at t=historical_arrival+delay adds one historical quantity; no duplicate initialreceipt')
        if field.startswith('demands!') or name.startswith('o.'):rule=("m.row(f'demand|",'demand|omega|o: sum_t y <= demand; service=sum(weight*y for release<=t<=due)')
        if field.startswith('arcs!') or name.endswith('.lead'):rule=("day + acts[a]['lead'] == t",'activity output available only at start+lead; PRE start+last_usage<=0')
        if name.endswith('.total_pre'):rule=("m.row(f'quota|",'quota|h: sum_over_PREstarts(sum(resourcekernel)*q)<=total_pre; singlepositivePREoffset scope')
        if name.endswith('.pre_capacity') or name.startswith('n.'):rule=("m.row(f'nodecap|",'nodecap: sum_s volume_s*(free+locked)_s <= node_capacity; PRE uses dedicatedpre_capacity')
        if name.endswith(('.holding_cost','.pipeline_cost','.cost')) or name=='d.budget':rule=("m.row('budget'",'budget: C_prepare=sum((incrementalcost+pipelinecost*lead)*q)+sum(holdingcost*exposure)<=B; secondary min same C')
        if name.endswith('.release') and name.startswith('omega.'):rule=("m.row(f'floor_upper|",'floor_upper/floor_lower: K_swt=floor(rho_swt*X_s); releaseincrements only after boundary')
        if rule:r['code_location']=loc(rule[0]);r['model_equation']=rule[1]
        elif r['parameter_id'].startswith('RAW_'):
            r['code_location']='src/prefab_v25/source.py:19-33 HEADERS; src/prefab_b1_p1/schema.py:validate_instance'
            r['model_equation']='index/qualification data; no numeric B1 constraint assignment without explicit compiler mapping'
        else:r['model_equation']='UNMAPPED_TO_ACTIVE_PHYSICAL_ROW: schema metadata, design/preference or unresolved candidate only'
        if r['parameter_id']=='LABOR23':r.update(page_number='printed24/PDF27',table_number='15',equation_number='1',candidate_base_value='NULL')
    table('complete_parameter_inventory.csv',inventory);table('parameter_evidence_register.csv',evidence)
    distribution=dict(Counter(x['evidence_grade'] for x in evidence));trace=sum(x['raw_file_sha256']!='NULL' for x in evidence);cal=sum(x['has_numeric_case_value'] for x in inventory)
    numeric_count=sum(isinstance(v,(int,float)) and not isinstance(v,bool) for sn,rr in data.items() for row in rr for h,v in zip(headers[sn],row) if h not in ['product_p','mother','child','node_n','starting_node_i','ending_node_j','group_g','input_product_group_x','output_product_group_y'])
    metrics=dict(parameter_definition_count=len(inventory),parameter_value_count=numeric_count,parameter_value_count_definition='raw non-ID numeric source cells including dates; separately indexed, not independent empirical estimates',raw_cell_count=sum(len(r) for rows in data.values() for r in rows),
        parameter_traceable_count=trace,parameter_source_coverage=trace/len(inventory),parameter_evidence_grade_distribution=distribution,
        source_populated_definition_families=cal,source_population_coverage=cal/len(inventory),case_numeric_assignment_families=0,parameter_calibration_coverage=0,raw_row_lineage_count=len(lineage),hardcoded_literal_occurrences=len(constants),
        C_line='BLOCK',C_ROUTE_DECISION='BLOCK',PARAMETER_CALIBRATION_STATUS='PARTIAL_SOURCE_DATA_ONLY_NOT_COMPLETE_B1_INSTANCE',complete_case_calibration_coverage=0,REAL_CASE_PARAMETER_STATUS='BLOCK',REAL_CASE_CLASSIFICATION='B_REAL_STRUCTURE_AND_PARTIAL_PUBLIC_PARAMETERS_CASE_INSPIRED_NOT_ALL_OBSERVED',
        unresolved_critical_parameters=['BTO_release','FIXED_vs_UPPER interpretation','finite future supply','dedicated preparationresources','physical storage volumes','incremental costs','real budget','resource-level risk calibration'],new_web_sources_reviewed=5,existing_cost_sources_reread=2)
    js('C_decision.json',metrics)
