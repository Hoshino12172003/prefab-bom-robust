"""Generate fully assigned, explicitly synthetic candidates; never solve them."""
import copy,hashlib,importlib.util,json,sys
from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
sys.path.insert(0,str(OUT))
from intake import dump,table,sha
def schema():
    spec=importlib.util.spec_from_file_location('frozen_schema',ROOT/'src/prefab_b1_p1/schema.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def rat(x):
    q=F(x);return q.numerator if q.denominator==1 else str(q)
def make(case,multi=False,n=2):
    names=[chr(65+i) for i in range(n)];W=3 if multi else 2;H=6 if multi else 4
    ratios=[1,2] if multi else [1,2,3][:n] if n==3 else [1,1]
    demand=2;S=12 if multi or n==3 else 4
    refs={};states=[];acts=[];resources=[];atoms={};costs={};reference=[]
    def state(s,node,composition,initial=0,terminal=False):
        atoms[s]=composition
        states.append(dict(id=s,node=node,material=s[:-2] if s.endswith(('_U','_D')) else s,unit='item',
          volume=sum(composition.values()),initial=initial,terminal=terminal,locked=False,
          holding_cost=0,bound=0,pre_capacity=1000,capacity=1000))
    def resource(r,interface='P',pre=2,total=2,post=2):
        resources.append(dict(id=r,unit='material-item/day' if interface=='S' else 'batch/day',interface=interface,
          pre={str(t):pre for t in range(-W,1)},total_pre=total,
          post={str(t):post for t in range(1,H+1)},past_occupation={str(t):0 for t in range(1,H+1)}))
    def activity(a,phase,ins,outs,lead=0,kind='PRODUCTION',cost=0,res=None,order=None,limit=2):
        acts.append(dict(id=a,phase=phase,kind=kind,inputs=ins,outputs=outs,lead=lead,cost=cost,
          pipeline_cost=0,resources={} if res is None else {res:{'0':1}},order=order,max_batch=limit))
    def purchase(s,quota,cost):
        costs[s]=F(cost);resource('source_'+s,'S',pre=quota,total=quota,post=1 if s=='G' else 0)
        activity('buy_'+s,'PRE',{}, {s:1},kind='PURCHASE',cost=cost,res='source_'+s,limit=quota)
        if s=='G':activity('future_'+s,'POST',{}, {s:1},kind='PURCHASE',cost=cost,res='source_'+s,limit=1)
    state('G','U',{'G':1},terminal=True);purchase('G',S,1)
    state('KIT','D',{'KIT':1},initial=n*demand)
    resource('prepare',pre=n,total=n,post=0);resource('ship','D',pre=n,total=n,post=2)
    resource('kit_finish',pre=0,total=0,post=2)
    if multi:
        state('L','U',{'L':1},terminal=True);purchase('L',6,'1/2')
        state('I','U',{'G':2,'L':1},terminal=True)
        resource('stage1',pre=3,total=3,post=2)
        for phase in ['PRE','POST']:
            activity('intermediate_'+phase,phase,{'G':2,'L':1},{'I':1},lead=1,cost='1/4',res='stage1',limit=3)
    for name,ratio in zip(names,ratios):
        composition={'G':ratio} if not multi else {'G':2*ratio,'L':ratio,'X'+name:1}
        ins={'G':ratio} if not multi else {'I':ratio,'X'+name:1}
        if multi:state('X'+name,'U',{'X'+name:1},terminal=True);purchase('X'+name,2,'1/4')
        state(name+'_U','U',composition,terminal=True);state(name+'_D','D',composition,terminal=True)
        state('CAR'+name,'D',dict(composition,KIT=1))
        resource('process_'+name,pre=0,total=0,post=2)
        activity('pre_'+name,'PRE',ins,{name+'_U':1},lead=1,cost=1,res='prepare',limit=demand)
        activity('pre_ship_'+name,'PRE',{name+'_U':1},{name+'_D':1},lead=1,kind='TRANSPORT',cost='1/2',res='ship',limit=demand)
        activity('post_'+name,'POST',ins,{name+'_U':1},lead=1,cost=0,res='process_'+name,limit=demand)
        activity('post_ship_'+name,'POST',{name+'_U':1},{name+'_D':1},lead=1,kind='TRANSPORT',cost=0,res='ship',limit=demand)
        activity('assemble_'+name,'POST',{name+'_D':1,'KIT':1},{'CAR'+name:1},kind='ASSEMBLY',order=name,res='kit_finish',limit=demand)
        if multi:
            refs['G']=refs.get('G',0)+2*ratio;refs['L']=refs.get('L',0)+ratio
            refs['X'+name]=1;reference.append(('intermediate_PRE',ratio))
        else:refs['G']=refs.get('G',0)+ratio
        reference.append(('pre_'+name,1))
    refcost=sum(costs[k]*v for k,v in refs.items())+sum(F(next(a['cost'] for a in acts if a['id']==aid))*q for aid,q in reference)
    for k,q in refs.items():reference.append(('buy_'+k,q))
    # Nonbinding baseline warehouse is finite and derived from total available input mass;
    # half-capacity is a separate candidate sensitivity, never an observed warehouse value.
    mass=sum(s['initial']*s['volume'] for s in states)
    for a in acts:
        if a['kind']=='PURCHASE':
            rr=next(r for r in resources if r['id'] in a['resources'])
            batches=rr['total_pre'] if a['phase']=='PRE' else sum(min(a['max_batch'],q) for q in rr['post'].values())
            mass+=batches*sum(q*next(s['volume'] for s in states if s['id']==sid) for sid,q in a['outputs'].items())
    for s in states:
        s['pre_capacity']=s['capacity']=mass//s['volume']
        s['bound']=s['initial']+sum(a['outputs'].get(s['id'],0)*a['max_batch']*((W+1) if a['phase']=='PRE' else H) for a in acts)
    model=dict(schema_version='B1-P1-0.1',id=case,scope='SYNTHETIC_VERIFICATION_ONLY',W=W,H=H,budget=rat(F(3,2)*refcost),
      order_mode='BTO',plan_mode='UPPER',cost_accounting='FLOW_INCREMENTAL_NO_TERMINAL_VALUE',
      qualification_source='Explicit DESIGN graph; no transfer into automotive raw BOM',
      parameter_evidence={k:dict(category='DESIGN_FACTOR',source='dual-case/generate.py; explicit DESIGN or derived from DESIGN',unit=u)
        for k,u in dict(time='day',stock='item and abstract conserved load unit',flow='batch',resource='batch/day; source item/day',
                        cost='normalized G purchase unit',risk='dimensionless capacity fraction',order='complete order').items()},
      zero_event_order={phase:schema().zero_order(acts,phase) for phase in ['PRE','POST']},
      nodes=[dict(id=x,pre_capacity=mass,capacity=mass) for x in ['U','D']],states=states,activities=acts,
      orders=[dict(id=x,state='CAR'+x,demand=demand,release=1,due=H,weight=1) for x in names],
      resources=resources,plans=[],history=[],scenarios=[])
    nominal={r['id']:copy.deepcopy(r['post']) for r in resources}
    def scenario(name,targets,loss,duration,recovery):
        caps=copy.deepcopy(nominal)
        for h in targets:
            for t in range(1,H+1):
                lost=F(loss) if t<=duration else F(loss)*max(F(0),1-F(t-duration,2)) if recovery=='RAMP2' else F(0)
                caps[h][str(t)]=int(F(nominal[h][str(t)])*(1-lost))
        return dict(id=name,capacity=caps,history_delay={},release={})
    model['scenarios']=[scenario('NR',[],0,0,'STEP')]
    riskmeta=[]
    for kind,h in [('SUPPLY','source_G'),('PRODUCTION','process_'+names[0]),('TRANSPORT','ship')]:
        for loss,dur,rec in product([0,'1/2',1],[1,2,H],['STEP','RAMP2']):
            sid=f'{kind}_loss{str(loss).replace("/","_")}_d{dur}_{rec}'
            model['scenarios'].append(scenario(sid,[h],loss,dur,rec))
            riskmeta.append(dict(id=sid,kind=kind,resource=h,severity=loss,duration=dur,recovery=rec,source_type='E_RESEARCHER_DESIGN'))
    for name in names:model['scenarios'].append(scenario('LOSS_'+name,['process_'+name],1,H,'STEP'))
    model['scenarios'].append(scenario('JOINT',['source_G','process_'+names[0],'ship'],1,2,'RAMP2'))
    model=schema().validate_instance(model)
    return dict(identity='SHARED_BOM_MECHANISM_CANDIDATE',case_id=case,readiness='STATIC_CANDIDATE_ONLY_NO_FORMAL_FREEZE',
      theory_gate='P0 priority unresolved; S-T1.2 only applies to its restricted projection, not these broad-risk instances',
      frozen_p0_commit='70691e290ba75e713c73567899843f57d62a65b4',instance=model,conserved_atoms=atoms,
      economic_reference=dict(purchase_counts=refs,pre_reference_batches=reference,B_ref=rat(refcost),beta='3/2',
        budget_formula='B=(3/2)*B_ref; B_ref is actual input acquisition plus incremental PRE activity costs',
        valuation='NO_TERMINAL_VALUE; normal initial KIT is disclosed and excluded from PRE acquisition budget'),
      risk_design=riskmeta,theory_projection=dict(status='SEPARATE_CANDIDATE_CONTROLS_NOT_ACTIVE_BASE',
        required_controls=['two products and unit conversion','zero downstream preposition','future source=0','holding/pipeline=0',
                           'two mutually exclusive routes only','symmetric demand/H','transport and kit cuts per P0']),
      execution_authorized=False)

def leaves(obj,p=''):
    if isinstance(obj,dict):
        for k,v in obj.items():yield from leaves(v,p+'/'+str(k))
    elif isinstance(obj,(list,tuple)):
        for i,v in enumerate(obj):yield from leaves(v,p+'/'+str(i))
    elif type(obj) is int or isinstance(obj,str) and obj.replace('/','').isdigit():yield p,obj

def parameter_unit(pointer,cfg):
    p=pointer.strip('/').split('/')
    if p[0]=='conserved_atoms':return 'conserved atom/item'
    if p[0]=='economic_reference':
        return 'dimensionless' if p[1]=='beta' else 'normalized G cost' if p[1]=='B_ref' else 'item' if p[1]=='purchase_counts' else 'batch'
    if p[0]=='risk_design':return 'day' if p[-1]=='duration' else 'dimensionless fraction'
    assert p[0]=='instance',pointer
    if p[1] in ['W','H']:return 'day'
    if p[1]=='budget':return 'normalized G cost'
    if p[1]=='nodes':return 'abstract load unit'
    if p[1]=='states':
        return 'abstract load unit/item' if p[-1]=='volume' else 'normalized G cost/item/day' if p[-1]=='holding_cost' else 'item'
    if p[1]=='orders':return 'day' if p[-1] in ['release','due'] else 'complete order' if p[-1]=='demand' else 'dimensionless priority'
    if p[1]=='activities':
        return 'day' if p[-1]=='lead' else 'normalized G cost/batch' if p[-1] in ['cost','pipeline_cost'] else 'item/batch' if p[3] in ['inputs','outputs'] else 'batch/start' if p[-1]=='max_batch' else 'resource-unit/activity-batch'
    if p[1]=='resources':
        rr=cfg['instance']['resources'][int(p[2])]
        return rr['unit'].replace('/day','/PRE-window') if p[-1]=='total_pre' else rr['unit']
    if p[1]=='scenarios':
        rr=next(r for r in cfg['instance']['resources'] if r['id']==p[4]);return rr['unit']
    raise ValueError('untyped numeric parameter '+pointer)

def main():
    configs=[('parameterized_case_dual_product.json',make('B_UNIT_2')),
      ('parameterized_case_multilevel.json',make('B_MULTILEVEL_2',multi=True)),
      ('parameterized_case_three_product.json',make('B_SHARED_3',n=3))]
    evidence=[];deriv=[]
    fields=['parameter_id','symbol','value','unit','case_id','source_type','source_title','DOI','URL','page','table_or_equation',
      'source_file','source_sha256','derivation_formula','engineering_rationale','design_rationale','base_value','sensitivity_range','applicability','validation_status']
    for name,cfg in configs:
        dump(name,cfg)
        for pointer,value in leaves(cfg):
            derived=pointer.endswith('/bound') or pointer=='/instance/budget' or pointer.startswith('/instance/nodes/') or pointer.endswith(('/capacity','/pre_capacity')) and pointer.startswith('/instance/states/') or pointer.startswith('/economic_reference/purchase_counts/') or pointer=='/economic_reference/B_ref'
            unit=parameter_unit(pointer,cfg)
            formula='initial + sum(output_coefficient*max_batch*number_of_start_days)' if pointer.endswith('/bound') else '(3/2)*B_ref' if pointer=='/instance/budget' else 'input requirements and incremental costs of the explicitly scheduled PRE reference' if pointer.startswith('/economic_reference/') else 'finite input mass / per-item conserved load; floor for SKU cap' if derived else 'explicit pre-result design constant; see parameter_dictionary.md'
            row=dict(zip(fields,['']*len(fields)))
            row.update(parameter_id=name+':'+pointer,symbol=pointer,value=json.dumps(value),unit=unit,case_id=cfg['case_id'],
              source_type='D_ENGINEERING_DERIVED_FROM_DESIGN' if derived else 'E_RESEARCHER_DESIGN',
              source_title='Explicit conserved-atom candidate construction; not enterprise/literature numerical data',
              source_file='generate.py',source_sha256=sha(OUT/'generate.py'),derivation_formula=formula,
              engineering_rationale='Material/recipe conservation, finite horizon, resource calendars, incremental costs',
              design_rationale='Small integers expose resource limits; entire declared sensitivity domains retained',
              base_value=json.dumps(value),sensitivity_range='candidate_parameter_grid.json; dependent coefficients regenerated together',
              applicability='CASE_B_ONLY; derived quantities remain conditional on explicit E design inputs; no empirical calibration',validation_status='PASS_DERIVATION' if derived else 'DESIGN')
            evidence.append(row)
            if derived:deriv.append(row)
    table('parameterized_bom_evidence.csv',evidence);table('parameterized_bom_derivation.csv',deriv)
    grid=dict(status='PRE_RESULT_CANDIDATE_GRID_NOT_FORMAL_FREEZE',selection='NO_OPTIMIZATION_RESULTS_OBSERVED; include zero and no-gain controls',
      mechanism_factors=dict(W=[0,1,2,3],budget_beta=[0,'1/2',1,'3/2',2],PRE_quota=[0,1,2,3],
        post_capacity=[0,1,2,4],transport=[0,1,2,3,4],kit_stock=[0,1,2,3,4,6],
        processing_increment=[0,'1/4',1,2],transport_increment=[0,'1/4','1/2',1],holding=[0,'1/100','1/4'],
        warehouse_multiplier=['1/2',1,'3/2'],BOM_families=['unit-2','multilevel-2','shared-3']),
      sampling_rule='DRAFT one-factor and boundary slices around each baseline; do not run full Cartesian grid without joint review',
      boundary_slice='P0 F/J complete0..4; keep all policies/forms including cross-location pure dedicated; no cherry-picking',
      risk_grid='all 54 risk design entries per case; duplicate integer RHS retained and reported, not treated as independent observations',
      approval_required='P0 main texts and case-parameter provenance joint review; no execution authorization')
    dump('candidate_parameter_grid.json',grid)
    dump('evidence/generation_summary.json',dict(configs=[n for n,c in configs],numeric_leaves=len(evidence),
      design_numeric_leaves=sum(r['source_type'].startswith('E_') for r in evidence),derived_numeric_leaves=len(deriv),
      direct_literature_numeric_assignments=0,automotive_numeric_migrations_into_B=0))
    print('Generated 3 frozen-schema candidates;',len(evidence),'numeric leaf provenance records')
if __name__=='__main__':main()
