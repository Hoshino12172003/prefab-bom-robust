"""Only Gate 1 execution; the shipped authorization remains false."""
import argparse
import json
from pathlib import Path
from .execution import execute_authorized,code_identity
from .ledger import Gate1Controller,GateStopped,file_hash,inspect_status,verify_result_archive
from .synthetic import build_case


def verify_protocol(root,path):
    root=Path(root).resolve();p=json.loads(Path(path).read_text(encoding='utf-8'))
    if p['stage']!='GATE_1' or p['max_optimize_calls']!=44 or len(p['tasks'])!=12 or len(p['calls'])!=44:
        raise GateStopped('only frozen12-task44-call Gate 1 is supported')
    if p['code_sha256']!=code_identity():raise GateStopped('code identity mismatch')
    for item in p['inputs']:
        source=(root/item['path']).resolve()
        if not source.is_relative_to(root) or not source.is_file() or file_hash(source)!=item['sha256']:
            raise GateStopped('frozen input hash mismatch: '+item['path'])
    for task in p['tasks']:
        model=build_case(json.loads((root/task['case_file']).read_text(encoding='utf-8')))
        if model.fingerprint()!=task['model_sha256']:raise GateStopped('frozen model identity mismatch')
    return p


def run_gate1(root,protocol_path,authorization_path,run_directory,resume=False,stop_after_tasks=None,executor=None):
    root=Path(root).resolve();protocol=verify_protocol(root,protocol_path)
    if stop_after_tasks is not None and (type(stop_after_tasks) is not int or not 1<=stop_after_tasks<=12):
        raise GateStopped('stop_after_tasks must be1..12; cannot expand stage')
    execute=execute_authorized if executor is None else executor
    completed_this_run=0
    with Gate1Controller(root,protocol_path,authorization_path,run_directory,resume=resume) as controller:
        if controller.state['done']:return controller.status()
        for task in protocol['tasks']:
            if task['id'] in controller.state['completed']:continue
            case=json.loads((root/task['case_file']).read_text(encoding='utf-8'));model=build_case(case)
            controller.begin_task(task['id'],model)
            output=controller.run_root/'tasks'/task['id']
            result=execute(model,authorization_path,output,root/task['instance_protocol_file'],controller=controller,task_id=task['id'])
            marker=verify_result_archive(output,len(task['call_ids']))
            if marker['mathematical_status']!=result['status']:raise GateStopped('result/completion status differs')
            controller.finish_task(task['id'],output/'result.json')
            completed_this_run+=1
            if stop_after_tasks is not None and completed_this_run>=stop_after_tasks and not controller.state['done']:
                controller.pause();break
        return controller.status()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('command',choices=('dry-run','run','status'))
    parser.add_argument('--root',type=Path,default=Path.cwd())
    parser.add_argument('--protocol',type=Path,required=True)
    parser.add_argument('--authorization',type=Path)
    parser.add_argument('--run-directory',type=Path)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--stop-after-tasks',type=int)
    args=parser.parse_args()
    if args.command=='status':
        if args.run_directory is None:parser.error('status requires --run-directory')
        result=inspect_status(args.protocol,args.run_directory)
    elif args.command=='dry-run':
        p=verify_protocol(args.root,args.protocol)
        authorized=json.loads(args.authorization.read_text(encoding='utf-8'))['execution_authorized'] if args.authorization else False
        result=dict(stage='GATE_1',instances=len(p['tasks']),planned_optimize_limit=44,execution_authorized=authorized,
                    Gurobi_initializations=0,optimize_calls=0,automatic_gate2=False)
    else:
        if args.authorization is None or args.run_directory is None:parser.error('run requires independent authorization and run directory')
        result=run_gate1(args.root,args.protocol,args.authorization,args.run_directory,args.resume,args.stop_after_tasks)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
