"""Phase 7B-1. Deterministic POST capacity panels. No solver."""
import csv

import json
import sys
from dataclasses import replace
from fractions import Fraction
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'docs/v301_phase7b1'
sys.path.insert(0, str(ROOT/'docs/v301_phase6a5'))
import periodic
from prefab_v301.adapter import Scenario, fingerprint
from prefab_v301.verification import validate_instance

# loss in quarters, duration, recovery days, shape
PROFILES = {'MED': (1,4,2,'linear'), 'HIGH': (3,7,2,'linear'),
            'STOP': (4,3,0,'step'), 'LONG': (2,14,7,'linear'),
            'SLOW': (3,4,7,'quadratic'), 'FAST': (4,1,2,'front')}
DAYS = (3,8,0,7,14,21,28,35,6,13,20,27,34,41)


def capacity(q, age, profile):
    loss, duration, recovery, shape = PROFILES[profile]
    if age < 0 or age >= duration + recovery:
        return q
    u = Fraction(max(0, age-duration+1), recovery+1)
    if shape == 'quadratic':
        u = u*u
    elif shape == 'front':
        u = 1-(1-u)**2
    return int(q*(1-Fraction(loss,4)*(1-u)))


def dominates(hard, easy):
    # Sparse (resource, day) -> positive loss. Same nominal calendar.
    return all(hard.get(key, 0) >= n for key,n in easy.items())


def reduce_panel(panel, losses):
    reps, aliases = {}, {}
    for w in panel:
        key = tuple(sorted(losses[w].items()))
        aliases[w] = reps.setdefault(key,w)
    keep, proof = [], {}
    for w in sorted(reps.values(), key=lambda i:-sum(losses[i].values())):
        parent = next((p for p in keep if dominates(losses[p],losses[w])), None)
        if parent is None:
            keep.append(w)
        else:
            proof[w] = parent
    return aliases, proof, keep


def catalog(b):
    if b.experiment_sha256 != '5edfc83ee465ec9377d8f1bfc071ab4c656f094de2ec6dfe30a7dd2e69c90942':
        raise ValueError('requires Phase 6A-5 periodic V2')
    caps = b.post_nominal_caps
    resources = sorted(caps)
    sources = {f'R{i:02}':(r,) for i,r in enumerate(resources)}
    for part in ('battery','seat'):
        node = part+'-supplier_trans'
        sources['SITE_'+part] = ('BUY@'+node,node+'->'+part+'-supplier_prod')
    events, panels = {}, {'U7':list(b.scenarios)}
    for w,s in b.scenarios.items():
        if w == 'NR':
            continue
        r, = [r for r in caps if caps[r]!=s.post_caps[r]]
        events[w] = (f'R{resources.index(r):02}',8 if w.startswith('T') else 3,w.split('_')[1])
    def event(source,t,p):
        name = f'{source}_{t}_{p}'
        events[name] = (source,t,p)
        return name
    for name,days,profiles in [('S',[3],2),('M',DAYS[:3],2),('L',DAYS[:8],3),('XL',DAYS,6)]:
        panels[name] = panels['U7']+[event(r,t,p) for r in [s for s in sources if len(sources[s])==1]
                                      for t in days for p in list(PROFILES)[:profiles]]
    panels['BAT'] = [w for w in panels['XL'] if w=='NR' or 'battery' in sources[events[w][0]][0]]
    # A single incident per resource. Site incidents consume one event token.
    atoms = [event(r,t,'HIGH') for r in sources for t in (3,14)]
    panels['G1'] = ['NR']+atoms
    panels['G2'] = panels['G1']+['+'.join((i,j)) for i,j in combinations(atoms,2)
                    if set(sources[events[i][0]]).isdisjoint(sources[events[j][0]])]
    losses = {'NR':{}}
    for w,(r,t,p) in events.items():
        losses[w] = {(a,d):q-capacity(q,d-t,p) for a in sources[r]
                     for d,q in enumerate(caps[a]) if capacity(q,d-t,p)<q}
    for w in panels['G2']:
        if '+' in w:
            a,c = w.split('+')
            losses[w] = losses[a] | losses[c]
    return sources,events,panels,losses


