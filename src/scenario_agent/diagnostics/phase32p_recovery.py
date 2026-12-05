"""Read archived exact recourse certificates; no solver, training, or model execution."""
from collections import Counter,defaultdict
from fractions import Fraction as F
from itertools import combinations
import argparse,json,re
from pathlib import Path
import numpy as np
from scipy.stats import kendalltau

from .intervention_aligned import check,read,digest,write_csv,write_json,classify
from ..portable import portable_replay_root
from ..v3_feature_extractor import load_standardized_v3

PHASE='artifacts/v3_phase32p_20261111_224834'
STATUS='DIAGNOSTIC_ONLY'


def transitions(a,b):
    keys=sorted(a);check(set(a)==set(b) and len(keys)>=2,'Unequal/incomplete ranking menus')
    strict=reverse=ties=0;witness=[]
    for i,j in combinations(keys,2):
        x=a[i]-a[j];y=b[i]-b[j]
        if x and y:strict+=1
        if x*y<0:reverse+=1;witness.append((i,j,a[i],a[j],b[i],b[j]))
        if bool(x)!=bool(y):ties+=1
    wa={k for k in keys if a[k]==min(a.values())};wb={k for k in keys if b[k]==min(b.values())}
    tau=float(kendalltau([a[k] for k in keys],[b[k] for k in keys]).statistic)
    # Cross-policy regret of choosing from the other policy's tied worst set: report interval.
    regret=[b[k]-min(b.values()) for k in wa]
    gaps=lambda q:sorted(set(q.values()))[1]-min(q.values()) if len(set(q.values()))>1 else 0
    return dict(strict_reversal_count=reverse,comparable_pairs=strict,reversal_rate=reverse/strict if strict else None,
        tie_transitions=ties,tau_b=tau if np.isfinite(tau) else None,worst_set_change=wa!=wb,disjoint_switch=not bool(wa&wb),
        worst_regret_min=min(regret),worst_regret_max=max(regret),gap_p=gaps(a),gap_q=gaps(b),
        near_tie_p=gaps(a)<=1,near_tie_q=gaps(b)<=1),witness


