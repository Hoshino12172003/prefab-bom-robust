"""Cross-check cuts (6)-(8) with PRE, two resources, delivery dates and observed stock."""
from itertools import product
from pathlib import Path
import json

from check import check


def verify():
    feasible = rows = rejected = 0
    for x,g,h in product(range(3),repeat=3):
        # X pre-completed module embodies (2,1); A requires one module, B takes (1,2).
        # Module may serve A only. Additional stock on day two.
        def capacity(t):
            return (g+2*(t>=2),h+2*(t>=2))
        due = [0,1]
        recipe = [(2,1),(1,2)]
        for dates in product(range(4), repeat=2):
            if any(sum(a[r] for i,a in enumerate(recipe) if dates[i]<=t and (i or x==0))
                   >capacity(t)[r] for t,r in product(range(3),range(2))):
                continue
            feasible += 1
            late = sum(v>d for v,d in zip(dates,due))
            bd = sum(max(0,v-d) for v,d in zip(dates,due))
            for div,lam,mu in product((1,2,3),(0,1,2),(0,1)):
                p = [[0]*3 for _ in due]
                rhs = 0
                up = lambda v: -(-v//div)
                for t,r in product(range(3),range(2)):
                    demand = sum(a[r] for i,a in enumerate(recipe) if due[i]<=t)
                    weight = 1+t+r
                    rhs += weight*(up(demand-capacity(t)[r])-x*up(recipe[0][r]))
                    for i,a in enumerate(recipe):
                        if due[i]<=t:
                            p[i][t] += weight*up(a[r])
                k = sum(max(sum(p[i][d:v])-lam*(v>d)-mu*(v-d) for v in range(d,4))
                        for i,d in enumerate(due))
                check(lam*late+mu*bd+k>=rhs)
                rows += 1
                rejected += k<rhs
    return dict(feasible_ledgers=feasible,cut_checks=rows,zero_loss_threshold_rejections=rejected)


if __name__=='__main__':
    result = verify()
    print(result)
    (Path(__file__).parent/'embedded.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
