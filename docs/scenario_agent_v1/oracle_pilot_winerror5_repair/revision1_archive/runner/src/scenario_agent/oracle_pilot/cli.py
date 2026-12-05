"""Operator interface. No command imports a solver unless a separately authorized worker starts."""
import argparse,json
from pathlib import Path
from .contract import Context
from .engine import run_jobs,status,cell_state


def integrity(ctx):
    report=status(ctx);report['all_result_artifacts_verified']=not report['corrupt']
    if report['complete']:
        nominal={q['policy_id']:cell_state(ctx,q)['result']['Q_exact'] for q in ctx.queries if q['is_nominal']=='True'}
        report['nominal_dominates_risks']=all(cell_state(ctx,q)['result']['Q_exact']<=nominal[q['policy_id']] for q in ctx.queries)
    else:report['nominal_dominates_risks']=None
    return report


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[3])
    p.add_argument('--state-dir',type=Path);p.add_argument('--review-dir',type=Path)
    sub=p.add_subparsers(dest='command',required=True)
    for name in ('dry-run','status','integrity','run','resume','revoke'):sub.add_parser(name)
    auth=sub.add_parser('authorize');auth.add_argument('--confirm-protocol',required=True);auth.add_argument('--allow-retry-failed',action='store_true');auth.add_argument('--query-limit',type=int);auth.add_argument('--pending-only',action='store_true')
    a=p.parse_args(argv)
    try:
        ctx=Context(a.root,a.state_dir,a.review_dir)
        if a.command=='dry-run':report=dict(ctx.counts,execution_authorized=False,mode='NO_SOLVER_DRY_RUN')
        elif a.command=='authorize':
            ctx.authorize(a.confirm_protocol,a.allow_retry_failed,a.query_limit,a.pending_only);report=dict(execution_authorized=True,solver_calls=0,query_limit=a.query_limit)
        elif a.command=='revoke':ctx.revoke();report=dict(execution_authorized=False,solver_calls=0)
        elif a.command in ('run','resume'):report=run_jobs(ctx)
        elif a.command=='integrity':report=integrity(ctx)
        else:report=status(ctx)
        print(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
        if a.command in ('integrity','run','resume') and (not report['complete'] or report.get('nominal_dominates_risks') is False):return 3
        return 0
    except (ValueError,OSError,KeyError) as e:
        print(json.dumps(dict(error=str(e),action='REFUSED_OR_STOPPED'),ensure_ascii=False));return 2


if __name__=='__main__':raise SystemExit(main())
