from prefab_auto_economics.identify import C,S,domains,plans,budgets,score


def test_domain():
    assert domains((0,0,0))==[0,1,2,3]
    assert domains((0,0,1))==[2,3]
    assert domains((1,1,0))==[3,4]
    assert domains((1,1,1))==[3,4]
    assert len(set(plans()))==24804


def test_thresholds():
    b=budgets()
    for key in ('37R','37I','37F','36R1I'):
        assert (b[key]-b[key+'-tick'])*S==1
    assert C[0]<C[1]<C[2]


def test_location_counterexample():
    calendar=[(0,0,0,1,1,1 if t==0 else 0,1) for t in range(65)]
    assert score((0,0,1),calendar)==(84000,0,0)
    assert score((0,1,0),calendar)==(83999,1,0)
    assert score((1,0,0),calendar)==(83999,2,0)
