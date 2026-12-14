"""Necessary cuts, not scenario optima."""
from generate import *
from prefab_v301.adapter import InputError

def cut(i,w):
    caps=i.scenarios[w].post_caps
    prod='battery-supplier_prod'
    inv='battery-supplier_inv'
    trans='battery-supplier_trans'
    arrivals=defaultdict(Counter)
    for l in i.history+i.opening_lots:
        arrivals[l.day][l.state]+=l.quantity
    need=Counter()
    for o in i.orders.values():
        need[o.due]+=o.quantity*dict(o.required_inputs).get(('zp7','BEV'),0)
    stock=Counter()
    made=sent=due=pool=0
    profile=[]
    recipe=dict(i.activities[prod+'::'+inv+'::BEV'].inputs)
    assert all(caps['BUY@'+trans][t]<=caps[trans+'->'+prod][t] for t in i.post_days)
    assert all(len({x[state]//q for state,q in recipe.items()})==1 and all(x[state]%q==0 for state,q in recipe.items()) for x in arrivals.values())
    assert not any(l.state[0]==trans for l in i.opening_lots+i.history)
    for t in range(max(need)+1):
        stock.update(arrivals[t])
        stock[inv,'BEV']+=made
        stock['zp7','BEV']+=sent
        pool+=min(caps['BUY@'+trans][t],caps[trans+'->'+prod][t])
        arrivals[t+20]['relaxed','cells']+=pool
        pool=0
        kits=min(stock[s]//q for s,q in recipe.items())+stock['relaxed','cells']//20
        made=min(kits,caps[prod+'->'+inv][t])
        from_source=min(made,min(stock[s]//q for s,q in recipe.items()))
        for s,q in recipe.items():
            stock[s]-=q*from_source
        stock['relaxed','cells']-=20*(made-from_source)
        sent=min(stock[inv,'BEV'],caps[inv+'->zp7'][t])
        stock[inv,'BEV']-=sent
        due+=need[t]
        profile.append(max(0,due-stock['zp7','BEV']))
    return max(profile)


with (OUT/'cuts.csv').open('w',newline='') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow(['id','scenario','fixed_witness_overloaded_slots','BEV_missed_deadline_lower_bound'])
    for T in (14,28,42,56):
        u=expand(T)
        starts=backward(u)
        b,loads=balance(u,starts)
        obj=json.loads((OUT/f'overlay_{T}.json').read_text())
        assert obj['BAL']==b.experiment_sha256 and obj['status']=='WITNESS_PASS'
        assert all(obj['rhs'][i.experiment_id]=={w:s.rhs_sha256 for w,s in i.scenarios.items()} for i in (u,b))
        assert len(set(obj['rhs'][b.experiment_id].values()))==7
        assert cut(b,'NR')==0 and cut(u,'NR')>=1552
        for i in (u,b):
            for w,s in i.scenarios.items():
                overload=sum(q>s.post_caps[r][t] for (t,r),q in loads.items() if t>=0)
                miss=cut(i,w)
                writer.writerow([i.experiment_id,w,overload if i is b else 'NA',miss])
        print(T,cut(u,'NR'),[cut(b,w) for w in b.scenarios])
        if T==14:
            deliveries={(o.due,o.id):o.quantity for o in b.orders.values()}
            post={k:n for k,n in starts.items() if k[0]>=0}
            for bad in (replace(b,history=u.history),replace(b,plan=u.plan),replace(b,post_nominal_caps=u.post_nominal_caps,scenarios=u.scenarios)):
                try:
                    replay(bad,'POST',post,deliveries,scenario='NR',protection={})
                except InputError as e:
                    print('rejected',e)
                else:
                    raise AssertionError("missing guard")


