"""No solver, estimator fitting, or writes to existing V1 evidence."""
from pathlib import Path
import json

import pytest

from scenario_agent.diagnostics.intervention_aligned import classify, comparison, read, run


def test_classification_uses_actual_parameters_not_names():
    receipt=[[['receipt','battery-supplier_prod','componment_battery1',66],1]]
    production=[[['capacity','battery-supplier_prod','battery-supplier_inv',61],1]]
    seat=[[['capacity','seat-supplier_inv','zp7',61],1]]
    assert classify(receipt)[0]=='L1_ONLY'
    assert classify(production)[0]=='L2_ONLY'
    assert classify(receipt+production)[0]=='L1_L2_L3_JOINT'
    assert classify(receipt+seat)[0]=='MIXED_INTERVENABLE_EXT'
    assert classify(seat)[0]=='EXT_SEAT'
    assert classify([])[0]=='NOMINAL'
    assert classify([[['capacity','unexpected','node',61],1]])[0]=='OTHER'


def test_external_joint_not_misclassified_as_single_external():
    changes=[[['capacity','engine-supplier_prod','engine-supplier_inv',61],1],
             [['capacity','seat-supplier_inv','zp7',61],1]]
    assert classify(changes)[0]=='OTHER' and classify(changes)[2] is False


def test_ties_reversals_and_vacuous_top3_are_explicit():
    r=comparison({'a':1,'b':2,'c':2},{'a':11,'b':12,'c':12})
    assert r['kendall_tau_b']==pytest.approx(1) and r['rank_reversal_rate']==0
    assert r['top3_jaccard']==1 and r['worst_identity_switch'] is False
    s=comparison({'a':1,'b':2},{'a':2,'b':1})
    assert s['rank_reversal_rate']==1 and s['worst_identity_switch'] is True
    with pytest.raises(ValueError,match='identical complete'):
        comparison({'a':1,'b':2},{'a':1,'c':2})


def test_real_evidence_only_diagnostic_subset(tmp_path):
    root=Path(__file__).resolve().parents[1]
    output=tmp_path/'diagnostic'
    result=run(root,output)
    assert result['aligned_queries']==21 and result['aligned_distinct_policies']==5
    assert result['ranking_groups']==4 and result['ranking_policies']==2
    assert result['unchanged_original_groups']==0
    assert result['RETRAIN_V1_1_WITH_EXISTING_DATA']=='NO_GO'
    assert result['fits']==dict(Ridge=0,GB=0,Pairwise=0)
    assert result['gurobi_calls']==result['formal_ccg_modifications']==0
    assert result['after']['summary']['worst_identity_switch_count']==0
    assert len(read(output/'risk_set_classification.csv'))==40
    assert len(read(output/'X_features_v1_intervention_aligned.csv'))==21
    assert len(read(output/'group_manifest_v1_intervention_aligned.csv'))==33
    labels=read(output/'y_labels_v1_intervention_aligned.csv')
    assert sum(r['diagnostic_is_worst']=='' for r in labels)==9
    assert all(r['diagnostic_status']=='DIAGNOSTIC_ONLY' for r in labels)
    with pytest.raises(ValueError,match='Refuse overwrite'):
        run(root,output)
