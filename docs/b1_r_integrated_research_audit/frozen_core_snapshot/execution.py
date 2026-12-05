"""Exact-scale Direct MILP adapter. No SDK import before explicit identity gate."""
from fractions import Fraction as F
import hashlib
import importlib
import json
import math
from pathlib import Path
import shutil
import tempfile
from itertools import product
from .linear import Expr


def code_identity():
    folder = Path(__file__).resolve().parent
    return hashlib.sha256(json.dumps({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in sorted(folder.glob('*.py'))}, sort_keys=True).encode()).hexdigest()


def scaled(expression):
    scale = math.lcm(expression.constant.denominator, *(v.denominator for v in expression.terms.values()))
    terms = {k: int(v * scale) for k, v in expression.terms.items()}
    constant = int(expression.constant * scale)
    if any(abs(v) > 2**53 - 1 for v in [constant, *terms.values()]):
        raise ValueError('exact double coefficient range')
    return dict(scale=scale, terms=terms, constant=constant)


def certify(model, record, expression, fixed=()):
    """OPTIMAL + exact original integer rows + zero gap + matching objective/bound."""
    if record['status'] != 'OPTIMAL' or record['gap'] != 0:
        raise ValueError('uncertified solver termination')
    values = {}
    if set(record['values']) != set(model.variables):
        raise ValueError('incomplete witness')
    for name, raw in record['values'].items():
        val = F(str(raw)); value = round(val)
        if abs(val - value) > F(1, 10**9):
            raise ValueError('integer residual')
        values[name] = value
    errors = model.audit(values)
    if errors or any(expr.value(values) != target for expr, target in fixed):
        raise ValueError('exact matrix/fixed-layer residual: ' + str(errors[:3]))
    result = expression.value(values); scale = scaled(expression)['scale']; target = result * scale
    if abs(target) > 2**53 - 1:
        raise ValueError('objective exceeds exact SDK range')
    for key in ('objective', 'bound'):
        if not math.isfinite(record[key]) or abs(F(str(record[key])) - target) > F(1, 10**7):
            raise ValueError('objective/bound inconsistent with exact witness')
    return result, values


def execute_layers(model, session, sink, expected=None):
    """Session injection allows solver-free tests. Each raw result is saved first."""
    fixed = []; result = dict(status='UNKNOWN', service=None, cost=None, records=[])
    for index, (sense, expression) in enumerate(model.objectives):
        record = session.solve(sense, scaled(expression)); sink(index, record)
        result['records'].append(record)
        if record['status'] == 'INFEASIBLE':
            result['status'] = ('FIXED_POLICY_INFEASIBLE' if model.metadata.get('fixed_policy') else 'ROBUST_INFEASIBLE') if index == 0 else 'CERTIFICATION_CONFLICT'
            if expected and expected['feasible']:
                result['status']='REFERENCE_FEASIBILITY_MISMATCH'
            return result
        if record['status'] != 'OPTIMAL':
            result['status'] = 'UNCERTIFIED_' + record['status']; return result
        try:
            value, witness = certify(model, record, expression, fixed)
        except (ValueError, KeyError, TypeError) as exc:
            result.update(status='CERTIFICATION_FAILED', error=str(exc)); return result
        if expected and (not expected['feasible'] or value!=F(expected['service' if index==0 else 'cost'])):
            result.update(status='CERTIFIED_REFERENCE_MISMATCH',observed_exact=str(value));return result
        if index == 0:
            result['service'] = str(value)
        else:
            result['cost'] = str(value)
        fixed.append((expression, value)); session.fix(expression, value)
        result['witness'] = witness
    result['status'] = 'LEXICOGRAPHIC_OPTIMAL_CERTIFIED'
    result['policy_ranges'] = 'NOT_SOLVED; representative does not imply uniqueness'
    result['scenario_services']={w:dict(value=str(expr.value(result['witness'])),
        value_source='ROBUST_SOLUTION_ACHIEVED_SERVICE_NOT_EXACT_Q') for w,expr in model.context['services'].items()}
    return result


