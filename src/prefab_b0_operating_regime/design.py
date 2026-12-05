"""Deterministic, solver-neutral design and complete free-timing PRE witnesses."""
from fractions import Fraction as F
from prefab_b0_parametric.schema import Policy
from prefab_b0_parametric.preparation import jit_plan, replay, cost_ledger
from prefab_b0_parametric.direct import build_direct
from prefab_b0_mechanism.execution.task_model import task_inputs
from prefab_b0_mechanism.case_adapter import fix_preparation, identity


def tasks_and_policies(template, demand):
    tasks, designs = [], {}
    def task(tid, config, scenarios, kind, source=None, priority=1):
        t = dict(task_id=tid, kind=kind, model='P1_FIXED_ALL_PRE' if source else 'P1',
                 config=config, scenario_ids=scenarios, first_stage_source=(source+'::fixed_preparation') if source else None,
                 maximum_optimizer_calls=1 if source else 12, number_of_scenarios=len(scenarios),
                 lexicographic_calls=0 if source else 2, R0_range_calls=0,
                 R1_range_calls=0 if source else 6, R1_aggregate_range_calls=0 if source else 4,
                 priority=priority, environment_id='D0_C108' if not source else designs[source]['environment_id'])
        tasks.append(t)
    for label, support in [('CELL','Cell_only'),('T1','T1_only'),('OEM','OEM_only')]:
        config=dict(template['config'],C=108,support=support)
        task('C108_'+label,config,list(template['scenario_ids']),'OPTIMIZE')
    # Levels are boundary costs for the unchanged D0 material quota, not budget multiples.
    for label,x,support in [('CELL',(215,0,0),'Cell_only'),('T1',(0,215,0),'T1_only'),('OEM',(0,0,215),'OEM_only')]:
        price=F(sum(x))+F(1,4)*(x[1]+x[2])+F(1,10)*x[2]
        config=dict(template['config'],B=str(price),support=support)
        designs['DB_'+label]=dict(policy=list(x),config=config,environment_id='DB_'+label,source_category='DESIGNED_EXPERIMENTAL_FACTOR',selection='BOUNDARY_QUANTITY_215_CANONICAL_JIT_BEFORE_RISK_RESULTS')
    # Joint DB/DR envelope uses the demand ceiling as a designated preparation quota.
    # It changes neither normal operating supply nor the original risk catalogue.
    budget=F(27,20)*demand
    for label,x,support in [('CELL',(demand,0,0),'Cell_only'),('T1',(0,demand,0),'T1_only'),('OEM',(0,0,demand),'OEM_only')]:
        config=dict(template['config'],S=demand,C=demand,F=demand,B=str(budget),support=support)
        designs['DBDR_'+label]=dict(policy=list(x),config=config,environment_id='DB_DR_COMMON_DEMAND_ENVELOPE',source_category='DESIGNED_EXPERIMENTAL_FACTOR',selection='COMMON_DEMAND_CEILING_3003_CANONICAL_JIT_BEFORE_RISK_RESULTS')
    for source,definition in designs.items():
        for tag,scenario in [('NR','NR'),('L2','L2_S3_LONG_GRADUAL'),('L3','L3_S3_LONG_GRADUAL')]:
            task(source+'__'+tag,definition['config'],[scenario],'FIXED_PREPARATION_EVALUATION',source,2 if source.startswith('DB_') else 3)
    assert len(tasks)==21 and sum(t['maximum_optimizer_calls'] for t in tasks)==54
    return tasks,designs


def build(case, task, source=None):
    pre,costs,profiles,mode,context=task_inputs(case,task)
    direct=build_direct(case.network,profiles,pre,costs,mode)
    if source is not None:
        fix_preparation(direct,source['preparation_values'])
        context['fixed_source_sha256']=identity(source)
    return direct.model,context


def preparation_source(case, template, policy_id, definition):
    task=dict(template,model='P1_FIXED_ALL_PRE',config=definition['config'],scenario_ids=['NR'])
    pre,costs,profiles,mode,context=task_inputs(case,task)
    direct=build_direct(case.network,profiles,pre,costs,mode)
    prepared=replay(pre,jit_plan(Policy(*definition['policy'])))
    ledger=cost_ledger(costs,'P1',prepared)
    assert ledger['total']<=pre.budget
    values={k:0 for k,v in direct.model.variables.items() if v['stage']=='PRE' and k!='Z'}
    values.update(zip(('x_C','x_T','x_O'),definition['policy']))
    for kind,events in zip(('u','p','f'),jit_plan(Policy(*definition['policy'])).mappings()):
        for t,q in events.items():values[f'pre|{kind}|{t}']=q
    for t,state in prepared.states.items():
        for key,q in state.items():values[f'pre|{key}|{t}']=q
        for item,b in zip(('componment_battery1','componment_battery2','componment_battery3'),(10,6,4)):
            values[f'pre_component|{item}|{t}']=b*state['C']
    for key,q in prepared.exposure.items():values['H_'+key]=q
    assert set(values)=={k for k,v in direct.model.variables.items() if v['stage']=='PRE' and k!='Z'}
    return dict(task_id=policy_id,preparation_values=values,selection=definition['selection'],
                certification_status='EXACT_REPLAY_BUDGET_FEASIBLE;FULL_INDEPENDENT_CERTIFICATE_ON_EACH_NATIVE_WITNESS',
                exact_cost=str(ledger['total']),ledger={k:str(v) for k,v in ledger.items()},
                environment_id=definition['environment_id'],config=definition['config'])
