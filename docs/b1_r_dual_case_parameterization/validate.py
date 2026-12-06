"""Static certificates and deliberately invalid-input checks. No optimization."""
import copy,csv,gzip,hashlib,json,subprocess,sys
from collections import Counter,defaultdict
from fractions import Fraction as F
from pathlib import Path
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
sys.path.insert(0,str(OUT))
from intake import dump,table,rows,sha,ORIGINAL,SOURCE,EXPECTED
from generate import schema,leaves
COUNTS=dict(NEW_GUROBI_INITIALIZATIONS=0,NEW_OPTIMIZE_CALLS=0,ML_FITS=0,forbidden_import_attempts=0)
def audit(event,args):
    if event=='import' and args[0].split('.')[0] in {'gurobipy','gurobi','sklearn','torch','tensorflow','xgboost','lightgbm'}:
        COUNTS['forbidden_import_attempts']+=1;raise RuntimeError('Forbidden P0/parameter task import')
def profile(frame,event,arg):
    if event=='call':
        if frame.f_code.co_name=='optimize':COUNTS['NEW_OPTIMIZE_CALLS']+=1;raise RuntimeError('Forbidden optimization')
        if frame.f_code.co_name in {'fit','partial_fit','fit_transform'}:COUNTS['ML_FITS']+=1;raise RuntimeError('Forbidden fit')
sys.addaudithook(audit);sys.setprofile(profile)

def physical(cfg):
    d=schema().validate_instance(cfg['instance']);atoms=cfg['conserved_atoms']
    ss={s['id']:s for s in d['states']}
    def composition(mapping):
        c=Counter()
        for s,q in mapping.items():
            for atom,n in atoms[s].items():c[atom]+=q*n
        return c
    for a in d['activities']:
        if a['kind']=='PURCHASE':
            assert not a['inputs'] and F(a['cost'])>0 and a['resources']
            assert all(next(r for r in d['resources'] if r['id']==h)['interface']=='S' for h in a['resources'])
        else:assert composition(a['inputs'])==composition(a['outputs']),('atom conservation',a['id'])
    for s in ss.values():assert s['volume']==sum(atoms[s['id']].values()) and s['volume']>0
    # Earliest structural reachability is an AND condition over ALL required inputs.
    earliest={s['id']:-d['W'] for s in ss.values() if s['initial']>0}
    for iteration in range(len(ss)):
        old=dict(earliest)
        for a in d['activities']:
            if a['phase']=='PRE' and all(s in earliest for s in a['inputs']):
                t=max([-d['W']]+[earliest[s] for s in a['inputs']])+a['lead']
                if t<=0:
                    for s in a['outputs']:earliest[s]=min(t,earliest.get(s,10**9))
        if earliest==old:break
    assert all(s['id'] in earliest for s in ss.values() if s['terminal'])
    return d,earliest