def fix_terminal_policy(model, policy):
    expected = model.metadata['terminal_columns']
    if not isinstance(policy,dict) or set(policy) != set(expected) or any(type(v) is not int or v < 0 for v in policy.values()):
        raise ValueError('full fixed cohort identity/quantity required')
    if 'fixed_policy' in model.metadata:
        if model.metadata['fixed_policy']!=policy:
            raise ValueError('conflicting fixed terminal policies')
        return model
    for s, name in expected.items():
        model.row('fixed_policy|' + s, Expr({name: F(1)}), '=', policy[s])
    model.metadata['fixed_policy'] = dict(policy)
    model.metadata['statistics']=model.statistics()
    return model


def policy_set_queries(model, session, sink, certified, expected=None):
    """Coordinate extrema plus exact joint membership, never infer a box is attainable."""
    if certified['status'] != 'LEXICOGRAPHIC_OPTIMAL_CERTIFIED':
        raise ValueError('two certified objective layers required')
    fixed=[(model.objectives[0][1],F(certified['service'])),(model.objectives[1][1],F(certified['cost']))]
    states={s['id']:s for s in model.context['instance']['states']}
    ranges={}; records=[]
    def save(record):
        sink(2+len(records),record);records.append(record)
    for s in sorted(s for s,v in states.items() if v['terminal']):
        expr=model.context['terminal'][s]; extrema=[]
        for sense in ('min','max'):
            record=session.solve(sense,scaled(expr));save(record)
            value,_=certify(model,record,expr,fixed)
            if expected is not None and value!=F(expected['terminal_ranges'][s][0 if sense=='min' else 1]):
                raise ValueError('reference terminal range mismatch; stop before another solve/membership')
            extrema.append(int(value))
        ranges[s]=extrema
    members=[]
    keys=sorted(ranges)
    if math.prod(hi-lo+1 for lo,hi in ranges.values())>10000:
        raise ValueError('frozen small membership enumeration exceeded')
    for quantities in product(*(range(ranges[s][0],ranges[s][1]+1) for s in keys)):
        policy=dict(zip(keys,quantities))
        record=session.membership(policy);save(record)
        if record['status']=='INFEASIBLE':
            continue
        zero=Expr(); _,values=certify(model,record,zero,fixed)
        if any(model.context['terminal'][s].value(values)!=v for s,v in policy.items()):
            raise ValueError('joint membership identity mismatch')
        members.append(policy)
    if not members:
        raise ValueError('certified optimum but empty joint set')
    return dict(cohort_ranges=ranges,joint_terminal_policies=members,records=records,
                timing_trajectory_uniqueness='NOT_ASSERTED')


def execute_authorized(model, authorization_path, output_path, protocol_path,controller=None,task_id=None):
    """The only real-SDK entry. Current deliverable authorization remains false."""
    auth = json.loads(Path(authorization_path).read_text(encoding='utf-8'))
    protocol_bytes = Path(protocol_path).read_bytes()
    if auth.get('execution_authorized') is not True or controller is None or task_id is None:
        raise PermissionError('explicit authorization and frozen code/model/protocol identities required; SDK not loaded')
    from .ledger import Gate1Controller
    if not isinstance(controller,Gate1Controller):
        raise PermissionError('a real persistent Gate 1 controller is required before SDK import')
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
                result = execute_layers(model, session, sink,config['expected'])
                if result['status']=='LEXICOGRAPHIC_OPTIMAL_CERTIFIED' and config['joint_policy_set_required']:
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
            from .replay import operational_accounting
            result['operational_accounting']=operational_accounting(model,result['witness'])
        json.dump(result, f, indent=2)
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in output.iterdir() if p.is_file()}
    (output/'sha256_manifest.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8')
    (output/'completion.json').write_text(json.dumps(dict(archive_integrity='PASS',
        manifest_sha256=hashlib.sha256((output/'sha256_manifest.json').read_bytes()).hexdigest(),
        mathematical_status=result['status']),indent=2),encoding='utf-8')
    return result
