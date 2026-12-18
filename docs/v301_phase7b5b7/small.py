from audit import *


def small_trace(i):
    stock=Counter()
    for lot in i.opening_lots+i.history:
        if lot.day==0:
            stock[lot.state]+=lot.quantity
    x={(0,o.assembly):o.quantity for o in i.orders.values()}
    y={(0,k):o.quantity for k,o in i.orders.items()}
    for (n,s),q in (demand(i)-stock).items():
        require(n=='zp7' and s.startswith('Q'),'unexpected shortage')
        x[0,f'seat-supplier_inv::zp7::{s}']=q
        shortage=q-stock['seat-supplier_inv',s]
        if shortage>0:
            x[0,f'seat-supplier_prod::seat-supplier_inv::{s}']=shortage
    return x,y


if __name__=='__main__':
    i=panel('Small').inst
    x,y=small_trace(i)
    print([(k,q) for k,q in x.items() if 'seat' in k[1]])
    for w in i.scenarios:
        tr=replay(i,'POST',x,y,scenario=w,protection={})
        print(w,tr.on_time,tr.backlog_vehicle_days)
