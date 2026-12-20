"""Check pinned generator, candidate and historical imports. Does not dispatch."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def verify():
    spec = json.loads((HERE/'freeze.json').read_text())
    if spec['execution_authorized'] is not False:
        raise ValueError('candidate cannot grant execution')
    for k,h in spec['sha256'].items():
        if hashlib.sha256((ROOT/k).read_bytes()).hexdigest()!=h:
            raise ValueError('frozen file drift: '+k)
    from panels import manifest
    if manifest()!=json.loads((HERE/'panels.json').read_text()):
        raise ValueError('input drift')
    print('PASS',len(spec['sha256']),'files and 19 panel identities (U14 registry only)')


if __name__=='__main__':
    verify()
