"""Stage-separated versioned execution. No automatic next stage."""
import argparse
import json
from pathlib import Path
from .protocols import verify,model_for,ROOT,OUT,freeze
from .ledger import StageController,verify_result_archive
from .execution import execute_authorized


def run(stage,authorization,run_directory,resume=False,stop_after_tasks=None,executor=None):
    path=OUT/(stage.lower()+'_protocol.json');p=verify(path);execute=executor or execute_authorized
    count=0
    with StageController(ROOT,path,authorization,run_directory,resume=resume) as controller:
        if controller.state['done']:return controller.status()
        for task in p['tasks']:
            if task['id'] in controller.state['completed']:continue
            model=model_for(task);controller.begin_task(task['id'],model)
            folder=controller.run_root/'tasks'/task['id']
            execute(model,authorization,folder,ROOT/task['instance_protocol_file'],controller=controller,task_id=task['id'])
            verify_result_archive(folder,len(task['call_ids']))
            controller.finish_task(task['id'],folder/'result.json');count+=1
            if stop_after_tasks and count>=stop_after_tasks and not controller.state['done']:
                controller.pause();break
        return controller.status()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['freeze','dry-run','run'])
    parser.add_argument('--stage',choices=['GATE2','T3']);parser.add_argument('--authorization',type=Path)
    parser.add_argument('--run-directory',type=Path);parser.add_argument('--resume',action='store_true')
    parser.add_argument('--stop-after-tasks',type=int);a=parser.parse_args()
    if a.command=='freeze':freeze();return
    if not a.stage:parser.error('--stage required')
    if a.command=='dry-run':
        p=verify(OUT/(a.stage.lower()+'_protocol.json'))
        result=dict(stage=a.stage,tasks=len(p['tasks']),calls=len(p['calls']),solver_initializations=0,optimize_calls=0)
    else:
        if not a.authorization or not a.run_directory:parser.error('authorization and run-directory required')
        result=run(a.stage,a.authorization,a.run_directory,a.resume,a.stop_after_tasks)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
