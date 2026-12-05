from pathlib import Path
import pytest
from scenario_agent.diagnostics.phase32p_recovery import transitions,run
from scenario_agent.diagnostics.intervention_aligned import read


def test_ties_are_not_reversals_and_regret_keeps_tied_choice_interval():
    r,w=transitions({'L1':1,'L2':1,'L3':2},{'L1':3,'L2':1,'L3':2})
    assert r['tie_transitions']==1 and r['strict_reversal_count']==1
    assert r['worst_regret_min']==0 and r['worst_regret_max']==2
    assert len(w)==1


def test_no_strict_pairs_preserves_na():
    r,_=transitions({'L1':1,'L2':1},{'L1':2,'L2':2})
    assert r['reversal_rate'] is None and r['tau_b'] is None


def test_archived_recovery_never_requires_estimator_or_solver(tmp_path):
    r=run(Path(__file__).resolve().parents[1],tmp_path/'diagnostic')
    c=r['counts']
    assert c['run_jsons']==148 and c['C_calls']==378
    assert c['B_calls']>0 and c['conflicts']==0 and c['unique_policy_rhs']<c['exact_calls']
    assert r['Gurobi_calls']==r['ML_fits']==r['existing_V1_modifications']==0
    rows=read(tmp_path/'diagnostic/exact_label_provenance.csv')
    assert len(rows)==c['exact_calls']
    assert all(row['category'] in ('B','C') and row['master_aware_training_eligible']=='False' for row in rows)
    assert len(read(tmp_path/'diagnostic/policy_rhs_coverage_matrix.csv'))==c['distinct_policies']*c['battery_rhs']
    assert all(row['actual_disruption_loss']=='' for row in read(tmp_path/'diagnostic/risk_activation_summary.csv') if row['NR_missing']=='True')
    with pytest.raises(ValueError,match='Refuse overwrite'):run(Path.cwd(),tmp_path/'diagnostic')
