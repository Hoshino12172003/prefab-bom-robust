"""Build the actual first master for every arm. Do not solve."""
from ablate import (full, gp, LIMIT, requests, strengthen, lccg, derive, require)

data = full()
rows = derive(data)[0]
q = lccg.Request(('P_HIGH',),(),(),(),(0,100))
require(strengthen(q,rows) is q,'oracle must remain unchanged')
with gp.Env(empty=True) as env:
    env.setParam('OutputFlag',0)
    env.setParam('MemLimit',2)
    env.start()
    for arm in LIMIT:
        records = []
        gen = requests(data,arm,env,records.append)
        try:
            m = next(gen)
            n = int(arm[1])
            size = 367835 if arm=='D4' else 148481
            require(m.Status==gp.GRB.LOADED and m.NumConstrs==size+n,'row count')
            require(len(records[-1]['task']['cuts'])==n,'cut count')
            for c,cut in zip(m.getConstrs()[-n:],rows[:n],strict=True):
                row=m.getRow(c)
                require(c.Sense=='>' and c.RHS==cut.rhs,'sense or rhs')
                coeff={row.getVar(j).VarName.split('_')[0]:row.getCoeff(j) for j in range(row.size())}
                require(coeff.get('z',0)==cut.z and coeff.get('b',0)==cut.b,'targets')
                require(sorted(row.getCoeff(j) for j in range(row.size()) if row.getVar(j).VarName.startswith('I_'))==sorted(v for _,v in cut.stock),'inventory')
            print(arm,m.NumVars,m.NumConstrs,m.NumNZs,flush=True)
        finally:
            gen.close()
