from pathlib import Path
from fractions import Fraction as F
import json
import pytest

from scenario_agent.diagnostics.oracle_pilot_freeze import make_policies,reuse_status,run
from scenario_agent.diagnostics.intervention_aligned import read


def test_policy_supports_budgets_and_no_flip_target_oversampling():
    rows=make_policies()
    assert len(rows)==14 and {r['K'] for r in rows}=={215,644}
    assert {r['support'] for r in rows}=={'C','T','O','CT','CO','TO','CTO'}
    assert all(F(r['investment'])<=F(r['budget']) for r in rows)
    assert max(r['x_C'] for r in rows)==915


def test_same_Q_different_instance_does_not_allow_reuse():
    old=dict(model_instance_id='different',exact_certified=True,Q_exact=123)
    assert reuse_status([old],'target')==('COMPATIBILITY_BLOCKED',None)
    assert reuse_status([],'target')==('NEW_ORACLE_REQUIRED',None)
    exact=dict(old,model_instance_id='target')
    assert reuse_status([old,exact],'target')[0]=='REUSE_CERTIFIED'


def test_full_static_freeze_remains_unauthorized(tmp_path):
    root=Path(__file__).resolve().parents[1];out=tmp_path/'freeze'
    a=run(root,out)
    c=a['counts'];assert c['matrix_cells']==98 and c['policies']==14 and c['effective_rhs']==7
    assert c['reuse_certified']==7 and c['new_risk_oracles']==79 and c['new_NR_oracles']==12 and c['total_new_solves']==91
    assert c['compatibility_blocked_reuse']==6
    auth=json.loads((out/'execution_authorization.json').read_text(encoding='utf-8'))
    assert auth['execution_authorized'] is False and auth['authorized_queries']==[]
    assert a['Gurobi_calls']==a['ML_fits']==a['formal_ccg_modifications']==a['existing_V1_modifications']==0
    assert len(read(out/'frozen_oracle_query_manifest.csv'))==98
    audited=read(out/'historical_label_reuse_audit.csv')
    assert len({(r['policy_id'],r['scenario_id']) for r in audited})==98
    baseline=read(out/'frozen_catalog_baseline.csv')
    assert len(baseline)==84 and sum(r['recommended']=='True' for r in baseline)==14
    with pytest.raises(ValueError,match='Refuse overwrite'):run(root,out)
