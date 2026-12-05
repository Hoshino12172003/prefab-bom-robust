"""Versioned SDK adapter; no changes to frozen model/layer/certification functions."""
from fractions import Fraction as F
import hashlib,importlib,json,shutil,tempfile
from pathlib import Path
from prefab_b1_p1.linear import Expr
from prefab_b1_p1.execution import certify,scaled,execute_layers,policy_set_queries,code_identity as core_identity

def code_identity():
    folder=Path(__file__).resolve().parent
    return hashlib.sha256(json.dumps(dict(core=core_identity(),execution={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.glob('*.py'))}),sort_keys=True).encode()).hexdigest()

def execute_authorized(model, authorization_path, output_path, protocol_path,controller=None,task_id=None):
    """The only real-SDK entry. Current deliverable authorization remains false."""
    auth = json.loads(Path(authorization_path).read_text(encoding='utf-8'))
    protocol_bytes = Path(protocol_path).read_bytes()
    if auth.get('execution_authorized') is not True or controller is None or task_id is None:
        raise PermissionError('explicit authorization and frozen code/model/protocol identities required; SDK not loaded')
    from .ledger import StageController
    if not isinstance(controller,StageController):
        raise PermissionError('a real persistent stage controller is required before SDK import')
    controller.validate_live_entry(task_id,model,authorization_path,protocol_path,output_path)
    config = json.loads(protocol_bytes)
    # Check exact SDK representability without creating an SDK object.
    for spec in model.variables.values():
        if F(spec['ub']).denominator!=1 or abs(F(spec['ub']))>2**53-1:
            raise ValueError('finite exactly representable integer variable bound required')
    for _,expr,_ in model.rows:scaled(expr)
    for _,expr in model.objectives:scaled(expr)
    output = Path(output_path)
    output.mkdir(parents=True, exist_ok=False)
    (output/'model_specification.json').write_text(json.dumps(model.to_dict(),ensure_ascii=False,indent=2),encoding='utf-8')
    (output/'execution_identity.json').write_text(json.dumps(dict(code_sha256=code_identity(),model_sha256=model.fingerprint(),
        protocol_sha256=hashlib.sha256(protocol_bytes).hexdigest(),authorization_sha256=hashlib.sha256(Path(authorization_path).read_bytes()).hexdigest()),indent=2),encoding='utf-8')
    # This stage never reaches the following import. A later authorization must
    # separately verify the installed SDK/license/version against the protocol.
    try:
        gp = importlib.import_module('gurobipy')
        if list(gp.gurobi.version()) != config['required_solver_version']:
            raise RuntimeError('unfrozen Gurobi version')
    except BaseException as exc:
        (output/'failure.json').write_text(json.dumps(dict(status='PRE_ENVIRONMENT_FAILURE',error=repr(exc))),encoding='utf-8')
        raise
    temporary = Path(tempfile.mkdtemp(prefix='b1p1_'))
    if not str(temporary).isascii():
        raise RuntimeError('short ASCII log staging required')
    log = temporary / 'solver.log'
    result = None
    try:
        with gp.Env(empty=True) as env:
            env.setParam('LogFile', str(log)); env.start()
            with gp.Model(env=env) as sdk:
                for key, value in config['gurobi_parameters'].items():
                    sdk.setParam(key, value)
                cols = {name: sdk.addVar(lb=0, ub=float(F(s['ub'])), vtype=gp.GRB.INTEGER, name=f'v{i}')
                        for i, (name, s) in enumerate(model.variables.items())}
                def expression(raw):
                    return gp.LinExpr(list(raw['terms'].values()), [cols[k] for k in raw['terms']]) + raw['constant']
                for i, (name, expr, sense) in enumerate(model.rows):
                    raw = scaled(expr); lhs = expression(raw)
                    sdk.addConstr(lhs == 0 if sense == '=' else lhs <= 0, name=f'r{i}')
                sdk.update(); sdk.write(str(temporary / 'base_feasibility.mps'))
                class Session:
                    calls = 0
                    active_equalities=[]
                    temporary_equalities=[]
                    candidate_policy=None

                    def solve(self, sense, raw):
                        if self.calls >= config['max_calls_per_instance']:
                            raise RuntimeError('frozen call budget exhausted')
                        sdk.setObjective(expression(raw), gp.GRB.MAXIMIZE if sense == 'max' else gp.GRB.MINIMIZE)
                        sdk.update();sdk.write(str(temporary / f'call_{self.calls+1:03d}.mps'))
                        def provider():
                            self.calls += 1
                            sdk.optimize()
                            status = {gp.GRB.OPTIMAL: 'OPTIMAL', gp.GRB.INFEASIBLE: 'INFEASIBLE',
                                      gp.GRB.TIME_LIMIT: 'TIME_LIMIT', gp.GRB.MEM_LIMIT: 'MEM_LIMIT',
                                      gp.GRB.SUBOPTIMAL: 'SUBOPTIMAL', gp.GRB.INTERRUPTED: 'INTERRUPTED'}.get(sdk.Status, 'UNKNOWN')
                            has = sdk.SolCount > 0
                            return dict(status=status, objective=sdk.ObjVal if has else None,
                                        bound=sdk.ObjBound if status not in ('INFEASIBLE', 'UNKNOWN') else None,
                                        gap=sdk.MIPGap if has else None, values={k: v.X for k, v in cols.items()} if has else {},
                                        solution_count=sdk.SolCount,runtime=sdk.Runtime, nodes=sdk.NodeCount,
                                        solver_peak_memory_gb=sdk.MaxMemUsed, optimize_calls=self.calls)
                        return controller.invoke(task_id,model,sense,raw,provider,
                            fixed=self.active_equalities+self.temporary_equalities,membership=self.candidate_policy)

                    def fix(self, expr, value):
                        raw = scaled(expr - value)
                        sdk.addConstr(expression(raw) == 0)
                        self.active_equalities=self.active_equalities+[(expr,value)]

                    def membership(self, policy):
                        constraints=[]
                        try:
                            self.candidate_policy=dict(policy);self.temporary_equalities=[]
                            for s,qty in policy.items():
                                raw=scaled(model.context['terminal'][s]-qty)
                                constraints.append(sdk.addConstr(expression(raw)==0))
                                self.temporary_equalities.append((model.context['terminal'][s],qty))
                            return self.solve('min',scaled(Expr()))
                        finally:
                            sdk.remove(constraints);sdk.update()
                            self.candidate_policy=None;self.temporary_equalities=[]

                def sink(index, record):
                    with (output / f'layer_{index}.json').open('x', encoding='utf-8') as f:
                        json.dump(record, f, indent=2)
                session=Session()
                if controller.protocol['stage']=='T3':
                    from prefab_b1_p1.exact_q import evaluate_with_session
                    result=evaluate_with_session(model,session,lambda r:sink(0,r),config['expected_Q'])
                else:
                    result = execute_layers(model, session, sink,config['expected'])
                if result['status']=='LEXICOGRAPHIC_OPTIMAL_CERTIFIED' and config.get('joint_policy_set_required',False):
                    result['policy_analysis']=policy_set_queries(model,session,sink,result,config['expected'])
                    result['policy_ranges']='CERTIFIED_COORDINATE_AND_JOINT_TERMINAL_SET'
                    if result['policy_analysis']['cohort_ranges']!=config['expected']['terminal_ranges']:
                        result['status']='REFERENCE_POLICY_RANGE_MISMATCH'
                    actual={json.dumps(p,sort_keys=True) for p in result['policy_analysis']['joint_terminal_policies']}
                    expected={json.dumps(p,sort_keys=True) for p in config['expected']['terminal_policies']}
                    if actual!=expected:result['status']='REFERENCE_JOINT_POLICY_SET_MISMATCH'
    except BaseException as exc:
        (output/'failure.json').write_text(json.dumps(dict(status='UNCERTIFIED_EXECUTION_FAILURE',error=repr(exc))),encoding='utf-8')
        raise
    finally:
        # SDK and log handles have closed. Copy, verify, then remove staging.
        for source in temporary.iterdir():
            target = output / source.name
            if target.exists():
                raise FileExistsError(target)
            shutil.copyfile(source, target)
            if hashlib.sha256(source.read_bytes()).digest() != hashlib.sha256(target.read_bytes()).digest():
                raise RuntimeError('archive hash failure; staging preserved')
            source.unlink()
        temporary.rmdir()
    with (output / 'result.json').open('x', encoding='utf-8') as f:
        if result and 'witness' in result:
            from prefab_b1_p1.replay import operational_accounting
            result['operational_accounting']=operational_accounting(model,result['witness'])
        json.dump(result, f, indent=2)
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in output.iterdir() if p.is_file()}
    (output/'sha256_manifest.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8')
    (output/'completion.json').write_text(json.dumps(dict(archive_integrity='PASS',
        manifest_sha256=hashlib.sha256((output/'sha256_manifest.json').read_bytes()).hexdigest(),
        mathematical_status=result['status']),indent=2),encoding='utf-8')
    return result
