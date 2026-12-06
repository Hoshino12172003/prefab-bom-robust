"""Independent small-domain arithmetic and candidate construction. No solver SDK."""
import csv,hashlib,json,sys,gzip
from functools import lru_cache
from itertools import product
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def table(n,rr):
    with (OUT/n).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
GRID=dict(W=[0,1,2],H=[0,1,2],F=[0,1,2],J=[0,1,2,4],B=[0,2,4,6],p=[0,1],t=[0,1])
# Full endpoint domain, including unused inputs and overstock; S=4, Kpre=Fpre=2.
POLICIES=[x for x in product(range(5),repeat=5) if sum(x)<=4 and sum(x[1:])<=2 and sum(x[3:])<=2]
@lru_cache(None)
def q(x,ha,hb,F,J,quota=None,d=2):
    g,a,b,u,v=x;best=0
    for za,zb in product(range(g+1),repeat=2):
        if za+zb>g or za>ha or zb>hb:continue
        if quota is not None and (za>quota[0] or zb>quota[1]):continue
        for ta in range(min(a+za,F)+1):
            tb=min(b+zb,F-ta)
            best=max(best,min(J,min(d,u+ta)+min(d,v+tb)))
    return best
def cost(x,p,t):return sum(x)+p*sum(x[1:])+t*sum(x[3:])

def inventory_form(x):
    """Classify physical form independently of upstream/downstream location."""
    raw=x[0]>0;dedicated=sum(x[1:])>0
    if raw and dedicated:return 'MIXED_RAW_DEDICATED'
    if raw:return 'PURE_SHARED_RAW'
    if dedicated:return 'PURE_DEDICATED'
    return 'ZERO'
def reachable(x,W):return not (W<1 and sum(x[1:]) or W<2 and sum(x[3:]))
def values(x,H,F,J):return [q(x,0,H,F,J),q(x,H,0,F,J)]
def fixed(x,H,F,J):
    g=x[0];return max(min(q(x,0,H,F,J,(a,b)),q(x,H,0,F,J,(a,b))) for a,b in product(range(g+1),repeat=2) if a+b<=g)
