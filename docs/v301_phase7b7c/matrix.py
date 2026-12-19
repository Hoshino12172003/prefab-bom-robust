"""Gurobi construction only. Inspect actual rows in restricted and full models."""
import gurobipy as gp
from verify_peaks import c,PeakRows
from prefab_v301.lccg import build,Request


def check():
    data = c.load('C-S-01',16)
    engine = PeakRows(data)
    Q = engine.resources.demand
    cuts = []
    for w in data.inst.scenarios:
        row = engine.row(w,Q,{})
        if not row.b:
            cuts.extend([row,engine.row(w,Q-row.violation(Q,0,{}),{})])
    assert cuts and any(row.stock for row in cuts)
    with gp.Env(empty=True) as env:
        env.setParam('OutputFlag',0)
        env.start()
        for panel in [('NR',),tuple(data.inst.scenarios)]:
            d = build(data,Request(panel,(),tuple(cuts)),env)
            try:
                for j,cut in enumerate(cuts):
                    r = d.rows['joint_cut',j]
                    expr = d.model.getRow(r)
                    actual = {expr.getVar(k).index:expr.getCoeff(k) for k in range(expr.size())}
                    want = {d.z.index:cut.z,d.b.index:cut.b}
                    want.update({d.v['I','PRE',0,s].index:v for s,v in cut.stock})
                    assert actual=={k:v for k,v in want.items() if v}
                    assert r.Sense=='>' and r.RHS==cut.rhs
                print(len(panel),len(cuts),d.model.NumVars,d.model.NumConstrs)
            finally:
                d.model.dispose()


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    check()