def scenario(b,w,loss):
    caps = dict(b.post_nominal_caps)
    for r in {r for r,d in loss}:
        caps[r] = tuple(x-loss.get((r,d),0) for d,x in enumerate(caps[r]))
    return Scenario(w,fingerprint(caps),() if w=='NR' else tuple(w.split('+')),caps)


def instance(b,name,mode='unique'):
    _,_,panels,losses = catalog(b)
    alias,_,keep = reduce_panel(panels[name],losses)
    ids = {'all':panels[name],'unique':list(dict.fromkeys(alias.values())),'frontier':keep}[mode]
    scenarios = {w:scenario(b,w,losses[w]) for w in ids}
    key = fingerprint([b.experiment_sha256,name,mode,[(w,s.rhs_sha256) for w,s in scenarios.items()]])
    result = replace(b,experiment_id=f'7B1-{name}-{mode}',experiment_sha256=key,scenarios=scenarios)
    validate_instance(result)
    return result


def save(name,columns,rows):
    with (OUT/name).open('w',encoding='utf8',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(columns.split())
        writer.writerows(rows)


def main():
    b = periodic.build()[1]
    sources,events,panels,losses = catalog(b)
    # Reverse lead distances from order-specific assembly states.
    dist = {o.shipment:0 for o in b.orders.values()}
    for _ in range(len(b.activities)):
        before = dict(dist)
        for a in b.activities.values():
            tail = min(dist.get(s,9999) for s,q in a.outputs)
            for s,q in a.inputs:
                dist[s] = min(dist.get(s,9999),tail+a.lead)
        if before == dist:
            break
    path = {}
    for a in b.activities.values():
        for r,q in a.uses:
            path[r] = min(path.get(r,9999),a.lead+min(dist[s] for s,n in a.outputs))
    save('sources.csv','source resource unit active_days min_to_car',
         ((s,r,b.resource_units[r],sum(q>0 for q in b.post_nominal_caps[r]),path[r])
          for s,rs in sources.items() for r in rs))
    save('events.csv','id source onset profile loss_quarters duration recovery shape',
         ((w,s,t,p,*PROFILES[p]) for w,(s,t,p) in events.items()))
    save('losses.csv','id resource day lost_units',
         ((w,r,d,n) for w in events for (r,d),n in sorted(losses[w].items())))
    hashes = {w:scenario(b,w,l).rhs_sha256 for w,l in losses.items()}
    if any(scenario(b,w,losses[w])!=s for w,s in b.scenarios.items()):
        raise ValueError('U7 drift')
    rows,counts = [],[]
    for name,ids in panels.items():
        alias,proof,keep = reduce_panel(ids,losses)
        unique = len(set(alias.values()))
        counts.append((name,len(ids),sum(not losses[w] and w!='NR' for w in ids),
                       unique,len(proof),len(keep),7241480*unique//7,7241480*len(keep)//7))
        for w in ids:
            rep = alias[w]
            early = min((d+path[r] for r,d in losses[w]),default=None)
            rows.append((name,w,hashes[w],rep,proof.get(rep,rep),early,
                         early is not None and early<=max(o.due for o in b.orders.values())))
    save('panels.csv','panel id rhs_sha256 representative retained_harder earliest_car possible_otd_path',rows)
    save('sizes.csv','panel raw no_effect_ex_NR unique dominated frontier var_proxy_unique var_proxy_frontier',counts)
    (OUT/'protocol.json').write_text(json.dumps(dict(execution_authorized=False,
        baseline='9505355edce061a095873309c3ed2d1a7dd080fa',instance=b.experiment_sha256,
        nominal=b.post_nominal_caps,profiles=PROFILES,days=DAYS,gamma=[1,2],
        resources='POST start capacity only',clock='START',design='SYNTHETIC_STRESS'),
        indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    main()