def witness(cfg):
    d=cfg['instance'];W=d['W'];aa={a['id']:a for a in d['activities']};ss={s['id']:s for s in d['states']}
    rr={r['id']:r for r in d['resources']};stock={s['id']:s['initial'] for s in d['states']}
    jobs=[];multi='intermediate_PRE' in aa
    aggregated=Counter()
    for aid,q in cfg['economic_reference']['pre_reference_batches']:aggregated[aid]+=q
    for aid,q in aggregated.items():
        start=-W+(1 if multi and aid.startswith('pre_') else 0)
        jobs.append((start,aid,q))
    for i,o in enumerate(d['orders']):
        start=-W+(2 if multi else 1)
        jobs.extend([(start,'pre_ship_'+o['id'],1),(1+i//2,'assemble_'+o['id'],1)])
    usage=Counter();preusage=Counter();cost=F(0);pending=defaultdict(list);done=Counter();events=[]
    def storage():
        for s,q in stock.items():
            assert q>=0 and q<=ss[s]['bound'] and q<=ss[s]['capacity']
        for n in d['nodes']:
            assert sum(q*ss[s]['volume'] for s,q in stock.items() if ss[s]['node']==n['id'])<=n['capacity']
    for day in range(-W,d['H']+1):
        for sid,q in pending[day]:stock[sid]+=q
        storage()
        today=[j for j in jobs if j[0]==day]
        today.sort(key=lambda j:(aa[j[1]]['kind']!='PURCHASE',j[1]))
        for _,aid,q in today:
            a=aa[aid];assert q<=a['max_batch'];arrival=day+a['lead']
            if a['phase']=='PRE':assert arrival<=0;cost+=F(a['cost'])*q
            else:
                o=next(o for o in d['orders'] if o['id']==a['order'])
                assert o['release']<=day<=arrival<=o['due'];done[o['id']]+=q
            for sid,n in a['inputs'].items():stock[sid]-=n*q
            assert min(stock.values())>=0,('inventory',day,aid)
            for h,kernel in a['resources'].items():
                for off,coef in kernel.items():
                    at=day+int(off);usage[h,at]+=F(coef)*q
                    if a['phase']=='PRE':
                        preusage[h]+=F(coef)*q;assert usage[h,at]<=F(rr[h]['pre'][str(at)])
                    else:assert all(usage[h,at]<=F(s['capacity'][h][str(at)]) for s in d['scenarios'])
            for sid,n in a['outputs'].items():
                if arrival==day:stock[sid]+=q*n
                else:pending[arrival].append((sid,q*n))
            storage();events.append(dict(day=day,activity=aid,batches=q,arrival=arrival))
    assert all(q<=F(rr[h]['total_pre']) for h,q in preusage.items())
    assert cost<=F(d['budget']) and set(done)=={o['id'] for o in d['orders']}
    return dict(case_id=cfg['case_id'],certificate='GIVEN_FEASIBLE_PROTECTIVE_SCHEDULE_NOT_OPTIMIZED',
      PRE_cost=str(cost),budget=d['budget'],complete_orders_delivered=sum(done.values()),
      per_order=dict(done),all_declared_scenario_capacities_checked=True,events=events)

def main():
    names=['parameterized_case_dual_product.json','parameterized_case_multilevel.json','parameterized_case_three_product.json']
    results=[];neg=[];witnesses=[];aliases=[]
    evidence=rows(OUT/'parameterized_bom_evidence.csv');indexed={r['parameter_id']:r for r in evidence}
    assert len(indexed)==len(evidence)
    for name in names:
        cfg=json.loads((OUT/name).read_text(encoding='utf-8'));d,earliest=physical(cfg)
        for pointer,value in leaves(cfg):
            r=indexed[name+':'+pointer];assert json.loads(r['value'])==value and r['source_sha256']==sha(OUT/'generate.py')
            assert r['source_type'] in {'E_RESEARCHER_DESIGN','D_ENGINEERING_DERIVED_FROM_DESIGN'}
        assert sum(1 for k in indexed if k.startswith(name+':'))==sum(1 for _ in leaves(cfg))
        w=witness(cfg);witnesses.append(w)
        classes=defaultdict(list)
        for s in d['scenarios']:
            key=hashlib.sha256(json.dumps(s['capacity'],sort_keys=True).encode()).hexdigest();classes[key].append(s['id'])
        aliases.extend(dict(case_id=cfg['case_id'],rhs_sha=k,scenario_ids=json.dumps(v),alias_count=len(v)) for k,v in classes.items())
        results.append(dict(case_id=cfg['case_id'],schema=True,atom_balance=True,reachability=True,storage=True,
          time_and_PRE_quota=True,budget=True,units=True,numeric_traceability=True,
          states=len(d['states']),activities=len(d['activities']),scenarios=len(d['scenarios']),integer_RHS_classes=len(classes),
          protective_witness_deliveries=w['complete_orders_delivered'],claim_limit='GIVEN_WITNESS_NOT_OPTIMAL_VALUE_OR_EMPIRICAL_EFFECT'))
        def reject(label,mutate):
            bad=copy.deepcopy(cfg);mutate(bad)
            try:physical(bad)
            except (AssertionError,ValueError,KeyError):neg.append(dict(case_id=cfg['case_id'],test=label,rejected=True));return
            raise AssertionError('invalid candidate accepted: '+label)
        reject('BTO_PRE_assembly',lambda b:next(a for a in b['instance']['activities'] if a['kind']=='ASSEMBLY').update(phase='PRE'))
        reject('atom_creation',lambda b:next(a for a in b['instance']['activities'] if a['id'].startswith('pre_') and a['kind']=='PRODUCTION')['inputs'].update({'G':999}))
        reject('missing_budget',lambda b:b['instance'].pop('budget'))
        reject('negative_capacity',lambda b:b['instance']['nodes'][0].update(capacity=-1))
        reject('risk_increases_capacity',lambda b:next(iter(b['instance']['scenarios'][0]['capacity'].values())).update({'1':999999}))
        reject('zero_physical_volume',lambda b:b['instance']['states'][0].update(volume=0))
        reject('insufficient_state_bound',lambda b:b['instance']['states'][0].update(bound=0))
        reject('PRE_window_too_short',lambda b:b['instance'].update(W=0))
    table('evidence/static_case_checks.csv',results);table('evidence/negative_validation_tests.csv',neg)
    table('evidence/risk_integer_aliases.csv',aliases);dump('evidence/protective_schedule_certificates.json',witnesses)
    # Read only original historical manifest, scoped frozen core and inherited P0 files.
    history=rows(ORIGINAL/'docs/b1_p1_prototype/history_before_sha256.csv')
    mismatches=[r['path'] for r in history if not Path(r['path']).is_file() or sha(Path(r['path']))!=r['sha256']]
    core=json.loads((ROOT/'docs/b1_r_integrated_research_audit/frozen_physical_core_identity.json').read_text(encoding='utf-8'))
    corebad=[r['path'] for r in core['core_files'] if sha(ROOT/r['path'])!=r['sha256']]
    assert sha(ROOT/'docs/b1_architecture_refinement/02_refined_complete_model.md')==core['math_spec_sha256']
    p0bad=[r['path'] for r in rows(ROOT/'docs/b1_r_p0_classification_literature/sha256_manifest.csv') if sha(ROOT/r['path'])!=r['sha256']]
    changed=subprocess.check_output(['git','diff','--name-only','70691e290ba75e713c73567899843f57d62a65b4'],cwd=ROOT,text=True).splitlines()
    untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=ROOT,text=True).splitlines()
    scopebad=[p for p in changed+untracked if not p.startswith('docs/b1_r_dual_case_parameterization/')]
    assert not mismatches and not corebad and not p0bad and not scopebad and len(history)==20884
    assert sha(SOURCE)==EXPECTED
    gate=json.loads((ROOT/'docs/b1_r_p0_classification_literature/p0_readiness_gate.json').read_text(encoding='utf-8'))
    assert gate['CORRECTED_MIXED_ADVANTAGE_COUNT']==4 and not gate['EXECUTION_AUTHORIZED']
    sys.setprofile(None)
    dump('evidence/validation_summary.json',dict(cases=results,negative_tests=len(neg),negative_tests_all_rejected=True,
      numeric_traceability_records=len(evidence),historical_files=len(history),historical_mismatches=mismatches,
      core_files=len(core['core_files']),core_mismatches=corebad,p0_manifest_mismatches=p0bad,scope_violations=scopebad,
      P0_THEORY_UNCHANGED=True,HISTORICAL_FILES_UNCHANGED=True,FROZEN_BTO_CORE_UNCHANGED=True,
      source_unchanged=True,execution_counts=COUNTS,EXECUTION_AUTHORIZED=False,
      validation_scope='STATIC_GIVEN_SCHEDULES_AND_SCHEMA_ONLY; no optimizer/ML/formal experiment',passed=True))
    print('PASS: 3 assigned physical candidates;',len(neg),'negative tests;',len(evidence),'numeric provenance records; history/core/P0 guards')
if __name__=='__main__':main()