def run(root,output=None):
    root=Path(root).resolve();base=root/PHASE
    out=Path(output) if output else root/'docs/scenario_agent_v1/phase32p_label_recovery_diagnostic'
    check(not out.exists(),'Refuse overwrite')
    protected=[p for d in (root/'experiments/scenario_agent_v1/data',root/'experiments/scenario_agent_v1/training/v1',root/'docs/scenario_agent_v1') for p in d.rglob('*') if p.is_file()]
    protected+=list((root/'src').glob('prefab*/**/*.py'));before={p:digest(p) for p in protected}
    sources={};inventory=[]
    def record(p):
        p=Path(p);sources[str(p.relative_to(root))]=digest(p);return p
    manifest={r['path']:r['sha256'] for r in read(record(base/'sha256_manifest.csv'))}
    def certfile(p):
        record(p);check(manifest.get(p.relative_to(root).as_posix())==digest(p),'SHA certificate conflict: '+str(p));return p
    grid=json.loads(certfile(base/'frozen_policy_grid.json').read_text(encoding='utf-8'))
    check(digest(base/'frozen_policy_grid.json')==record(base/'frozen_policy_grid.sha256').read_text().strip(),'Frozen grid pin conflict')
    for p in sorted(base.rglob('*')):
        if p.is_file():
            rel=p.relative_to(root).as_posix()
            if rel in manifest:certfile(p)
            inventory.append(dict(source_file=rel,bytes=p.stat().st_size,
                in_manifest=rel in manifest,role='LOG' if p.suffix=='.log' else 'RUN_JSON' if p.parent.name=='runs' else 'SOURCE' if p.suffix=='.py' else 'SUMMARY_OR_DEFINITION',diagnostic_status=STATUS))
    for name in ('grid.py','run_grid.py','assemble.py','audit.json','buffer_policy_full_grid.csv','buffer_policy_operational_audit.csv'):
        certfile(base/name)
    # Read-only model data loader executes only hash-pinned pure compilation functions.
    with portable_replay_root(root) as replay:
        network=load_standardized_v3(replay,replay/'experiments/scenario_agent_v1/data/v3')
        nominal={('receipt',*k):v for k,v in network.opening.items()}
        for arc in network.base.network.arcs:
            nominal.update({('capacity',arc.origin,arc.destination,t):v for t,v in arc.capacity.items()})
    feature=json.loads(record(root/'experiments/scenario_agent_v1/data/v3/feature_manifest_v3.json').read_text(encoding='utf-8'))
    for rel,h in feature['pinned_sources'].items():
        # The original design locator is isolated by portable_replay_root, not modified in checkout.
        if rel.endswith('/design.py'):continue
        check(digest(record(root/rel))==h,'V3 code/data version conflict')
    from hashlib import sha256
    compatibility_id='v3-fixed-recourse-'+sha256(json.dumps(dict(xlsb=feature['source_xlsb_sha256'],sources=feature['pinned_sources'],
        initial_state='historical_t60',periods=[61,74],objective='V3_on_time_count'),sort_keys=True).encode()).hexdigest()
    catalog=[];profiles={};family={};profile_key={};reductions={}
    for r in read(certfile(base/'scenario_effective_profiles.csv')):
        name=r['scenario'];changes=json.loads(r['effective_rhs']);events=json.loads(r['raw_events'])
        import hashlib
        check(hashlib.sha256(json.dumps(changes,separators=(',',':')).encode()).hexdigest()==r['effective_rhs_sha256'],'Effective RHS hash mismatch')
        check(events==grid['scenarios'][name]['events'] and int(r['recovery_steps'])==grid['scenarios'][name]['recovery'],'Profile/grid parameter mismatch')
        cls,resources,aligned,reason=classify(changes);pure=aligned and len(resources)==1
        fam={'L1_ONLY':'L1','L2_ONLY':'L2','L3_ONLY':'L3'}.get(cls,'JOINT' if aligned else 'NOMINAL' if not changes else 'EXTENSION')
        details=[];totals=defaultdict(int)
        for key,value in changes:
            old=nominal[tuple(key)];check(0<=value<old,'Not an actual capacity/receipt reduction')
            details.append(dict(key=key,nominal=old,disrupted=value,reduction=old-value))
            totals[json.dumps(key[:3])]+=old-value
        profile=dict(scenario_id=name,effective_rhs_id=r['effective_rhs_sha256'],affected_resource=json.dumps(sorted(resources)),risk_family=fam,
            intervention_aligned=aligned,raw_events_json=json.dumps(events),onset=json.dumps([e[1] for e in events]),
            severity=json.dumps([e[3] for e in events]),duration=json.dumps([e[2] for e in events]),recovery_steps=int(r['recovery_steps']),
            effective_periods=json.dumps(sorted({key[3] for key,_ in changes})),nominal_and_disrupted_rhs_json=json.dumps(details),
            cumulative_reduction_by_resource_unit_json=json.dumps(totals),source_file=(base/'scenario_effective_profiles.csv').relative_to(root).as_posix(),diagnostic_status=STATUS)
        catalog.append(profile);profiles[name]=profile;family[name]=fam;reductions[name]=details
        if pure:
            e=events[0];profile_key[name]=(e[1],str(F(e[3])),e[2],int(r['recovery_steps']))
    check(len(profiles)==len(grid['scenarios']),'Incomplete risk profile catalog')
    labels=[];excluded=[];runtime_groups=[];ops={};durations=[];cases=[]
    for path in sorted((base/'runs').glob('*.json')):
        d=json.loads(certfile(path).read_text(encoding='utf-8'));case=d['case'];cases.append(case)
        # Actual cost/budget/ablation constraints select x in Master, but do not enter add_recourse_block(x).
        for index,c in enumerate(d.get('solver_calls',[])):
            logname=c.get('log','');filename=Path(logname).stem
            cat='C' if filename.startswith('verify_') else 'B' if filename.startswith('oracle_') else 'E' if filename.startswith(('projection_','support_')) else 'D'
            if cat not in ('B','C'):
                excluded.append(dict(source_file=path.relative_to(root).as_posix(),json_pointer=f'/solver_calls/{index}',category=cat,
                    objective=c.get('objective'),reason='Master robust objective or optimal-set projection/feasibility, not fixed-policy scenario Q',diagnostic_status=STATUS));continue
            if cat=='C':name=filename[len('verify_'):];policy=d.get('policy');iteration=None
            else:
                m=re.fullmatch(r'oracle_(\d+)_(.+)',filename);check(m is not None,'Unknown Oracle log tag')
                iteration=int(m[1]);name=m[2];it=next((it for it in d.get('iterations',[]) if it['iteration']==iteration),None)
                check(it is not None,'Missing historical Oracle policy');policy=it['policy']
            check(policy is not None and name in profiles,'Missing fixed policy or scenario identity')
            exact=c.get('status')==2 and c.get('objective')==c.get('bound') and c.get('gap')==0 and c.get('residual',1)<=1e-7 and c.get('integers')==75810
            check(exact,'Uncertified/full-recourse label: '+logname)
            log=certfile(base/logname);text=log.read_text(encoding='utf-8',errors='replace')
            found=re.findall(r'Best objective ([\deE+.\-]+), best bound ([\deE+.\-]+), gap ([\d.]+)%',text)
            check(found and F(found[-1][0])==c['objective'] and F(found[-1][1])==c['bound'] and F(found[-1][2])==0 and 'Optimal solution found' in text,'Log objective/bound conflict')
            if cat=='C':check(d['verified'][name]==c['objective'],'Verified JSON value conflict')
            cost=sum(F(a)*x for a,x in zip(case['costs'],policy));check(cost<=F(case['budget']),'Fixed policy not feasible for historical case')
            row=dict(source_phase='PHASE32P',category=cat,model_instance_id=compatibility_id,objective_version='V3_on_time_count',
                fixed_policy=json.dumps(policy),policy_id='policy_'+('_'.join(map(str,policy))),scenario_id=name,effective_rhs_id=profiles[name]['effective_rhs_id'],
                risk_family=family[name],intervention_aligned=profiles[name]['intervention_aligned'],Q_exact=int(c['objective']),
                budget=case['budget'],costs_json=json.dumps(case['costs']),ablation=d.get('ablate') or '',case_id=path.stem,
                exact_status=c['status'],bound=c['bound'],gap=c['gap'],residual=c['residual'],runtime_seconds=c['runtime'],
                source_file=path.relative_to(root).as_posix(),json_pointer=f'/solver_calls/{index}',source_sha256=digest(path),
                fixed_policy_pointer='/policy' if cat=='C' else f"/iterations/{d['iterations'].index(it)}/policy",
                source_log=log.relative_to(root).as_posix(),source_log_sha256=digest(log),master_aware_training_eligible=False,
                master_context='iteration record exists; no new pre-call snapshot reconstructed' if cat=='B' else 'NO_MASTER_SNAPSHOT_FOR_FINAL_VERIFY',diagnostic_status=STATUS)
            labels.append(row);durations.append(c['runtime'])
            if cat=='C' and name in d.get('operations',{}):ops[path.stem,name]=d['operations'][name]
        for it in d.get('iterations',[]):
            calls=[r for r in labels if r['case_id']==path.stem and r['category']=='B' and Path(r['source_log']).name.startswith(f"oracle_{it['iteration']:02d}_")]
            complete=set(r['scenario_id'] for r in calls)==set(case['scenarios'])
            runtime_groups.append(dict(case_id=path.stem,group_type='HISTORICAL_ORACLE_DIRECTORY',policy=json.dumps(it['policy']),candidate_count=len(case['scenarios']),complete=complete))
        runtime_groups.append(dict(case_id=path.stem,group_type='HISTORICAL_VERIFY_DIRECTORY',policy=json.dumps(d['policy']),candidate_count=len(case['scenarios']),
                                  complete=set(d.get('verified',{}))==set(case['scenarios'])))
    # Deduplicate only for diagnostics. All original calls remain in provenance output.
    values={};repeat=Counter();aliases=defaultdict(set)
    for r in labels:
        key=(r['model_instance_id'],r['fixed_policy'],r['effective_rhs_id']);repeat[key]+=1;aliases[key].add(r['scenario_id'])
        if key in values:check(values[key]==r['Q_exact'],'Conflicting exact repeated policy/RHS label')
        values[key]=r['Q_exact']
    nominal_rhs=next(p['effective_rhs_id'] for p in catalog if p['risk_family']=='NOMINAL')
    activation=[];mechanisms=[]
    unique_battery={}
    for r in sorted(labels,key=lambda r:r['category']!='C'):
        if not r['intervention_aligned']:continue
        key=(r['model_instance_id'],r['fixed_policy'],r['effective_rhs_id'])
        if key in unique_battery:continue
        nr=values.get((r['model_instance_id'],r['fixed_policy'],nominal_rhs));loss=nr-r['Q_exact'] if nr is not None else None
        check(loss is None or loss>=0,'Disruption improves exact nominal Q: compatibility failure')
        unique_battery[key]=r
        p=profiles[r['scenario_id']]
        activation.append(dict(policy_id=r['policy_id'],fixed_policy=r['fixed_policy'],scenario_id=r['scenario_id'],effective_rhs_id=r['effective_rhs_id'],risk_family=r['risk_family'],
            onset=p['onset'],severity=p['severity'],duration=p['duration'],recovery_steps=p['recovery_steps'],Q_exact=r['Q_exact'],Q_NR=nr,
            scenario_aliases_json=json.dumps(sorted(aliases[key])),
            parameter_aliases_json=json.dumps([{k:profiles[name][k] for k in ('scenario_id','onset','severity','duration','recovery_steps')} for name in sorted(aliases[key])]),
            actual_disruption_loss=loss,demand_shortfall=28000-r['Q_exact'],NR_missing=nr is None,zero_loss=loss==0 if loss is not None else None,
            positive_loss=loss>0 if loss is not None else None,diagnostic_status=STATUS))
        if loss!=0:continue
        nr_ops=ops.get((r['case_id'],'NR')) if r['category']=='C' else None
        slack=[];receipt=[];flow_risk=ops.get((r['case_id'],r['scenario_id'])) if r['category']=='C' else None
        for item in reductions[r['scenario_id']]:
            kind,i,j,t=item['key']
            if nr_ops and kind=='capacity':
                flow=nr_ops['production_transport_assembly_daily'][i+'->'+j][t-61]
                slack.append(dict(period=t,nominal_flow=flow,disrupted_capacity=item['disrupted'],feasible_unchanged=flow<=item['disrupted']))
            if nr_ops and kind=='receipt':
                state=nr_ops['pooled_inventory_and_consumption'].get(i+'|'+j)
                if state:
                    reductions_for_sku={z['key'][3]:z['reduction'] for z in reductions[r['scenario_id']] if z['key'][:3]==item['key'][:3]}
                    corrected=[inv-sum(v for period,v in reductions_for_sku.items() if period<=61+k) for k,inv in enumerate(state['inventory'])]
                    receipt.append(dict(state=i+'|'+j,minimum_counterfactual_inventory=min(corrected),nonnegative=min(corrected)>=0))
        catchup=[]
        if nr_ops and flow_risk:
            arcs={tuple(item['key'][1:3]) for item in reductions[r['scenario_id']] if item['key'][0]=='capacity'}
            for i,j in arcs:
                affected={item['key'][3] for item in reductions[r['scenario_id']] if item['key'][:3]==['capacity',i,j]}
                nr_flow=nr_ops['production_transport_assembly_daily'][i+'->'+j]
                shock_flow=flow_risk['production_transport_assembly_daily'][i+'->'+j]
                deferred=sum(max(nr_flow[t-61]-shock_flow[t-61],0) for t in affected)
                after=sum(max(shock_flow[t-61]-nr_flow[t-61],0) for t in range(max(affected)+1,75))
                catchup.append(dict(arc=i+'->'+j,deferred_during_shock=deferred,excess_flow_after_shock=after,
                                    observed_deferral_and_catchup=deferred>0 and after>0))
        capacity_proof=bool(slack) and all(s['feasible_unchanged'] for s in slack) and not receipt
        tag='NR_PRIMAL_CAPACITY_SLACK_WITNESS' if capacity_proof else 'OBSERVED_RESCHEDULING_AND_CATCHUP_SUPPORT' if any(c['observed_deferral_and_catchup'] for c in catchup) else 'INVENTORY_BALANCE_SUPPORT_ONLY' if receipt and all(z['nonnegative'] for z in receipt) else 'MECHANISM_UNIDENTIFIED'
        mechanisms.append(dict(policy_id=r['policy_id'],scenario_id=r['scenario_id'],effective_rhs_id=r['effective_rhs_id'],mechanism=tag,
            capacity_evidence_json=json.dumps(slack),inventory_evidence_json=json.dumps(receipt),operations_available=nr_ops is not None,
            catchup_evidence_json=json.dumps(catchup),
            other_binding_constraints=json.dumps(flow_risk.get('active_capacity_or_reduced_receipt',[]) if flow_risk else []),
            interpretation='Capacity-only change: archived optimal NR flow satisfies every reduced capacity; unchanged primal remains feasible' if capacity_proof else
                           'Observed stocks or post-shock rescheduling support a feasible explanation only; no unique causal mechanism assigned',diagnostic_status=STATUS))
    # Parameter-matched menus are generated from definitions, before examining Q.
    menus=defaultdict(dict)
    for name,k in profile_key.items():menus[k][family[name]]=profiles[name]['effective_rhs_id']
    menus={k:v for k,v in menus.items() if set(v)=={'L1','L2','L3'}}
    policies=sorted({r['fixed_policy'] for r in labels});battery_rhs=sorted({p['effective_rhs_id'] for p in catalog if p['intervention_aligned']})
    coverage=[];missing=[];complete_by_menu=defaultdict(list)
    for policy in policies:
        p=json.loads(policy);pid='policy_'+'_'.join(map(str,p))
        for rhs in battery_rhs:
            key=(compatibility_id,policy,rhs);present=key in values
            row=dict(policy_id=pid,fixed_policy=policy,effective_rhs_id=rhs,Q_exact=values.get(key),present=present,duplicate_calls=repeat[key],diagnostic_status=STATUS)
            coverage.append(row)
            if not present:missing.append(row)
        for menu,rhs_by_family in menus.items():
            if all((compatibility_id,policy,rhs) in values for rhs in rhs_by_family.values()):
                q={f:values[compatibility_id,policy,rhs] for f,rhs in rhs_by_family.items()}
                complete_by_menu[menu].append((policy,q))
    ranking=[];witness=[]
    # Multiple budgets selecting identical x are NOT different fixed policies.
    domains=defaultdict(set);cost_domains=defaultdict(set)
    for row in labels:
        domains[row['fixed_policy']].add(row['budget'])
        cost_domains[row['fixed_policy']].add((row['budget'],row['costs_json']))
    for menu,group in complete_by_menu.items():
        for (p,a),(q,b) in combinations(group,2):
            m,ws=transitions(a,b);pa=json.loads(p);pb=json.loads(q)
            ranking.append(dict(menu=json.dumps(menu),policy_p=p,policy_q=q,**m,fixed_budget_overlap=json.dumps(sorted(domains[p]&domains[q])),
                fixed_budget_cost_overlap=json.dumps(sorted(cost_domains[p]&cost_domains[q])),
                same_configuration_type=tuple(x>0 for x in pa)==tuple(x>0 for x in pb),
                mixed_vs_single=(sum(x>0 for x in pa)>1)!=(sum(x>0 for x in pb)>1),
                worst_family_change=m['worst_set_change'],diagnostic_status=STATUS))
            for i,j,ai,aj,bi,bj in ws:witness.append(dict(menu=json.dumps(menu),policy_p=p,policy_q=q,risk_i=i,risk_j=j,Q_p_i=ai,Q_p_j=aj,Q_q_i=bi,Q_q_j=bj,diagnostic_status=STATUS))
    pilot_rows=[]
    costs=(F(1),F(27,19),F(297,190))
    pilot_scenarios=['NR']+[f'R{i}_S{s}_D7_ABRUPT' for i in (1,2,3) for s in (25,75)]
    for K in (215,644):
        budget=K*costs[1]
        for form in ('C','T','O','CT','CO','TO','CTO'):
            policy=[int(budget/len(form)/costs[i]) if position in form else 0 for i,position in enumerate('CTO')]
            check(sum(c*x for c,x in zip(costs,policy))<=budget,'Pilot policy budget infeasible')
            for name in pilot_scenarios:
                rhs=profiles[name]['effective_rhs_id'];present=(compatibility_id,json.dumps(policy),rhs) in values
                pilot_rows.append(dict(policy_id=f'K{K}_{form}',fixed_policy=json.dumps(policy),budget=str(budget),scenario_id=name,
                    effective_rhs_id=rhs,phase32p_exact_already_available=present,proposed_new_call=not present,diagnostic_status=STATUS))
    other=other_resources(root,record)
    counts=dict(run_jsons=len(list((base/'runs').glob('*.json'))),raw_profiles=len(profiles),effective_rhs=len({p['effective_rhs_id'] for p in catalog}),
        raw_battery_profiles=sum(p['intervention_aligned'] for p in catalog),battery_rhs=len(battery_rhs),
        pure_battery_joint_profiles=sum(p['risk_family']=='JOINT' for p in catalog),
        B_calls=sum(r['category']=='B' for r in labels),C_calls=sum(r['category']=='C' for r in labels),exact_calls=len(labels),
        unique_policy_rhs=len(values),duplicate_calls=len(labels)-len(values),conflicts=0,distinct_policies=len(policies),mixed_policies=sum(sum(x>0 for x in json.loads(p))>1 for p in policies),
        battery_unique_labels=len(activation),NR_missing=sum(r['NR_missing'] for r in activation),zero_loss=sum(r['zero_loss'] is True for r in activation),positive_loss=sum(r['positive_loss'] is True for r in activation),
        matched_parameter_menus=len(menus),conditional_complete_policy_menus=sum(map(len,complete_by_menu.values())),ranking_pairs=len(ranking),strict_witnesses=len(witness),
        historical_complete_runtime_groups=sum(r['complete'] for r in runtime_groups),missing_battery_cells=len(missing))
    counts.update(pilot_policies=14,pilot_cells=len(pilot_rows),pilot_phase32p_existing_cells=sum(p['phase32p_exact_already_available'] for p in pilot_rows),
                  pilot_missing_after_phase32p_dedup=sum(p['proposed_new_call'] for p in pilot_rows))
    decisions=dict(PHASE32P_RECOVERY='PASS',EXACT_FIXED_POLICY_LABEL_AVAILABILITY='INSUFFICIENT',RISK_PARAMETER_COVERAGE='INSUFFICIENT',
        ZERO_LOSS_MECHANISM='PARTIAL' if any(m['mechanism']!='MECHANISM_UNIDENTIFIED' for m in mechanisms) else 'UNIDENTIFIED',
        POLICY_SCENARIO_CROSS_COVERAGE='INSUFFICIENT',EXISTING_LABEL_EXPANSION='CONDITIONAL',NEW_ORACLE_PILOT='RECOMMENDED',AGENT_RETRAINING='NO_GO_PENDING_PROTOCOL')
    out.mkdir(parents=True)
    write_csv(out/'historical_artifact_inventory.csv',inventory+other)
    write_csv(out/'battery_risk_catalog.csv',catalog)
    write_csv(out/'exact_label_provenance.csv',labels)
    compatible=[dict(category='B/C',eligible=True,count=len(labels),scope='Fixed-policy recourse diagnostics only; not automatic Master-aware training',diagnostic_status=STATUS)]
    compatible += [dict(category=k,eligible=False,count=sum(r['category']==k for r in excluded),scope='Not single-scenario fixed-policy Q',diagnostic_status=STATUS) for k in ('D','E')]
    compatible += [dict(category='A',eligible=True,count=480,scope='Eligible in existing separate 420+60 recovery, not part of Phase32P counts; preserved in prior diagnostic',diagnostic_status=STATUS),
        dict(category='F',eligible=False,count='',scope='LP/analytic results inventoried separately, not labels',diagnostic_status=STATUS),
        dict(category='G',eligible=False,count=len(profiles),scope='Definitions are not additive labels; supported profiles may also have B/C evidence',diagnostic_status=STATUS)]
    write_csv(out/'label_compatibility_audit.csv',compatible)
    write_csv(out/'policy_rhs_coverage_matrix.csv',coverage)
    write_csv(out/'risk_activation_summary.csv',activation)
    parameter_groups=defaultdict(dict)
    for row in activation:
        for alias in json.loads(row['parameter_aliases_json']):
            k=(row['risk_family'],alias['onset'],alias['severity'],alias['duration'],alias['recovery_steps'])
            parameter_groups[k][row['policy_id'],row['effective_rhs_id']]=row
    parameter_activation=[]
    for key,group in sorted(parameter_groups.items()):
        rows=list(group.values());known=[v for v in rows if not v['NR_missing']]
        loss=[v['actual_disruption_loss'] for v in known]
        parameter_activation.append(dict(risk_family=key[0],onset=key[1],severity=key[2],duration=key[3],recovery_steps=key[4],
            observed_policy_rhs=len(rows),NR_missing=len(rows)-len(known),zero_loss_count=sum(v['zero_loss'] for v in known),
            positive_loss_count=sum(v['positive_loss'] for v in known),activation_frequency=sum(v['positive_loss'] for v in known)/len(known) if known else None,
            mean_absolute_disruption_loss=float(np.mean(loss)) if loss else None,max_disruption_loss=max(loss) if loss else None,
            Q_response_range=max(v['Q_exact'] for v in rows)-min(v['Q_exact'] for v in rows),diagnostic_status=STATUS))
    write_csv(out/'risk_activation_by_parameter.csv',parameter_activation)
    write_csv(out/'zero_loss_mechanism_audit.csv',mechanisms)
    write_csv(out/'comparable_rank_reversal_audit.csv',ranking,fields=list(ranking[0]) if ranking else ['menu','policy_p','policy_q','diagnostic_status'])
    write_csv(out/'rank_reversal_witnesses.csv',witness,fields=list(witness[0]) if witness else ['menu','policy_p','policy_q','risk_i','risk_j','Q_p_i','Q_p_j','Q_q_i','Q_q_j','diagnostic_status'])
    write_csv(out/'missing_label_matrix.csv',missing)
    write_csv(out/'historical_runtime_groups.csv',[dict(r,diagnostic_status=STATUS) for r in runtime_groups])
    write_csv(out/'excluded_objectives.csv',excluded)
    write_csv(out/'proposed_pilot_missing_cells.csv',pilot_rows)
    result=dict(diagnostic_status=STATUS,decisions=decisions,counts=counts,menus={str(k):len(v) for k,v in complete_by_menu.items()},
        source_sha256=sources,protected_sha256={str(p.relative_to(root)):h for p,h in before.items()},
        common_recourse_identity=compatibility_id,identity_note='Capital costs/budget/ablation change feasible Master x but not fixed-x recourse; original case metadata retained',
        mechanism_counts=dict(Counter(m['mechanism'] for m in mechanisms)),near_tie_definition='gap between distinct worst values <=1 vehicle; exact worst ties have gap=0; descriptive only',
        Gurobi_calls=0,ML_fits=0,formal_ccg_modifications=0,existing_V1_modifications=0)
    report,pilot=render(result,activation,ranking,durations)
    (out/'phase32p_label_recovery_diagnostic.md').write_text(report,encoding='utf-8')
    (out/'proposed_oracle_pilot_design.md').write_text(pilot,encoding='utf-8')
    check(before=={p:digest(p) for p in before},'Existing protected files changed')
    result['implementation_sha256']=digest(Path(__file__));write_json(out/'audit.json',result)
    write_csv(out/'sha256_manifest.csv',[dict(path=p.name,sha256=digest(p),diagnostic_status=STATUS) for p in sorted(out.iterdir()) if p.is_file()])
    return result


