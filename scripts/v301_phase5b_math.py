"""Independent capacity requirements and exact projection. No model import."""
from itertools import product
from fractions import Fraction


def certificate(k, policy):
    options = []
    for g,a,b in product(range(5),repeat=3):
        n = g+a+b
        if n>4 or (policy=="P1" and a+b) or (policy=="P2" and g) or (
                policy=="P3" and min(g,a+b)==0):
            continue
        # One open final line through day 2, both open on day 3.
        timely = min(a,b)+min(g,k)
        bd = 6*(8-n)+n-timely
        options.append((-timely,bd,20*n+8*(a+b)))
    z,b,c = min(options)
    return -z,b,c


def verify():
    checked = strict = peak_checks = 0
    for n in range(31):
        h = n//2
        # Invert the service requirement: two dedicated deficits must fit.
        table = []
        for k in range(36):
            by_g = []
            for g in range(n+1):
                v = max(t for t in range(n+1) if 2*max(0,t-min(g,k))<=n-g)
                if v!=min(g,k)+(n-g)//2:
                    raise ValueError((n,k,g))
                by_g.append(v)
            table.append((max(by_g), max(by_g[1:n],default=-1)))
        for d in range(31):
            gains = []
            for k,(o,m) in enumerate(table):
                z = min(d,o)
                pure = min(d,max(h,min(n,k)))
                wins = min(d,m)>pure
                if z!=min(d,n,(n+k)//2) or wins!=(2-n%2<=k<=n-2 and d>max(k,h)):
                    raise ValueError((n,d,k))
                strict += wins
                checked += 1
                if k<=n:
                    gains.append(z-pure)
            if n>=2:
                peak = min((n+1)//4,max(0,d-h))
                lo,hi = (0,n) if peak==0 else (2*(h+peak)-n,min(n-2*peak,d-peak))
                if max(gains)!=peak or [k for k,x in enumerate(gains) if x==peak]!=list(range(lo,hi+1)):
                    raise ValueError((n,d,gains))
                peak_checks += 1
    return dict(checked=checked,strict=strict,peak_sets=peak_checks,
                example_relative=str(Fraction(2-1,1)),mismatches=0)
