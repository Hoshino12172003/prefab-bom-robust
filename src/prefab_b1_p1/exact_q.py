"""Fixed-complete-first-stage, single-scenario Q specifications and mockable audit.

No SDK import or live solver entry. Robust achieved service is never an exact Q.
"""
from copy import deepcopy
from fractions import Fraction as F
import hashlib
import json
from .direct import build_direct
from .execution import certify,scaled
from .linear import Expr


def identity(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,default=str).encode()).hexdigest()


def _pre_rows(model):
    prefixes=('pre_balance|','terminal|','resource|PRE|','quota|','stockcap|PRE|','nodecap|PRE|','fixed_policy|')
    return [(n,e,s) for n,e,s in model.rows if n=='budget' or n.startswith(prefixes)]


def _pre_signature(model):
    return identity(dict(variables={n:v for n,v in model.variables.items() if v['stage']=='PRE'},
        rows=[dict(name=n,sense=s,terms={k:str(v) for k,v in e.terms.items()},constant=str(e.constant))
              for n,e,s in _pre_rows(model)]))


def first_stage_policy(model,decisions,source_identity):
    """Require every PRE column (q,J,X), not merely terminal inventory."""
    names={n for n,v in model.variables.items() if v['stage']=='PRE'}
    if not isinstance(decisions,dict) or set(decisions)!=names:
        raise ValueError('complete and only first-stage q/J/X decisions required')
    if not source_identity:
        raise ValueError('explicit fixed-policy source identity required')
    for n,value in decisions.items():
        if type(value) is not int or not 0<=value<=F(model.variables[n]['ub']):
            raise ValueError('invalid exact first-stage quantity: '+n)
    for n,e,s in _pre_rows(model):
        value=e.value(decisions)
        if value!=0 if s=='=' else value>0:
            raise ValueError('fixed first-stage constraint: '+n)
    policy=dict(contract='B1-P1-R1-FULL-PRE',source_instance_sha256=identity(model.context['instance']),
        first_stage_formulation_sha256=_pre_signature(model),decisions=dict(decisions),
        source_identity=deepcopy(source_identity),policy_is_not_a_Q_certificate=True)
    policy['policy_id']=identity(policy)
    return policy


def build_exact_q(instance,policy,scenario_id):
    """Same physical/budget contract, all PRE fixed, exactly one recourse scenario."""
    supplied={k:v for k,v in policy.items() if k!='policy_id'}
    if policy.get('policy_id')!=identity(supplied):raise ValueError('fixed-policy identity mismatch')
    base=build_direct(instance)
    checked=first_stage_policy(base,policy['decisions'],policy['source_identity'])
    if checked!=policy:raise ValueError('policy belongs to a different model/first-stage contract')
    selected=[w for w in instance['scenarios'] if w['id']==scenario_id]
    if len(selected)!=1:raise ValueError('exactly one known frozen scenario required')
    one=deepcopy(instance);one['scenarios']=deepcopy(selected)
    model=build_direct(one)
    if _pre_signature(model)!=policy['first_stage_formulation_sha256']:
        raise ValueError('scenario selection changed first-stage formulation')
    for name,value in policy['decisions'].items():
        model.row('fixed_pre|'+name,Expr({name:F(1)}),'=',value)
    model.objectives=[('max',model.context['services'][scenario_id])]
    model.metadata.update(purpose='EXACT_Q_FIXED_FULL_PRE_SINGLE_SCENARIO',
        source_instance_sha256=policy['source_instance_sha256'],fixed_policy_id=policy['policy_id'],
        scenario_id=scenario_id,scenario_sha256=identity(selected[0]),
        service_value_source='UNSOLVED_EXACT_Q_SPECIFICATION',statistics=model.statistics())
    return model


def evaluate_with_session(model,session,sink=lambda record:None,expected_Q=None):
    """One independent max-service solve; tests inject a non-SDK session."""
    if model.metadata.get('purpose')!='EXACT_Q_FIXED_FULL_PRE_SINGLE_SCENARIO' or len(model.objectives)!=1:
        raise ValueError('requires fixed-full-PRE single-scenario Q specification')
    sense,expr=model.objectives[0]
    if sense!='max':raise ValueError('Q must maximize independent scenario service')
    record=session.solve(sense,scaled(expr));sink(record)
    result=dict(policy_id=model.metadata['fixed_policy_id'],scenario_id=model.metadata['scenario_id'],
        model_sha256=model.fingerprint(),Q_exact=None,value_source='UNCERTIFIED_SCENARIO_EVALUATION',raw_record=record)
    if record['status']=='INFEASIBLE':
        if record.get('values') or record.get('solution_count',0):raise ValueError('infeasible result contains a solution')
        result.update(status='FIXED_FIRST_STAGE_RECOURSE_INFEASIBLE',value_source='INFEASIBLE_NOT_ZERO_SERVICE')
        if expected_Q is not None:raise ValueError('unexpected infeasible fixed-policy recourse')
        return result
    if record['status']!='OPTIMAL':
        result['status']='UNCERTIFIED_'+record['status'];return result
    value,values=certify(model,record,expr)
    if expected_Q is not None and value!=F(expected_Q):raise ValueError('exact Q reference mismatch')
    result.update(status='EXACT_Q_CERTIFIED',Q_exact=str(value),value_source='INDEPENDENT_FIXED_PRE_SCENARIO_OPTIMUM',
                  witness=values,certificate=dict(original_rational_rows='PASS',fixed_full_PRE='PASS',
                  optimal_status=True,objective_bound_match=True,gap=0))
    return result