def other_resources(root,record):
    rows=[]
    for folder in sorted((root/'artifacts').glob('v3_*')):
        if folder.name=='v3_phase32p_20261111_224834':continue
        for p in sorted(list(folder.glob('*.csv'))+list(folder.glob('*.json'))):
            if p.name=='sha256_manifest.csv':continue
            rel=p.relative_to(root).as_posix();record(p)
            role='F_LP_OR_ANALYTIC' if any(t in p.name.lower() for t in ('relax','scalar','prefix')) else 'A_PREVIOUS_FIXED_POLICY' if p.name in ('direct_fixed_raw.csv','fixed_policy_multi_bom_service_audit.csv') else 'B_OR_HISTORY_REQUIRES_SEPARATE_CERTIFICATION'
            rows.append(dict(source_file=rel,bytes=p.stat().st_size,in_manifest='',role=role,diagnostic_status=STATUS))
    return rows


def render(r,activation,ranking,durations):
    c=r['counts'];text='# Phase 3.2P历史风险参数与标签恢复审计\n\nDIAGNOSTIC_ONLY；没有拟合、求解或修改正式模型。\n\n'
    for k,v in r['decisions'].items():text+=f'- {k}: **{v}**\n'
    text+='\n## 恢复规模\n\n'+json.dumps(c,ensure_ascii=False,indent=2)+'\n\n'
    text+='仅B/C逐场景固定政策recourse证书进入候选索引。逐项核验JSON与log的status、objective=bound、gap=0、残差≤1e-7、75810整数变量、SHA、policy可行性和实际RHS身份；相关代码由源码和冻结清单证明使用完整整数模型，未执行求解代码。D robust objective、E投影/可行性、F简化递推/LP、G定义不转换成Q。A480条保留在上一阶段独立产物，未与本阶段样本混合。CSV汇总只作交叉来源，不重复算作新标签。\n\n'
    text+='模型兼容性按固定recourse边界处理：同一原始网络、历史t60状态、61–74期、on-time整数目标、buffer保护映射及实际RHS。Master资本成本/预算/禁用buffer不进入给定x后的recourse；仍逐条保留原budget/cost/ablation。不同预算选到相同x不是独立政策。B仅保留真实迭代policy与证书引用，没有生成新Master snapshot、前轮LB、active-set特征；C无对应Master-aware快照。候选标签可供fixed-policy诊断，不自动满足Master-aware训练。\n\n'
    text+='## 风险与别名\n\n名义RHS取已审计标准网络；每一effective RHS从冻结profile读取并核验哈希、实际下降、原参数和受影响period。按实际receipt/capacity键分L1/L2/L3，扩展与混合保留清单而不进入主集。raw_profiles与effective_rhs分别统计；不同duration未触及新的receipt批次时可能别名，不把参数名当成独立冲击。累计损失按资源/SKU单位分列，不把电芯数量和Pack产能直接加总。R1/R2/R3百分比和持续期相同也不等于物理冲击等强；本阶段主要onset64，跨onset/运营环境仍不足。\n\n'
    text+='## 激活与机制\n\n|risk family|unique labels|NR missing|zero loss|positive loss|max loss|Q range|\n|---|---:|---:|---:|---:|---:|---|\n'
    for family in sorted({a['risk_family'] for a in activation}):
        rows=[a for a in activation if a['risk_family']==family];loss=[a['actual_disruption_loss'] for a in rows if a['actual_disruption_loss'] is not None]
        text+=f"|{family}|{len(rows)}|{sum(a['NR_missing'] for a in rows)}|{sum(a['zero_loss'] is True for a in rows)}|{sum(a['positive_loss'] is True for a in rows)}|{max(loss) if loss else 'NA'}|{min(a['Q_exact'] for a in rows)}–{max(a['Q_exact'] for a in rows)}|\n"
    text+='\nLoss=相同recourse模型、同policy的精确NR−Q；缺少NR为NULL，不填零。需求缺口28000−Q另列。激活频率分母仅有NR匹配标签，逐参数与政策原始记录在risk_activation_summary.csv及risk_activation_by_parameter.csv；参数别名保留在parameter_aliases_json，不当独立标签重复计数。\n\n机制证据计数：'+json.dumps(r['mechanism_counts'])+'。容量余量见证要求已认证NR流量满足每一被削减容量，且无receipt变化，因而原NR最优primal在该纯容量冲击下仍可行；此为充分的“无需改变计划即可保持服务”证据，不证明其他解释全不存在。catchup证据逐弧记录受影响时期相对NR少生产/少运输量和结束后相对NR增加的流量，二者均为正才标为观察到延期与追赶；最优排程不唯一，因此仅是支持性机制。receipt的累积库存差也仅为物料平衡支持。其余标MECHANISM_UNIDENTIFIED。未根据零损失推断真实世界风险不重要；时点错位、其他BOM瓶颈记录只能提供线索，不能唯一归因。\n\n'
    text+='## 交叉覆盖与排序\n\n'+json.dumps(r['menus'],ensure_ascii=False,indent=2)+'\n\n'
    text+='上述menu为定义驱动的同onset/severity/duration/recovery三族目录，complete数量是事后条件完整组，绝不等于运行时完整目录。历史Oracle/verify完整目录见historical_runtime_groups.csv；缺失格见missing_label_matrix.csv。一个固定policy在多种参数上的覆盖不等于多个policy相互覆盖。相同RHS别名与重复调用折叠后进行统计，原始调用全保留；没有冲突Q。\n\n'
    text+=f"同参数条件配对{len(ranking)}组，strict reversal witness={c['strict_witnesses']}；这些配对重用相同政策与参数菜单，不是独立实验。near-tie仅作≤1辆描述性标记，gap_p/gap_q保留实际最坏差；worst regret为用p的最坏集合在q选择风险所漏掉的Q差区间。分母无严格可比较对时逆序率为NA，tau未定义为NA。候选3个不报告Recall@3。\n\n"
    text+='固定预算配对仅标明历史case共同预算域，不以不同预算重复优化出来的robust objective冒充固定政策效应。固定policy改变参数可从coverage/activation逐行对照；固定类型跨预算、Mixed vs Single的标记和配对保留，内生政策与上阶段人工固定政策不池化。现有条件配对不构成无偏政策抽样，不能直接证明ML优于Catalog。\n\n'
    text+='## 六个问题与决策依据\n\n1. 可恢复规模按B_calls/C_calls与unique_policy_rhs分别报告，不能把重复调用当独立标签。\n2. 部分零损失有NR容量余量直接见证，部分仅库存支持或完全未识别，因此ZERO_LOSS_MECHANISM=PARTIAL/UNIDENTIFIED而非普遍归因。\n3. 实际翻转见逐条Q证据；缺少足够配对时不从不同policy的单场景Q推导翻转，极小gap单列，不包装成管理收益。\n4. 相比参数目录本身，主要缺口是policy×参数RHS的完整交叉；历史onset和运营实例也单一。SUFFICIENT要求至少覆盖预先定义的全三族参数菜单与政策交叉，不事后以某个成功菜单放宽标准。\n5. 在恢复既有B/C证据后仍存在missing矩阵，新增小pilot建议仅供审查；不是宣布所有缺失都必须现在求解。\n6. 先按proposed_oracle_pilot_design.md冻结规则并扣除已认证重复，再独立授权采集与协议验证。Agent继续NO_GO_PENDING_PROTOCOL。\n\n'
    text+='验收：Gurobi=0，ML fits=0，正式C&CG修改=0，既有V1修改=0。受保护文件哈希保持不变，无自动PR合并。\n'
    median=float(np.median(durations));p90=float(np.quantile(durations,.9))
    pilot=f'''# 候选pilot（DIAGNOSTIC_ONLY，未执行）

保留原始V3网络、历史初始状态与on-time目标，不调整库存/产能制造翻转。使用过去已冻结的成本和budget语义，原始真实网络仍只有一个实例。

预审小pilot：预算K={{215,644}}两档，每档按原design成本和向下取整规则生成C/T/O、CT/CO/TO等资本对分、CTO资本三分，共7政策/预算，14政策。每个buffer资源整数化，剩余预算保留，不因Q筛选政策。包含单位置、双位置和三位置。

风险固定为onset=64，severity={{1/4,3/4}}，duration=7，ABRUPT，每组三族共6单风险，另保留NR，总7 RHS候选（有效别名按实际向量去重）。严重度取现有冻结范围的低/高端点以覆盖范围，不按已观测Q挑选；相同百分比/持续时间仍非相同物理冲击。原始候选98次fixed-policy recourse；逐个14政策×7RHS的缺失格已写入proposed_pilot_missing_cells.csv。Phase32P已有{c['pilot_phase32p_existing_cells']}格，扣重后新增上限{c['pilot_missing_after_phase32p_dedup']}格；上一阶段480条若经统一身份再核验，还可进一步扣重，当前不自动池化。

历史已认证B/C solver runtime中位数={median:.3f}s，P90={p90:.3f}s；98次按中位数串行约{98*median/60:.2f} solver-min、按P90约{98*p90/60:.2f} solver-min，均不包含构建/验证/调度，非承诺。若单次上限沿用180秒，则上限4.9 solver-hours，超限记录不得充当精确标签。此设计仅建议，不运行求解。

在首次pilot后按事前固定的完整率、证书有效率和缺失矩阵评审，不以能否产生翻转或AI是否胜出为通过条件。扩展onset={{61,66}}或duration={{4,11}}应另行预注册；恢复尾窗GRADUAL语义单列核验。派生运营实例须有实际来源与独立实例身份，不能改到“有利于学习”为止。

即使有翻转，也不证明ML超过Catalog-history或C&CG得到加速。禁止用pilot结果反过来删除风险/挑选政策并报告同一测试集优势。
'''
    return text,pilot


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[3]);a=p.parse_args()
    r=run(a.root);print(json.dumps(r['counts'],indent=2))
