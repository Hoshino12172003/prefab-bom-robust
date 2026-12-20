from itertools import product
from screen import project, overlap_cut

if __name__=='__main__':
    dedicated = ((-1,{'A':1}),(-1,{'B':1}))
    units = dict(A=1,B=1,G=1)
    assert all(project([r],1,units)==2 for r in dedicated)
    assert project(dedicated,1,units)==1
    shared = ((-1,{'A':1,'G':1}),(-1,{'B':1,'G':1}))
    assert project(shared,1,units)==2
    assert overlap_cut(*[r[-1] for r in shared],1,units)==(1,dict(A=0,B=0,G=1))
    assert project(shared,1,dict(units,G=0)) is None
    count = 0
    for ca,cb,cg,cap in product(range(1,4),range(1,4),range(1,4),range(7)):
        e = dict(A=ca,B=cb,G=cg)
        for p in (shared,dedicated):
            limit = project(p,cap,e)
            rhs,coef = overlap_cut(p[0][-1],p[1][-1],cap,e)
            for a,b,g in product(range(cap+1),repeat=3):
                if ca*a+cb*b+cg*g>cap:
                    continue
                # Each disruption leaves one baseline vehicle and one exposed line.
                z = 1+min(a,b)+(g if p==shared else 0)
                assert z<=limit
                assert 2*z-2<=rhs+coef.get('G',0)*g
                count += 1
    print(count,'feasible policy checks passed')
