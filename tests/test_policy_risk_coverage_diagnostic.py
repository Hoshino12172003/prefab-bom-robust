from pathlib import Path
import pytest

from scenario_agent.diagnostics.policy_risk_coverage import pair_diagnostic,run
from scenario_agent.diagnostics.intervention_aligned import read


def test_strict_and_tie_categories_are_separate():
    row,witness=pair_diagnostic([1,2,2],[3,1,2])
    assert row['strict_reversal_count']==2 and row['tie_to_strict']==1
    assert row['comparable_pair_count']==2 and row['rank_reversal_rate']==1
    assert len(witness)==2 and row['disjoint_worst_set_switch']
    reverse,_=pair_diagnostic([3,1,2],[1,2,2])
    assert reverse['strict_to_tie']==1


def test_all_ties_have_no_strict_denominator():
    row,_=pair_diagnostic([1,1,1],[2,2,2])
    assert row['rank_reversal_rate'] is None and row['kendall_tau_b'] is None
    assert row['unchanged_tie']==3 and row['worst_set_jaccard']==1


def test_restore_all_archived_certificates(tmp_path):
    root=Path(__file__).resolve().parents[1]
    r=run(root,tmp_path/'diagnostic')
    assert r['counts']==dict(core=420,overlap=60,total=480,battery=60,nominal=20,policies=20,policy_pairs=190,witnesses=19)
    assert r['gurobi_calls']==r['ml_model_fits']==r['formal_ccg_modifications']==r['existing_v1_modifications']==0
    inventory=read(tmp_path/'diagnostic/historical_exact_label_inventory.csv')
    assert len(inventory)==480
    assert sum(v['partition']=='CORE_420' for v in inventory)==420
    assert sum(v['partition']=='OVERLAP_60' for v in inventory)==60
    rows=read(tmp_path/'diagnostic/battery_only_policy_scenario_matrix.csv')
    assert len(rows)==20
    highest=next(v for v in rows if v['policy_id']=='K1073_C')
    assert highest['Q_L1']=='27498' and highest['Q_L2']=='27492' and highest['worst_risk_family']=='L2'
    assert sum(v['worst_risk_family']=='L1' for v in rows)==19
    with pytest.raises(ValueError,match='Refuse overwrite'):run(root,tmp_path/'diagnostic')
