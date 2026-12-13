"""Integer service projection. Independent of Direct, the adapter and Gurobi."""
from itertools import product


def values(n, d, k):
    if any(type(v) is not int or v < 0 for v in (n, d, k)):
        raise ValueError("nonnegative integers required")
    h = min(n, k)
    mixed = None
    if n >= 2:
        j = max(1, min(k, n-1))
        mixed = min(d, min(j, k)+(n-j)//2)
    return dict(P1=min(d, h), P2=min(d, n//2), P3=mixed,
                OPEN=min(d, n, (n+k)//2))


def grid():
    checked = mismatches = conditional = 0
    first = None
    for n, k in product(range(31), range(36)):
        # Demand truncation commutes with finite maxima. Enumerate untruncated once.
        best = dict(P1=-1, P2=-1, P3=-1, OPEN=-1)
        for g in range(n+1):
            by_g = -1
            for a in range(n-g+1):
                for b in range(n-g-a+1):
                    score = min(a+min(g,k), b+min(g,k))
                    by_g = max(by_g, score)
                    best["OPEN"] = max(best["OPEN"], score)
                    if not a+b:
                        best["P1"] = max(best["P1"], score)
                    if not g:
                        best["P2"] = max(best["P2"], score)
                    if g and a+b:
                        best["P3"] = max(best["P3"], score)
            if by_g != min(g,k)+(n-g)//2:
                raise AssertionError((n,k,g))
        for d in range(31):
            checked += 1
            actual = {p: None if v < 0 else min(v,d) for p,v in best.items()}
            strict = best["P3"] >= 0 and actual["P3"] > max(actual["P1"], actual["P2"])
            condition = 2-n%2 <= k <= n-2 and d > max(k,n//2)
            conditional += strict
            if actual != values(n,d,k) or strict != condition:
                mismatches += 1
                first = first or (n,k,d,actual)
    return dict(checked=checked, mismatches=mismatches, first_failure=first, strict=conditional)
