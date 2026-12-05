"""Preserve original delivery bytes; audit legitimate source changes explicitly."""
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def snapshot():
    def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT).decode('utf-8','replace').rstrip('\r\n')
    return dict(branch=git('branch','--show-current'),HEAD=git('rev-parse','HEAD'),
                status=git('-c','core.quotepath=false','status','--porcelain','--untracked-files=all'))


def save(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':
    mode=sys.argv[1];original=ROOT/'docs/b1_p1_prototype'
    if mode=='before':
        assert not (OUT/'baseline_identity.json').exists()
        rows=list(csv.DictReader((original/'sha256_manifest.csv').open(encoding='utf-8-sig')))
        assert len(rows)==193 and all(sha(ROOT/r['path'])==r['sha256'] for r in rows)
        backup=OUT/'original_code';backup.mkdir()
        for path in (ROOT/'src/prefab_b1_p1').glob('*.py'):
            shutil.copyfile(path,backup/path.name)
        shutil.copyfile(original/'sha256_manifest.csv',OUT/'original_delivery_manifest.csv')
        protected={r['path'] for r in csv.DictReader((original/'history_before_sha256.csv').open(encoding='utf-8-sig'))}
        assert all(str(p) not in protected for p in (ROOT/'src/prefab_b1_p1').glob('*.py'))
        preserved=[p for p in (ROOT/'docs/b1_p1_independent_acceptance').rglob('*') if p.is_file() and '__pycache__' not in p.parts]
        preserved.extend([original/'sha256_manifest.csv',original/'validation_task_manifest.json',original/'execution_authorization.json'])
        preserved.extend((original/'synthetic_instances').glob('*.json'));preserved.extend((original/'protocols').glob('*.json'))
        preserved.extend((ROOT/'docs/b1_architecture_refinement').glob('*.md'))
        save('preserved_inputs.json',[dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p)) for p in sorted(set(preserved))])
        save('baseline_identity.json',dict(Git=snapshot(),original_delivery_entries=193,
            original_code_identity=json.loads((original/'validation_task_manifest.json').read_text(encoding='utf-8'))['code_sha256'],
            original_manifest_sha256=sha(original/'sha256_manifest.csv'),mathematical_spec='B1R.01-B1R.39',
            baseline_is_uncommitted_worktree=True,original_code_backed_up=True))
        print('verified193; backed up10 source files; preserved inputs recorded')
    elif mode=='after':
        before=json.loads((OUT/'preserved_inputs.json').read_text(encoding='utf-8'))
        changed=[r['path'] for r in before if sha(ROOT/r['path'])!=r['sha256']];assert not changed,changed
        history=list(csv.DictReader((original/'history_before_sha256.csv').open(encoding='utf-8-sig')))
        bad=[r['path'] for r in history if not Path(r['path']).is_file() or sha(Path(r['path']))!=r['sha256']]
        mapping=[]
        for r in csv.DictReader((OUT/'original_delivery_manifest.csv').open(encoding='utf-8-sig')):
            path=ROOT/r['path'];new=sha(path)
            if new!=r['sha256']:
                archived=OUT/'original_code'/path.name
                assert path.parent==ROOT/'src/prefab_b1_p1' and sha(archived)==r['sha256'],r['path']
                mapping.append(dict(path=r['path'],before_sha256=r['sha256'],after_sha256=new,
                                    original_archive=archived.relative_to(ROOT).as_posix(),change_type='AUTHORIZED_TARGETED_SOURCE_REPAIR'))
        with (OUT/'source_change_mapping.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=['path','before_sha256','after_sha256','original_archive','change_type']);w.writeheader();w.writerows(mapping)
        save('historical_integrity.json',dict(historical_files=len(history),historical_mismatches=bad,
            preserved_input_mismatches=changed,original193_manifest_unchanged=True,
            authorized_source_changes=mapping,all_original193_payloads_unchanged_or_archived=True,Git_after=snapshot()))
        print(json.dumps(dict(historical_files=len(history),mismatches=bad,authorized_changes=len(mapping))));assert not bad
    else:raise ValueError(mode)
