"""Future authorized worker; Gurobi is imported only after all independent gates."""
import argparse,json
from pathlib import Path

from .contract import Context,atomic
from ..diagnostics.intervention_aligned import check,digest,read


def solve(ctx,q,folder):
    ctx.require_authorized(q['query_id'])
    check(q['execution_action']=='NEW_EXACT_SOLVE','Worker cannot solve a certified reuse cell')
    import gurobipy as gp
    import numpy as np
    from scipy.sparse import save_npz
    from ..portable import portable_replay_root
    from ..v3_feature_extractor import load_standardized_v3
    from prefab_v3.plain_ccg import add_recourse_block,on_time
    check('.'.join(map(str,gp.gurobi.version()))==ctx.solver['parameters']['version'],'Solver version mismatch')
    risk=next(r for r in read(ctx.root/'docs/scenario_agent_v1/oracle_pilot_protocol/frozen_risk_catalog.csv') if r['effective_rhs_id']==q['effective_rhs_id'])
    with portable_replay_root(ctx.root) as replay:
        net=load_standardized_v3(replay,replay/'experiments/scenario_agent_v1/data/v3')
        receipts=dict(net.opening);caps={a.key:a.capacity for a in net.base.network.arcs};factors={}
        from fractions import Fraction
        for item in json.loads(risk['nominal_and_disrupted_rhs_json']):
            kind,i,j,t=item['key'];value=item['disrupted']
            if kind=='receipt':receipts[i,j,t]=value
            else:factors[i,j,t]=Fraction(value,caps[i,j][t])
        with gp.Env(empty=True) as env:
            env.setParam('LogToConsole',0)
            for key in ('SoftMemLimit','MemLimit'):env.setParam(key,ctx.solver['parameters'][key])
            env.start()
            with gp.Model(q['query_id'],env=env) as model:
                for key,value in ctx.solver['parameters'].items():
                    if key not in ('version','concurrent_workers','automatic_retries'):model.setParam(key,value)
                model.Params.LogToConsole=0;model.Params.LogFile=str(folder/'solver.log')
                block=add_recourse_block(model,net.base,q['scenario_id'],(receipts,factors),tuple(json.loads(q['fixed_policy'])))
                model.setObjective(on_time(block,net.base),gp.GRB.MAXIMIZE);model.update()
                check(model.NumVars==model.NumIntVars==75810 and model.NumBinVars==0,'Full recourse structure mismatch')
                matrix=model.getA();rhs=np.asarray(model.getAttr('RHS'));sense=np.asarray(model.getAttr('Sense'))
                save_npz(folder/'matrix.npz',matrix);model.write(str(folder/'model.mps'))
                # Revalidate all archived inputs after building and immediately before optimize.
                from .contract import verify_protocol
                verify_protocol(ctx.root);ctx.require_authorized(q['query_id'])
                atomic(folder/'phase.json',dict(phase='SOLVING'));model.optimize();atomic(folder/'phase.json',dict(phase='CERTIFYING'))
                packet=dict(status=model.Status,SolCount=model.SolCount,ObjVal=model.ObjVal if model.SolCount else None,
                    ObjBound=model.ObjBound,MIPGap=model.MIPGap if model.SolCount else None,NodeCount=model.NodeCount,Runtime=model.Runtime,
                    solver_version='13.0.1',solver_parameters=ctx.solver['parameters'],matrix_path=str(folder/'matrix.npz'),
                    primal_path=str(folder/'primal.npz'),model_fingerprint=digest(folder/'model.mps'),
                    source_hashes=ctx.audit['source_sha256'],model_instance_id=q['model_instance_id'],objective_version=q['objective_version'],
                    NumVars=model.NumVars,NumIntVars=model.NumIntVars,NumConstrs=model.NumConstrs,NumNZs=model.NumNZs)
                if model.SolCount:
                    raw=np.asarray(model.getAttr('X'));rounded=np.rint(raw)
                    np.savez_compressed(folder/'primal.npz',raw_X=raw,integer_X=rounded,LB=np.asarray(model.getAttr('LB')),UB=np.asarray(model.getAttr('UB')),rhs=rhs,sense=sense,objective=np.asarray(model.getAttr('Obj')))
                    packet.update(ConstrVio=model.ConstrVio,BoundVio=model.BoundVio,IntVio=model.IntVio,ObjCon=model.ObjCon)
                # Close model/environment before hashing the final log bytes.
    packet['artifact_sha256']={str(p):digest(p) for p in folder.iterdir() if p.name in ('matrix.npz','primal.npz','model.mps','solver.log')}
    atomic(folder/'packet.json',packet)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--state-dir',type=Path,required=True);p.add_argument('--review-dir',type=Path,required=True);p.add_argument('--query-id',required=True);p.add_argument('--attempt-dir',type=Path,required=True);a=p.parse_args()
    ctx=Context(a.root,a.state_dir,a.review_dir);ctx.require_authorized(a.query_id)
    from .engine import attempts_dir
    check(a.attempt_dir.resolve().is_relative_to(attempts_dir(ctx,ctx.by_id[a.query_id])),'Attempt path mismatch')
    check((a.attempt_dir/'intent.json').exists(),'Missing durable pre-solve intent')
    from .contract import load
    from .engine import query_signature,cell_state
    q=ctx.by_id[a.query_id];intent=load(a.attempt_dir/'intent.json');grant=ctx.require_authorized(a.query_id)
    check(intent['query_signature']==query_signature(ctx,q) and intent['authorization_id']==grant['authorization_id'] and intent['attempt']<=grant['attempt_limits'][a.query_id],'Attempt authorization mismatch')
    check(cell_state(ctx,q)['state'] not in ('CERTIFIED','RECOVERABLE_CERTIFIED_RESULT'),'Already certified: duplicate worker refused')
    try:solve(ctx,q,a.attempt_dir.resolve())
    except BaseException as e:
        atomic(a.attempt_dir/'packet.json',dict(status='OUT_OF_MEMORY' if getattr(e,'errno',None)==10001 else 'WORKER_EXCEPTION',
            exception_type=type(e).__name__,error_code=getattr(e,'errno',None),failure_reason=str(e),solver_parameters=ctx.solver['parameters'],
            source_hashes=ctx.audit['source_sha256'],model_instance_id=q['model_instance_id'],objective_version=q['objective_version'],
            ObjVal=None,ObjBound=None,MIPGap=None,SolCount=None,artifact_sha256={str(p):digest(p) for p in a.attempt_dir.iterdir() if p.is_file() and p.name!='packet.json'}))
        import traceback;traceback.print_exc()
