"""Independent finite enumeration only. Run directly; never import solver packages."""
import csv, gzip, hashlib, importlib.util, json, sys
from collections import Counter
from functools import lru_cache
from itertools import product
from pathlib import Path

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
PRIOR=ROOT/'docs/b1_r_structural_theory_development'
FORMS=('PURE_SHARED_RAW','PURE_DEDICATED','MIXED_RAW_DEDICATED','ZERO')

def load_prior():
    spec=importlib.util.spec_from_file_location('structural_research',PRIOR/'research.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m

def write_csv(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def dump(name,obj):
    (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def policies():
    # Independent nested domain construction includes unused resources and zero.
    return [(g,a,b,u,v) for g in range(5) for a,b,u,v in product(range(3),repeat=4)
            if g+a+b+u+v<=4 and a+b+u+v<=2 and u+v<=2]

def independent_form(x):
    return {(False,False):'ZERO',(True,False):'PURE_SHARED_RAW',
            (False,True):'PURE_DEDICATED',(True,True):'MIXED_RAW_DEDICATED'}[(x[0]>0,any(x[1:]))]

@lru_cache(None)
def flow(x,ha,hb,F,J,d=2):
    """Enumerate BOTH transport flows; no greedy tb shortcut or threshold formula."""
    g,a,b,u,v=x;best=0
    for za in range(min(g,ha)+1):
        for zb in range(min(g-za,hb)+1):
            for ta in range(min(F,a+za)+1):
                for tb in range(min(F-ta,b+zb)+1):
                    best=max(best,min(J,min(d,u+ta)+min(d,v+tb)))
    return best

def service(x,H,F,J,d=2):
    return min(flow(x,0,H,F,J,d),flow(x,H,0,F,J,d))

def expense(x,p=1,t=1):return sum(x)+p*sum(x[1:])+t*sum(x[3:])

def best(xs,H,F,J,p=1,t=1):
    v=max(service(x,H,F,J) for x in xs)
    c=min(expense(x,p,t) for x in xs if service(x,H,F,J)==v)
    opt=[x for x in xs if service(x,H,F,J)==v and expense(x,p,t)==c]
    return v,c,opt

def main():
    ev=OUT/'evidence';ev.mkdir(exist_ok=True)
    old=load_prior();xx=policies()
    assert set(xx)==set(old.POLICIES)
    assert all(independent_form(x)==old.inventory_form(x) for x in xx)
    write_csv(ev/'all_endpoint_policies.csv',[
        dict(policy=json.dumps(x),g=x[0],a_U=x[1],b_U=x[2],a_D=x[3],b_D=x[4],
             form=independent_form(x),upstream_dedicated=sum(x[1:3])>0,
             downstream_dedicated=sum(x[3:])>0,cost=expense(x),budget5=expense(x)<=5)
        for x in xx])
    pp=[x for x in xx if expense(x)<=5];rows=[];cert=[];omitted=[]
    for F,J in product(range(5),repeat=2):
        v,c,opt=best(pp,1,F,J)
        row=dict(F=F,J=J,B=5,H=1,W=2,S=4,Kpre=2,Fpre=2,p=1,t=1,
                 feasible_policies=len(pp),best_all=v,best_all_cost=c,all_optima=json.dumps(opt))
        for form in FORMS:
            subset=[x for x in pp if independent_form(x)==form]
            fv,fc,fo=best(subset,1,F,J)
            row.update({form+'_count':len(subset),form+'_V':fv,form+'_C':fc,form+'_optima':json.dumps(fo)})
        single=[x for x in pp if independent_form(x)!='MIXED_RAW_DEDICATED']
        sv,sc,so=best(single,1,F,J)
        row.update(best_single_form=sv,best_single_cost=sc,single_optima=json.dumps(so),
                   strict_gain=row['MIXED_RAW_DEDICATED_V']>sv,
                   service_gap=row['MIXED_RAW_DEDICATED_V']-sv,
                   strict_cost_advantage_at_equal_service=row['MIXED_RAW_DEDICATED_V']==sv and row['MIXED_RAW_DEDICATED_C']<sc,
                   strict_lexicographic_gain=(row['MIXED_RAW_DEDICATED_V'],-row['MIXED_RAW_DEDICATED_C'])>(sv,-sc))
        rows.append(row)
        for x in pp:
            qa=flow(x,0,1,F,J);qb=flow(x,1,0,F,J)
            assert [qa,qb]==old.values(x,1,F,J)
            cert.append(dict(F=F,J=J,policy=json.dumps(x),form=independent_form(x),
                             cost=expense(x),Q_A=qa,Q_B=qb,V=min(qa,qb),all_optimal=x in opt))
        for x in single:
            legacy=not sum(x[1:]) or x[0]==0 and x[3:]==(0,0) or x[:3]==(0,0,0)
            if not legacy:omitted.append(dict(F=F,J=J,policy=json.dumps(x),form=independent_form(x),
                                              V=service(x,1,F,J),cost=expense(x)))
    write_csv(OUT/'corrected_mixed_vs_single_results.csv',rows)
    write_csv(ev/'all_25_policy_contexts.csv',cert)
    write_csv(ev/'previously_omitted_dedicated_policies.csv',omitted)
    # Backward-compatible repaired table; do not regenerate unrelated original outputs.
    write_csv(PRIOR/'evidence/mixed_vs_single_complete_boundary.csv',[
        dict(F=r['F'],J=r['J'],B=5,H=1,best_all=r['best_all'],best_single_form=r['best_single_form'],
             strict_gain=r['strict_gain'],grid_reason='F/J=0..4; corrected form partition; B5 from S-T1.2 v3, independent finite enumeration')
        for r in rows])
    context_count=0;policy_context_count=0;grid=[]
    with gzip.open(ev/'all_grid_policy_contexts.csv.gz','wt',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(['W','H','F','J','B','p','t','policy','form','cost','Q_A','Q_B','V'])
        for W,H,F,J,B,p,t in product(*old.GRID.values()):
            context_count+=1;count=Counter()
            feasible=[x for x in xx if (W>=1 or not sum(x[1:])) and (W>=2 or not sum(x[3:])) and expense(x,p,t)<=B]
            for x in feasible:
                qa,qb=flow(x,0,H,F,J),flow(x,H,0,F,J)
                assert [qa,qb]==old.values(x,H,F,J)
                count[independent_form(x)]+=1;policy_context_count+=1
                w.writerow([W,H,F,J,B,p,t,json.dumps(x),independent_form(x),expense(x,p,t),qa,qb,min(qa,qb)])
            grid.append(dict(W=W,H=H,F=F,J=J,B=B,p=p,t=t,feasible=len(feasible),**{k:count[k] for k in FORMS}))
    write_csv(ev/'full_grid_classification_counts.csv',grid)
    # S-T1.2: actual frontier comes from flows, not its closed form.
    thresholds=[];cuts=[]
    for d,H,K,S in product(range(1,5),range(5),range(7),range(7)):
        triples=[(g,a,b,0,0) for g,a,b in product(range(S+1),repeat=3)
                 if g+a+b<=S and a+b<=K and a<=d and b<=d]
        vv={x:service(x,H,2*d,2*d,d) for x in triples}
        for p,v in product(range(4),range(2*d+2)):
            k=max(0,v-H,2*max(0,v-d))
            pred=None if v>min(S,2*d) or k>min(v,K) else v+p*k
            actual=min((expense(x,p,0) for x in triples if vv[x]>=v),default=None)
            assert pred==actual,(d,H,K,S,p,v,pred,actual)
            thresholds.append(dict(d=d,H=H,K=K,S=S,p=p,target=v,k_min=k,predicted=pred,enumerated=actual))
    # F/J restrictions independently tested against full flow enumeration for small domains.
    for d,H,K,S,F,J,v in product(range(1,3),range(3),range(4),range(4),range(5),range(5),range(6)):
        k=max(0,v-H,2*max(0,v-d));pred=v<=min(S,F,J,2*d) and k<=min(v,K)
        actual=any(service((g,a,b,0,0),H,F,J,d)>=v for g,a,b in product(range(S+1),repeat=3)
                   if g+a+b<=S and a+b<=K and a<=d and b<=d)
        assert pred==actual,(d,H,K,S,F,J,v)
        cuts.append(dict(d=d,H=H,K=K,S=S,F=F,J=J,target=v,predicted=pred,enumerated=actual))
    write_csv(ev/'t12_cost_threshold_checks.csv',thresholds)
    write_csv(ev/'t12_transport_kit_feasibility_checks.csv',cuts)
    summary=dict(endpoint_policies=len(xx),budget5_policies=len(pp),form_counts=dict(Counter(map(independent_form,xx))),
                 budget5_form_counts=dict(Counter(map(independent_form,pp))),grid_contexts=context_count,
                 full_grid_policy_contexts=policy_context_count,transport_kit_pairs=len(rows),
                 corrected_mixed_advantage_count=sum(r['strict_gain'] for r in rows),
                 equal_service_cost_advantage_count=sum(r['strict_cost_advantage_at_equal_service'] for r in rows),
                 strict_lexicographic_advantage_count=sum(r['strict_lexicographic_gain'] for r in rows),
                 strict_pairs=[[r['F'],r['J']] for r in rows if r['strict_gain']],
                 omitted_distinct_policies=len({r['policy'] for r in omitted}),
                 t12_cost_checks=len(thresholds),t12_cut_checks=len(cuts),t12_mismatches=0)
    dump('evidence/computation_summary.json',summary);print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
