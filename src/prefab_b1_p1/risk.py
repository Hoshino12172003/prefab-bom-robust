"""Small exact finite images of predeclared common-source events, not fitted risks."""
from fractions import Fraction as F
from itertools import product
import hashlib
import json
import math
from .schema import integer, rational, exact_keys


def damage(event, day):
    start = event['onset']; duration = event['duration']; severity = rational(event['severity'])
    if day < start:
        return F(0)
    if day < start + duration:
        return severity
    recovery_index = day - start - duration
    recovery = event['recovery']
    return severity * (1 - rational(recovery[recovery_index])) if recovery_index < len(recovery) else F(0)


def effective_identity(scenario):
    # Includes complete floor-function coefficients, not Q at any observed policy.
    raw = {k: {a: {b:str(F(c)) for b,c in profile.items()} for a,profile in scenario[k].items()}
           for k in ('capacity','release')}
    raw['history_delay']=scenario['history_delay']
    return hashlib.sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest()


def deduplicate(scenarios):
    representatives = {}; aliases = []
    for omega in scenarios:
        key = effective_identity(omega)
        if key not in representatives:
            representatives[key] = omega
        aliases.append(dict(scenario_id=omega['id'], representative_id=representatives[key]['id'], effective_sha256=key))
    return list(representatives.values()), aliases


def generate_scenarios(instance, design):
    """Exact enumeration; Gamma is optional event weight, never a probability."""
    exact_keys(design,'events incidence Gamma incompatible_pairs nominal_release lock_delay history_delay')
    events = design['events']; resources = {r['id']: r for r in instance['resources']}
    states = {s['id']: s for s in instance['states']}; lots = {l['id']: l for l in instance['history']}
    if len(events) > 12 or len({e['id'] for e in events}) != len(events):
        raise ValueError('small unique finite catalog required')
    for e in events:
        exact_keys(e,'id source onset duration severity recovery weight interfaces')
        integer(e['onset']); integer(e['duration'], 1)
        if not 0 <= rational(e['severity']) <= 1 or rational(e['weight']) <= 0:
            raise ValueError('risk severity/weight')
        rr = [rational(v) for v in e['recovery']]
        if rr != sorted(rr) or any(not 0 <= v <= 1 for v in rr):
            raise ValueError('recovery must be cumulative')
        if set(e['interfaces']) - set('SPDHL'):
            raise ValueError('unknown physical risk interface')
    ids={e['id'] for e in events};sources={e['source'] for e in events}
    if design['Gamma'] is not None and rational(design['Gamma'])<0:
        raise ValueError('negative event budget')
    if any(not set(pair)<=ids for pair in design['incompatible_pairs']):
        raise ValueError('unknown incompatible event')
    for h, mapping in design['incidence'].items():
        if h not in resources or not set(mapping)<=sources or any(not 0 <= rational(v) <= 1 for v in mapping.values()):
            raise ValueError('invalid source-resource incidence')
    nominal = design['nominal_release']
    if set(nominal) != {s for s, v in states.items() if v['locked']}:
        raise ValueError('all and only locked cohorts require nominal release')
    for profile in nominal.values():
        if set(profile)!={str(t) for t in range(instance['H']+1)}:
            raise ValueError('complete nominal cumulative profile required')
        values=[rational(profile[str(t)]) for t in range(instance['H']+1)]
        if values!=sorted(values) or any(not 0<=v<=1 for v in values):
            raise ValueError('invalid nominal cumulative profile')
    for s, data in design['lock_delay'].items():
        exact_keys(data,'resource by_event')
        if s not in nominal or data['resource'] not in resources or not set(data['by_event'])<=ids:
            raise ValueError('lock interface not qualified')
        for lag in data['by_event'].values():
            integer(lag)
    for l, data in design['history_delay'].items():
        exact_keys(data,'resource by_event')
        if l not in lots or data['resource'] not in resources or not set(data['by_event'])<=ids:
            raise ValueError('history delay interface not qualified')
        for lag in data['by_event'].values():
            integer(lag)
    result = []
    for selection in product((0, 1), repeat=len(events)):
        active = [e for e, yes in zip(events, selection) if yes]
        if len({e['source'] for e in active}) != len(active):
            continue
        if design['Gamma'] is not None and sum((rational(e['weight']) for e in active), F(0)) > rational(design['Gamma']):
            continue
        ids = {e['id'] for e in active}
        if any(set(pair) <= ids for pair in design['incompatible_pairs']):
            continue
        omega = dict(id='NR' if not active else '+'.join(sorted(ids)), capacity={}, release={}, history_delay={})
        for h, r in resources.items():
            omega['capacity'][h] = {}
            for day, cap in r['post'].items():
                factor = min([F(1), *(1 - rational(design['incidence'].get(h, {}).get(e['source'], 0)) * damage(e, int(day))
                                      for e in active if r['interface'] in e['interfaces'])])
                omega['capacity'][h][day] = math.floor(rational(cap) * factor)
        for l in lots:
            data = design['history_delay'].get(l)
            delays = [0]
            if data:
                for e in active:
                    if 'H' in e['interfaces']:
                        association = rational(design['incidence'].get(data['resource'], {}).get(e['source'], 0))
                        if not association and data['by_event'].get(e['id'], 0):
                            raise ValueError('unassociated history delay')
                        # by_event is already an evidence-tagged effective integer lag.
                        delays.append(data['by_event'].get(e['id'], 0))
            omega['history_delay'][l] = max(delays)
        for s, rho in nominal.items():
            arrivals = []; previous_time = -1
            data = design['lock_delay'].get(s)
            for j in range(instance['H'] + 1):
                lag = max([0, *(math.ceil(data['by_event'].get(e['id'], 0) *
                                         rational(design['incidence'].get(data['resource'], {}).get(e['source'], 0)) * damage(e, j))
                                  for e in active if data and 'L' in e['interfaces'])])
                previous_time = max(previous_time, j + lag)
                arrivals.append((previous_time, rational(rho[str(j)])))
            omega['release'][s] = {str(t): str(max([F(0), *(value for arrival, value in arrivals if arrival <= t)]))
                                   for t in range(instance['H'] + 1)}
        result.append(omega)
    if not result:
        raise ValueError('empty legal risk image')
    return deduplicate(result)
