"""Matrix and controller tests only. Never advance a native request past its first yield."""
from unittest.mock import patch
from fractions import Fraction
from pilot import old, a, design, load


def controller(data):
    i = data.inst
    Q = sum(o.quantity for o in i.orders.values())
    evaluate,_ = a.compile_bound(i)
    w = next(w for w in i.scenarios if evaluate(w,{})[0]<Q)
    probe = a.lccg.Request((w,),(),(),(),(Q,Q*len(i.post_days)))
    master = a.lccg.Request((w,),(),())

    def stub(*args):
        assert (yield probe)==(None,None)
        yield master

    with patch.object(a.candidate,'progress',stub):
        for arm in ('BA','BScreen'):
            events = []
            q = next(a.progress(data,arm,events.append))
            assert q.fixed is None and bool(q.cuts)==(arm=='BA')
            assert sum(e['event']=='availability_reject' for e in events)==1
    with patch.object(a.candidate,'progress',lambda *args:iter([a.replace(probe,target=(0,Q*len(i.post_days)))])):
        assert next(a.progress(data,'BA',lambda e:None)).fixed==()
    c = a.integer_row(w,('OTD',[1],Fraction(-3,2),{'s':Fraction(1,3)}))
    assert (c.z,c.rhs,c.stock)==(-6,-9,(('s',2),))
    assert c.violation(2,0,{'s':1})==1


if __name__=='__main__':
    assert __debug__
    with old.gp.Env(empty=True) as env:
        env.setParam('LogToConsole',0)
        env.start()
        for row in design()['panels']:
            data = load(row)
            controller(data)
            sizes = {}
            for arm in row['order']:
                events = []
                gen = a.requests(data,arm,env,events.append)
                try:
                    model = next(gen)
                    assert model.Status==1
                    sizes[arm] = model.NumVars,model.NumConstrs,model.NumNZs
                    assert events[-1]['event']=='request'
                finally:
                    gen.close()
            assert sizes['B']==sizes['BScreen']
            count = len(next(a.progress(data,'DA',lambda e:None)).cuts)
            for base in ('D','B'):
                x,y = sizes[base],sizes[base+'A']
                assert x[0]==y[0] and y[1]-x[1]==count>0 and y[2]>x[2]
            print(row['name'],sizes,flush=True)
