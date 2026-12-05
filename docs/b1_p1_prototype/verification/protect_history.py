"""Record and compare existing files. Never invoke application or solver code."""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1]


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def snapshot():
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=ROOT).decode('utf-8', 'replace').rstrip('\r\n')
    return dict(branch=git('branch', '--show-current'), head=git('rev-parse', 'HEAD'),
                status_porcelain=git('-c', 'core.quotepath=false', 'status', '--porcelain', '--untracked-files=all'),
                tracked_diff=git('diff', '--name-only'), uncommitted_is_frozen=False)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'before':
        paths = set()
        with (ROOT / 'docs/b1_architecture_refinement/protected_input_sha256.csv').open(encoding='utf-8-sig') as f:
            paths.update(Path(row['path']) for row in csv.DictReader(f))
        for folder in ('docs/b1_architecture_refinement', 'docs/b1_automotive_network_architecture'):
            paths.update(p for p in (ROOT / folder).rglob('*') if p.is_file())
        paths.update(ROOT.glob('B1_architecture*review.zip*'))
        target = OUT / 'history_before_sha256.csv'
        with target.open('x', encoding='utf-8', newline='') as f:
            writer = csv.writer(f); writer.writerow(['path', 'sha256'])
            for p in sorted(paths):
                writer.writerow([str(p), digest(p)])
        (OUT / 'git_before.json').write_text(json.dumps(snapshot(), ensure_ascii=False, indent=2), encoding='utf-8')
        print('snapshotted', len(paths), 'existing files')
    elif mode == 'after':
        with (OUT / 'history_before_sha256.csv').open(encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        changed = [r['path'] for r in rows if not Path(r['path']).is_file() or digest(Path(r['path'])) != r['sha256']]
        result = dict(checked=len(rows), changed=changed, passed=not changed)
        (OUT / 'history_integrity_after.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        (OUT / 'git_after.json').write_text(json.dumps(snapshot(), ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(result)); sys.exit(bool(changed))
    else:
        raise ValueError(mode)