def run():
    (OUT/'evidence').mkdir(exist_ok=True)
    js('evidence/predeclared_grid.json',dict(identity='B1R-STRUCTURAL-20261206-GRID1',factors=GRID,demand=[2,2],source_quota=4,pre_processing_quota=2,pre_transport_quota=2,selection='COMPLETE_CARTESIAN_PRODUCT_NO_POSTHOC_FILTER',policy_coordinates=['g','a_U','b_U','a_D','b_D']))
    rr=[];allrows=[];checks=0;detail=[]
    for W,H,F,J,B,p,t in product(*GRID.values()):
        xx=[x for x in POLICIES if reachable(x,W) and cost(x,p,t)<=B]
        vv=[min(values(x,H,F,J)) for x in xx];vf=[fixed(x,H,F,J) for x in xx]
        v=max(vv);c=min(cost(x,p,t) for x,z in zip(xx,vv) if z==v)
        opt=[x for x,z in zip(xx,vv) if z==v and cost(x,p,t)==c]
        f=max(vf);fc=min(cost(x,p,t) for x,z in zip(xx,vf) if z==f)
        # Full PRE policy is held the same for the physical-policy comparison.
        gap=max(z-r for z,r in zip(vv,vf))
        rr.append(dict(W=W,H=H,F=F,J=J,B=B,p=p,t=t,feasible_policies=len(xx),adaptive_V=v,adaptive_C=c,fixed_V=f,fixed_C=fc,max_fixed_policy_gap=gap,optimal_policies=json.dumps(opt),optimal_downstream_min=min(x[3]+x[4] for x in opt),optimal_downstream_max=max(x[3]+x[4] for x in opt)))
        for x,z,r in zip(xx,vv,vf):
            assert z>=r
            qa,qb=values(x,H,F,J);q0=q(x,H,H,F,J)
            assert q0>=qa and q0>=qb
            # Inherited T3 formula with newly explicit transport and common kit truncation.
            if x[3:]==(0,0) and x[1]<=2 and x[2]<=2:
                g,a,b,_,_=x
                assert [qa,qb]==[min(F,J,a+b+min(g,H,2-b)),min(F,J,a+b+min(g,H,2-a))]
            checks+=1
            detail.append(dict(context=len(rr),policy=json.dumps(x),cost=cost(x,p,t),Q_A=qa,Q_B=qb,Q0=q0,V=z,fixed_V=r,optimal=x in opt))
    table('independent_enumeration_results.csv',rr)
    table('evidence/all_feasible_policy_contexts.csv',detail)
    # General proof has its own tests over all target/budget sides, not only the main grid.
    thresholds=[]
    for d,H,K,S,p in product(range(1,4),range(4),range(5),range(5),range(3)):
        for v in range(2*d+1):
            k=max(0,v-H,2*max(0,v-d));pred=None if v>S or k>min(v,K,2*d) else v+p*k
            possible=[g+(1+p)*(a+b) for g,a,b in product(range(S+1),repeat=3) if g+a+b<=S and a+b<=K and min(a+b+min(g,H,d-b),a+b+min(g,H,d-a))>=v and a<=d and b<=d]
            actual=min(possible,default=None);assert pred==actual,(d,H,K,S,p,v,pred,actual)
            thresholds.append(dict(d=d,H=H,K=K,S=S,p=p,v=v,predicted=pred,enumerated=actual))
    table('evidence/target_threshold_checks.csv',thresholds)
    # Full base-policy table and independently brute-forced POST flow certificate.
    for x in POLICIES:
        for ha,hb in [(0,1),(1,0),(1,1)]:
            brute=max((min(4,ya+yb) for za,zb,ta,tb,ya,yb in product(range(5),repeat=6) if za+zb<=x[0] and za<=ha and zb<=hb and ta<=x[1]+za and tb<=x[2]+zb and ta+tb<=2 and ya<=min(2,x[3]+ta) and yb<=min(2,x[4]+tb)),default=0)
            assert brute==q(x,ha,hb,2,4)
        qs=values(x,1,2,4);allrows.append(dict(policy=json.dumps(x),cost=cost(x,1,1),budget_eligible=cost(x,1,1)<=6,Q0=q(x,1,1,2,4),Q_A=qs[0],Q_B=qs[1],V=min(qs),fixed_V=fixed(x,1,2,4)))
    table('evidence/all_base_policy_values.csv',allrows)
    witnesses=[]
    for x in POLICIES:
        g,a,b,u,v=x;stock=[0]*5;pending={};events=[]
        for day in [-2,-1,0]:
            for i,qty in pending.get(day,[]):stock[i]+=qty
            buy={-2:u+v,-1:a+b,0:g}[day];stock[0]+=buy
            pa,pb=(u,v) if day==-2 else (a,b) if day==-1 else (0,0)
            stock[0]-=pa+pb
            if pa:pending.setdefault(day+1,[]).append((1,pa))
            if pb:pending.setdefault(day+1,[]).append((2,pb))
            if day==-1:
                stock[1]-=u;stock[2]-=v;pending.setdefault(0,[]).extend([(3,u),(4,v)])
            assert min(stock)>=0 and sum(stock)<=4
            events.append(dict(day=day,buy=buy,process_A=pa,process_B=pb,ship_A=u if day==-1 else 0,ship_B=v if day==-1 else 0,stock=stock.copy()))
        assert tuple(stock)==x
        witnesses.append(dict(policy=x,events=events,budget_eligible=cost(x,1,1)<=6))
    js('evidence/canonical_PRE_trajectories.json',witnesses)
    rank=[]
    for H,F,J in product(range(3),range(5),range(5)):
        # This separate full physical-bound grid includes transport/common kit limits0..total demand4.
        xx=[(1,0,2,0,0),(1,2,0,0,0),(1,1,1,0,0)]
        for x in xx:
            z=values(x,H,F,J);nr=q(x,H,H,F,J)
            rank.append(dict(H=H,F=F,J=J,policy=json.dumps(x),Q0=nr,Q_A=z[0],Q_B=z[1],loss_A=nr-z[0],loss_B=nr-z[1],cost=cost(x,1,1)))
    table('evidence/rank_boundary_complete_grid.csv',rank)
    mixed=[]
    for F,J in product(range(5),repeat=2):
        pp=[x for x in POLICIES if cost(x,1,1)<=5]
        vv=max(min(values(x,1,F,J)) for x in pp)
        def single(x):return inventory_form(x)!='MIXED_RAW_DEDICATED'
        single_v=max(min(values(x,1,F,J)) for x in pp if single(x))
        mixed.append(dict(F=F,J=J,B=5,H=1,best_all=vv,best_single_form=single_v,strict_gain=vv>single_v,grid_reason='F/J=0..total demand4; B5 derived from S03 v3 threshold, not fitted to formal experiments'))
    table('evidence/mixed_vs_single_complete_boundary.csv',mixed)
    js('evidence/enumeration_summary.json',dict(contexts=len(rr),endpoint_policy_domain=len(POLICIES),policy_context_checks=checks,threshold_checks=len(thresholds),independent_brute_recourse_checks=3*len(POLICIES),strict_physical_gap_contexts=sum(r['max_fixed_policy_gap']>0 for r in rr),strict_reoptimized_gap_contexts=sum(r['adaptive_V']>r['fixed_V'] for r in rr),zero_reoptimized_gap_contexts=sum(r['adaptive_V']==r['fixed_V'] for r in rr),passed=True,NEW_GUROBI_INITIALIZATIONS=0,NEW_OPTIMIZE_CALLS=0,ML_FITS=0))
    candidates()
