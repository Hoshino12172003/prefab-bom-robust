"""Same-input, same-method threshold reuse from previous native decisions."""
import json
from replay import BASE

for n in (32,64,128):
    for method in ('G','G+D+R+J'):
        seen = {}
        total = hits = exact = 0
        with (BASE/f'C-S-01-R{n}'/method/'events.jsonl').open() as f:
            for line in f:
                e = json.loads(line).get('event',{})
                if e.get('event')=='request':
                    t = e['task']
                if e.get('event')!='response' or t['fixed'] is None:
                    continue
                total += 1
                history = seen.setdefault(str([t['fixed'],t['tracks']]),[])
                z,b = t['target']
                exact += any((a,d)==(z,b) for a,d,s in history)
                if any((a>=z and d<=b if s==2 else a<=z and d>=b) for a,d,s in history):
                    hits += 1
                else:
                    history.append((z,b,e['status']))
        print(n,method,total,exact,hits)
