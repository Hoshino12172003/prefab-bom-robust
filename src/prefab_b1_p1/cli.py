"""Reproducible inspection and hard-gated future small-instance execution."""
import argparse
import json
from pathlib import Path
from .synthetic import build_case
from .execution import code_identity, execute_authorized


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('command',choices=('dry-run','execute'))
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--case')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    manifest=json.loads((args.directory/'validation_task_manifest.json').read_text(encoding='utf-8'))
    import hashlib
    for row in manifest['input_sha256']:
        p=args.directory/row['path']
        if hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']:
            raise ValueError('frozen small-instance input hash mismatch: '+row['path'])
    if manifest['code_sha256']!=code_identity():raise ValueError('code identity changed; re-review required')
    if args.command=='dry-run':
        print(json.dumps(dict(status='READY_FOR_REVIEW_NO_OPTIMIZATION',tasks=len(manifest['tasks']),
            optimize_calls=0,Gurobi_initializations=0,authorization=json.loads((args.directory/'execution_authorization.json').read_text(encoding='utf-8'))['execution_authorized'],
            proposed_max_calls=manifest['total_call_budget']),indent=2));return
    if not args.case or args.output is None:parser.error('execute requires --case and --output')
    task=next(t for t in manifest['tasks'] if t['id']==args.case)
    case=json.loads((args.directory/task['case_file']).read_text(encoding='utf-8'))
    model=build_case(case)
    if model.fingerprint()!=task['model_sha256']:raise ValueError('model identity mismatch')
    execute_authorized(model,args.directory/'execution_authorization.json',args.output,args.directory/task['protocol_file'])


if __name__=='__main__':main()