def candidates():
    sys.path.insert(0,str(ROOT/'src'))
    from prefab_b1_p1.synthetic import state,activity,resource,base,order,nominal
    from prefab_b1_p1.schema import validate_instance
    def make(n):
        W=2;T=3 if n==2 else 5;S=4;bound=S+(T if n>2 else 0)+4
        ss=[state('G',node='U',terminal=True,cap=bound),state('KIT',node='D',initial=4,cap=bound)]
        rr=[resource('source',W,T,S,S,'S'),resource('prepare',W,T,2,2),resource('ship',W,T,2,2,'D')]
        aa=[activity('buy','PRE',{}, {'G':1},kind='PURCHASE',cost='1',resources={'source':{'0':1}},bound=S)]
        oo=[]
        for i in range(n):
            name=chr(65+i);h='process'+name;rr.append(resource(h,W,T,1,0))
            for node in ['U','D']:ss.append(state(name+node,node=node,material=name,terminal=True,cap=bound))
            ss.append(state('CAR'+name,node='D',cap=bound))
            ratio=2 if n>2 and i==1 else 1
            aa.extend([activity('pre'+name,'PRE',{'G':ratio},{name+'U':1},lead=1,cost='1',resources={'prepare':{'0':1}},bound=S),
                activity('preShip'+name,'PRE',{name+'U':1},{name+'D':1},lead=1,kind='TRANSPORT',cost='1',resources={'ship':{'0':1}},bound=S),
                activity('post'+name,'POST',{'G':ratio},{name+'U':1},lead=1,resources={h:{'0':1}},bound=bound),
                activity('postShip'+name,'POST',{name+'U':1},{name+'D':1},lead=1,kind='TRANSPORT',resources={'ship':{'0':1}},bound=bound),
                activity('final'+name,'POST',{name+'D':1,'KIT':1},{'CAR'+name:1},kind='ASSEMBLY',order=name,bound=2)])
            oo.append(order(name,'CAR'+name,2,1,T))
        if n>2:aa.append(activity('futureBuy','POST',{}, {'G':1},kind='PURCHASE',resources={'source':{'0':1}},bound=1))
        for s in ss:s['bound']=s['initial']+sum(a['outputs'].get(s['id'],0)*a['max_batch']*((W+1) if a['phase']=='PRE' else T) for a in aa)
        d=base('MECHANISM_'+str(n),ss,aa,oo,W,T,6,rr)
        for node in d['nodes']:node.update(pre_capacity=bound,capacity=bound)
        for r in d['resources']:
            r['post']={str(t):(2 if t==2 else 0) if r['id']=='ship' and n==2 else (1 if t==1 else 0) if r['id'].startswith('process') and n==2 else (1 if n>2 and r['id']=='source' else 0) if r['id'] in ['source','prepare'] else 2 for t in range(1,T+1)}
        # Correct source base: no future purchases, normal resource source is inactive.
        d['scenarios']=[nominal(d,'NR')]
        for i in range(n):
            w=nominal(d,'LOSS_'+chr(65+i));w['capacity']['process'+chr(65+i)]={str(t):0 for t in range(1,T+1)};d['scenarios'].append(w)
        w=nominal(d,'TRANSPORT_LOSS');w['capacity']['ship']={str(t):0 for t in range(1,T+1)};d['scenarios'].append(w)
        if n>2:
            w=nominal(d,'FUTURE_SUPPLY_LOSS');w['capacity']['source']={str(t):0 for t in range(1,T+1)};d['scenarios'].append(w)
            w=nominal(d,'COMMON_RELEASE_CONTROL_LOSS')
            for h in ['source','processA','ship']:w['capacity'][h]={str(t):0 for t in range(1,T+1)}
            d['scenarios'].append(w)
        d=validate_instance(d)
        return d
    small=make(2);large=make(3)
    # Main two-risk theory catalog is explicitly narrower than the diagnostic extra L3 trajectory.
    small['scenarios']=[s for s in small['scenarios'] if s['id'] in ['LOSS_A','LOSS_B']]
    js('parameterized_bom_candidate.json',dict(identity='SHARED_BOM_MECHANISM_CANDIDATE_V1',scope='EXPERIMENTAL_DESIGN_NOT_ENTERPRISE',instance=small,independent_endpoint_projection='W2; no holding/pipeline cost; no supply risk; source4, Kpre2,Fpre2; all POST shipments depart day2; see proofs',risk_catalog='LOSS_A/LOSS_B only; broader risks separate',B_ref=4,B=6,beta='3/2',reference_policy=[0,1,1,0,0],reference_reason='one complete specialized component per product, JIT finishes0, cost acquisition2+processing2'))
    js('generalized_bom_candidate.json',dict(identity='SHARED_BOM_3PRODUCT_CANDIDATE_V1',scope='EXPERIMENTAL_DESIGN_NOT_ENTERPRISE',instance=large,readiness='SCHEMA_PASS_ONLY_NO_GENERAL_CLOSED_FORM_CLAIM'))
    # Three products use a feasible reference: two upstream units, cost4, not the infeasible three-unit plan.
    x=json.loads((OUT/'generalized_bom_candidate.json').read_text(encoding='utf-8'));x.update(B_ref=4,beta='3/2',reference_policy='one A_U and one C_U (both G coefficient1), total PRE production2',reference_status='FEASIBLE; B may remain unprotected');js('generalized_bom_candidate.json',x)
    js('evidence/candidate_schema_validation.json',dict(two_product=True,three_product=True,source_bound=small['states'][0]['bound'],cost_contract=small['cost_accounting'],solver_initialized=False))
if __name__=='__main__':run();print('Research enumeration and two frozen-schema candidate checks PASS')
