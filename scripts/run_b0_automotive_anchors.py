"""Dry-run by default; real execution needs a separate explicit run grant."""
import argparse
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / "src"))
from prefab_b0_mechanism.execution.queue import run_queue,verify_inputs


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--dry-run",action="store_true")
    parser.add_argument("--execute",action="store_true")
    parser.add_argument("--authorization",type=Path)
    parser.add_argument("--output-dir",type=Path)
    parser.add_argument("--ascii-stage-root",type=Path,default=Path("D:/b0_automotive_logs"))
    parser.add_argument("--resume",action="store_true")
    parser.add_argument("--only",nargs="+")
    args=parser.parse_args()
    config=json.loads((ROOT / "docs/phase22_b0_automotive_execution/automotive_execution_config.json").read_text(encoding="utf-8"))
    if not args.execute:
        verify_inputs(ROOT,config)
        print(json.dumps(dict(dry_run=True,task_ids=config["anchor_order"],planned_calls=config["anchor_maximum_optimizer_calls"],
                              actual_solver_calls=0,execution_authorized=False),ensure_ascii=False))
        return
    if args.dry_run or args.authorization is None or args.output_dir is None:
        parser.error("--execute needs --authorization and --output-dir,without --dry-run")
    if args.authorization.resolve().is_relative_to((ROOT / "docs").resolve()):
        parser.error("execution must use a new run authorization,not a frozen docs authorization")
    run_queue(ROOT,config,args.authorization,args.output_dir,args.ascii_stage_root,args.only or config["anchor_order"],resume=args.resume)


if __name__ == "__main__":
    main()
