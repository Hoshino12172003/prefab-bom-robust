"""Deadline bounds on a single trajectory. No optimization dependency."""
from itertools import accumulate


def bounds(due, supply, total, z=None):
    gap = [d-a for d,a in zip(due,supply,strict=True)]
    lower = [max(0,h) for h in gap]
    missed = list(accumulate(lower,max))
    ceiling = total-missed[-1]
    if z is None:
        z = ceiling
    # Signed future shortage, never clip surplus at zero.
    future = list(accumulate(reversed(gap),max))[::-1]
    a = gap.index(max(gap))
    def term(t,h):
        return max(lower[t], missed[t]+h+z-total)
    return (ceiling,sum(lower),
            sum(term(t,gap[a]) if t<=a else lower[t] for t in range(len(gap))),
            sum(term(t,h) for t,h in enumerate(future)))


def cascade(row, caps, stock, days):
    """C generator only. Relax variants and omit specific inputs after stage 0."""
    pools = [list(accumulate(caps['FINAL']))]
    for j,r in enumerate(row['branches']):
        u,t = f'U{j}',f'T{j}'
        def pool(n):
            return sum(stock.get((n,f'{tag}{j}'),0) for tag in 'GAB')
        def modules(n,h):
            return sum(stock.get((n,f'M{j}-{tag}-{h}'),0) for tag in 'AB')
        def advance(inflow, resource, lag, init):
            out = [init]*len(days)
            used = 0
            for d in days:
                used = min(inflow[d], used+caps[resource][d])
                if d+lag<len(days):
                    out[d+lag] += used
            return out
        raw = list(accumulate(caps[f'S{j}'],initial=pool(u)))[1:]
        raw = advance(raw,f'I{j}',r['upstream'],pool(t))
        stream = [v//(1+r['common']) for v in raw]
        for h in range(r['stages']):
            stream = advance(stream,f'P{j}.{h}',1,modules(t,h))
        pools.append(advance(stream,f'T{j}',r['downstream'],modules('OEM',h)))
    return list(map(min,zip(*pools)))
