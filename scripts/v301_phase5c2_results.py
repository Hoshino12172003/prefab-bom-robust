"""Exact integer replay of direct certificates and nested feasible regions."""
from fractions import Fraction
import csv
import json
import gurobipy as gp
from scripts import v301_phase5c2 as run
from scripts.v301_phase5c2 import (instance, build, matrix, certify, DOC, OUT, sha, old,
                                 require, witness, choices)
from prefab_v301.direct_check import vector


def read(path):
    return json.loads(path.read_bytes())


def table(name,rows):
    with (DOC/(name+".csv")).open("x",encoding="utf8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def normalized(d,snap):
    cols,rows,_,_ = snap
    require(d.scale==16 and d.rows["budget",].RHS==16*d.data.inst.budget,"budget")
    return cols,[(key,sense,None if key==("budget",) else rhs,terms)
                 for key,sense,rhs,terms in rows],d.model.ModelSense


def direct(env,module,rows,ledger):
    archive = module.OUT
    manifest = read(module.FORMAL)
    calls = manifest["calls"]
    end = read(archive/"closed.json")
    require(end["used"]==end["certified"]==len(calls) and not end["execution_authorized"],"closed")
    previous = None
    parents = {}
    for index in range(0,len(calls),3):
        head = calls[index]
        key = head["instance"] if module==run else f"K{head['k']}-{head['domain']}-B128"
        row = rows[key]
        d = build(instance(row),env)
        levels,hashes,matrices = [],[],[]
        for j in range(3):
            n = index+j+1
            call = calls[n-1]
            path = archive/f"{n}.certified.json"
            cert = read(path)
            stats = read(archive/f"{n}.returned.json")
            meta = read(archive/f"{n}.reserved.json")
            snap = matrix(d)
            require(call["id"]==cert["id"]==meta["call"] and row["input_sha256"]==d.data.identity()==call["input"]
                    and d.identity==call["identity"] and meta["matrix"]==snap[3] and meta["locks"]==levels
                    and meta["authorization"]==sha(module.AUTH) and meta["manifest"]==sha(module.FORMAL)
                    and meta["previous"]==previous and set(cert["hashes"])=={"log","sol","reserved.json","returned.json"}
                    and all(sha(archive/f"{n}.{ext}")==h for ext,h in cert["hashes"].items()),"broken chain")
            saved = dict(line.split() for line in (archive/f"{n}.sol").read_text().splitlines()
                         if line and not line.startswith("#"))
            require(len(saved)==len(d.v) and all(abs(float(saved[v.VarName])-x)<=1e-9
                        for v,x in zip(d.v.values(),stats["X"])),"solution")
            proof = certify(d,snap,stats,j,row["k"],row["policy"])
            require(json.loads(json.dumps(proof))==cert["proof"],"certificate drift")
            previous = sha(path)
            hashes.append(previous)
            levels.append(proof["raw"])
            matrices.append(normalized(d,snap))
            ledger.append(dict(number=n,call=call["id"],stage=j+1,instance=key,status="OPTIMAL",
                               restored=proof["raw"]/proof["scale"],matrix=snap[3],sha256=previous,
                               **{f:stats[f] for f in ("ObjVal","ObjBound","ObjBoundC","MIPGap","absolute_gap",
                                                      "Runtime","IntVio","BoundVio","ConstrVio")}))
            if j<2:
                d._advance(proof["raw"])
        parents[key]=(row,levels,hashes,matrices,stats["X"],proof)
        d.model.dispose()
    return parents


def propagate(env,row,parent):
    source,levels,hashes,matrices,x,proof = parent
    require(source["action"] in ("DIRECT","EXACT_HISTORY") and source["id"]==row["parent"]
            and source["k"]==row["k"] and source["policy"]==row["policy"]
            and levels[2]<=row["budget_ticks"]<source["budget_ticks"],"parent eligibility")
    d = build(instance(row),env)
    require(d.data.identity()==row["input_sha256"],"child")
    ids = []
    for j in range(3):
        snap = matrix(d)
        require(normalized(d,snap)==matrices[j],"nonbudget difference")
        ids.append(snap[3])
        vals = list(map(round,x))
        sol = dict(zip(d.v,vals))
        def moves(kind,w):
            return {key[2:]:q for key,q in sol.items() if key[:2]==(kind,w) and q}
        replay,scores,_ = witness(d.data,moves("x","PRE"),
                                   {w:(moves("x",w),moves("y",w)) for w in d.data.inst.scenarios})
        require(all(replay.get(key,0)==q for key,q in sol.items()) and
                run.check(d,snap,vals,scores)==levels[j],"child integer replay")
        if j<2:
            d._advance(levels[j])
    d.model.dispose()
    return dict(child_instance_id=row["id"],parent_instance_id=source["id"],
                parent_direct_certificate="|".join(hashes),budget_parent=source["budget_ticks"]/16,
                budget_child=row["budget_ticks"]/16,actual_pre_cost=levels[2]/16,
                containment_check=True,full_matrix_replay=True,objective_match=True,
                child_matrices="|".join(ids),certificate_status="CONTAINMENT_CERTIFIED")


def simple(env,row):
    d = build(instance(row),env)
    i = d.data.inst
    require(d.data.identity()==row["input_sha256"] and not i.history and
            all(not lot.quantity or lot.state[1] in ("H_A","H_B") for lot in i.opening_lots)
            and i.post_totals=={"BUY":0} and i.pre_totals=={"BUY":4} and
            set(i.activities)=={"BUY_G","SHIP_G","SHIP_A","SHIP_B","MAKE_A","MAKE_B","ASSEMBLE_A","ASSEMBLE_B"},
            "hidden sources")
    if row["action"]=="PROVED_INFEASIBLE":
        require(i.terminal.id=="P3" and i.budget<3 and
                d.rows["minG",].RHS==d.rows["minM",].RHS==1,"minimum mixed")
    else:
        require(i.budget<(Fraction(7,4) if i.terminal.id=="P2" else Fraction(5,4)),"positive stock")
        x,levels,_ = witness(d.data,{}, {w:({},{}) for w in i.scenarios})
        require(levels==(0,48,0),"zero replay")
        for j,v in enumerate(levels):
            require(run.check(d,matrix(d),vector(d,x),levels)==v,"zero matrix")
            if j<2:
                d._advance(v)
    d.model.dispose()


def reconcile():
    rows = {r["id"]:r for r in read(run.FORMAL)["combinations"]}
    ledger,links,results = [],[],[]
    with gp.Env(params={"OutputFlag":0}) as env:
        parents = direct(env,old,rows,[])
        parents.update(direct(env,run,rows,ledger))
        for key,r in rows.items():
            source = r.get("parent",key)
            kind = dict(EXACT_HISTORY="DIRECT_HISTORICAL",DIRECT="DIRECT_NEW",
                        NESTED_CERTIFICATE="CONTAINMENT_CERTIFIED",ONLY_ZERO="ANALYTICAL_ZERO",
                        PROVED_INFEASIBLE="ANALYTICAL_INFEASIBLE")[r["action"]]
            if source in parents:
                if key!=source:
                    try:
                        links.append(propagate(env,r,parents[source]))
                    except Exception as err:
                        run.save(DOC/"UNRESOLVED.json",dict(child=key,error=str(err)))
                        raise
                _,levels,_,_,_,proof = parents[source]
                stock = proof["stock"]
            else:
                simple(env,r)
                levels,stock = ([0,48,0],[0,0,0]) if kind=="ANALYTICAL_ZERO" else ([None]*3,[None]*3)
            score,_ = choices(r["k"],r["policy"],r["budget_ticks"])
            require(levels==([None]*3 if score is None else [-score[0],*score[1:]]),"projection mismatch")
            results.append(dict(instance=key,k=r["k"],policy=r["policy"],budget=r["budget_ticks"]/16,
                                status=kind,source=source,feasibility="INFEASIBLE" if score is None else "FEASIBLE",
                                OTD=levels[0],BD=levels[1],PRE=None if score is None else levels[2]/16,
                                G=stock[0],A=stock[1],B=stock[2],theory_match=True))
    require((len(results),len(links),len(ledger))==(320,194,198),"counts")
    for name,records in [("ledger",ledger),("containment",links),("results",results)]:
        table(name,records)


if __name__=="__main__":
    reconcile()
