"""Static zero-PRE feasibility screening. No scenario is optimized."""
import csv
from pathlib import Path
from prefab_v301.benchmark_c import DATA, load
from prefab_v301.bom_cuts import Resources


def audit():
    rows = []
    for p in sorted(DATA.glob('C-*.json')):
        i = load(p.stem,128).inst
        resource = Resources(i)
        D = resource.demand
        for w in i.scenarios:
            base = resource.first(w,D,0,{})
            joint = resource.first(w,D,0,{},True)
            assert w!='NR' or (not base and not joint)
            c = base or joint
            rows.append((p.stem,w,D,int(base is not None),int(joint is not None),
                         'ZERO_PRE_TARGET_REJECTED' if c else 'UNDECIDED',
                         c.source[1:] if c else '',c.violation(D,0,{}) if c else ''))
    with (Path(__file__).parent/'screen.csv').open('w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow('network scenario demand scalar joint status first_cut violation'.split())
        writer.writerows(rows)
    print(len(rows),sum(r[3] for r in rows),sum(r[4] and not r[3] for r in rows))


if __name__=='__main__':
    audit()
