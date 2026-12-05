"""Read-only delivery, checkpoint, authorization and SHA256 verification; no solver."""
import csv
import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / 'docs'
HERE = Path(__file__).resolve().parent
REQUEST = Path('<USER_HOME>/.codex/attachments/9bfc933d-2305-4363-864c-3db54df33c40/已粘贴的文本.txt')


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


@lru_cache(maxsize=None)
def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def verify():
    request = REQUEST.read_text(encoding='utf-8-sig')
    output_section = request.split('三十五、')[1].split('三十六、')[0]
    folders = re.findall(r'docs/(phase22_b0_[a-z0-9_]+)/', output_section)
    blocks = re.split(r'目录[A-D]：', output_section)[1:]
    assert len(folders) == len(blocks) == 4
    delivery_files = []
    for folder, block in zip(folders, blocks):
        for filename in re.findall(r'^\s*\d+\.\s*([A-Za-z0-9_]+\.(?:md|csv|json))', block, re.M):
            path = DOC / folder / filename
            assert path.is_file() and path.stat().st_size > 0, path
            delivery_files.append(path)
    assert len(delivery_files) == 66
    decision = load(HERE / 'integrated_mechanism_decision.json')
    required = re.findall(r'^([A-Z][A-Z0-9_]+):', request.split('三十六、')[1].split('三十七、')[0], re.M)
    for key in required:
        assert set(('judgment', 'evidence_source', 'scope', 'limitations', 'counterexample', 'next_required_task')) <= decision[key].keys(), key
    a = DOC / folders[0]
    b = DOC / folders[1]
    protected = 0
    for register in (a / 'protected_input_sha256.csv', b / 'protected_batch2_execution_sha256.csv'):
        for row in rows(register):
            assert digest(Path(row['path'])) == row['sha256'], row['path']
            protected += 1
    checks = stages = 0
    for folder, grant_file, expected in ((a, 'batch2_scoped_authorization.json', 36), (b, 'risk_exposure_authorization.json', 56)):
        assert load(folder / grant_file)['execution_authorized'] is False
        evidence = load(folder / 'execution_evidence.json')
        assert evidence['error'] is None and evidence['calls'] == expected
        state = load(folder / 'run_identity.json')
        for path, sha in state.get('code', state.get('engineering_code', {})).items():
            assert digest(ROOT / path) == sha, path
        assert not any(p.is_file() for p in Path(state['stage_root']).rglob('*'))
        for path in Path(evidence['runroot']).glob('*.checkpoint.json'):
            checkpoint = load(path)
            payload = checkpoint['payload']
            identity = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
            assert checkpoint['sha256'] == identity, path
            assert payload['status'] == 'CERTIFIED', path
            for artifact, sha in payload['artifact_sha256'].items():
                assert digest(Path(artifact)) == sha, artifact
            result = load(Path(payload['result_file']))
            assert result['native_optimize_invocations'] == len(result['records'])
            checks += 1
            stages += len(result['records'])
    accounting = load(b / 'risk_exposure_pilot_decision.json')['execution_counts']
    assert sum(accounting['actual_categories'].values()) == 56
    assert sum(int(r['actual_calls']) for r in rows(b / 'optimization_budget_accounting.csv')) == 56
    entries = rows(HERE / 'sha256_manifest.csv')
    assert len(entries) == len({r['path'] for r in entries})
    for row in entries:
        assert digest(ROOT / row['path']) == row['sha256'], row['path']
    return dict(status='PASS', required_files=len(delivery_files), required_decision_fields=len(required), protected_register_entries_verified=protected, current_run_certified_checkpoints=checks, checkpoint_stage_records=stages, delivery_sha256_entries_verified=len(entries), batch2_new_optimize_calls=36, risk_exposure_new_optimize_calls=56, diagnostic_unused_call_allowance=4, both_grants_closed=True, staging_directories_empty=True, verifier_solver_calls=0)


if __name__ == '__main__':
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
