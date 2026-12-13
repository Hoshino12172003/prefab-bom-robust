"""English research figures. Only read the reconciled results, never optimize."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

DOC = Path(__file__).resolve().parents[1]/"docs/v301_phase5c2"
STATUS = dict(DIRECT_NEW="D",DIRECT_HISTORICAL="H",CONTAINMENT_CERTIFIED="C",
              ANALYTICAL_ZERO="Z",ANALYTICAL_INFEASIBLE="X")
POL = ("P1","P2","P3","OPEN")
INK,BLUE,GREEN,ORANGE = "#20334a","#116793","#197656","#ad431d"
plt.rcParams.update({"pdf.fonttype":42,"font.size":9,"axes.spines.top":False,
                     "axes.spines.right":False,"axes.labelcolor":INK,"text.color":INK})


def write(name,rows):
    with (DOC/(name+".csv")).open("w",newline="",encoding="utf8") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def derive():
    with (DOC/"results.csv").open() as f:
        rows = list(csv.DictReader(f))
    index = {(int(r["k"]),float(r["budget"]),r["policy"]):r for r in rows}
    assert len(index)==len(rows)==320
    grid = sorted({b for k,b,p in index})
    allrows,thresholds = [],[]
    for k in range(5):
        panel = []
        for b in grid:
            raw = [index[k,b,p] for p in POL]
            methods = "".join(STATUS[r["status"]] for r in raw)
            scores = [(-int(r["OTD"]),int(r["BD"]),float(r["PRE"])) if r["OTD"] else None for r in raw]
            forms = []
            for j in (1,2,3):
                best = min(s[:j] for s in scores[:3] if s)
                assert best==scores[3][:j]
                forms.append("".join(str(i+1) for i,s in enumerate(scores[:3]) if s and s[:j]==best))
            z,bd,cost = scores[3]
            pure = -min(scores[0][0],scores[1][0])
            mix = -scores[2][0]-pure if scores[2] else None
            op = raw[3]
            g,a,m = [int(op[v]) for v in ("G","A","B")]
            assert bd==48-5*(g+a+m)+z
            panel.append(dict(k=k,budget=b,L1=forms[0],L12=forms[1],L123=forms[2],
                              OTD=-z,BD=bd,PRE=cost,G=g,A=a,B=m,pure=pure,mix=mix,open_gain=-z-pure,
                              relative_mix=mix/pure if pure and mix is not None else None,
                              method_P1_P2_P3_OPEN=methods,source=op["source"]))
        assert all(u["OTD"]<=v["OTD"] for u,v in zip(panel,panel[1:]))
        for r in panel:
            assert (r["open_gain"]>0)==((k==1 and 4.75<=r["budget"]<7) or (k==2 and r["budget"]>=6))
        for q in range(1,5):
            first = next((r for r in panel if r["OTD"]>=q),None)
            theory = (1.25*min(q,k)+3.5*max(q-k,0)) if q+max(q-k,0)<=4 else None
            assert theory==(first["budget"] if first else None)
            thresholds.append(dict(k=k,q=q,minimum=theory,method=first["method_P1_P2_P3_OPEN"][3]
                                   if first else "X",actual_PRE_at_threshold=first["PRE"] if first else None,
                                   source=first["source"] if first else "material bound"))
        allrows.append(panel)
    write("regions",[r for panel in allrows for r in panel])
    write("minimum",thresholds)
    return grid,allrows,thresholds


def export(fig,j,title,note):
    fig.suptitle(title,x=.06,y=.99,ha="left",fontsize=12,weight="bold")
    fig.text(.06,.018,"Restricted synthetic Case B   /   N = D = 4     •     "+note,fontsize=8)
    fig.savefig(DOC/f"figure{j}.pdf")
    fig.savefig(DOC/f"figure{j}.png",dpi=400)
    plt.close(fig)


def markers(ax,x,y,methods):
    for a,b,key in zip(x,y,methods):
        ax.plot(a,b,marker=dict(D="o",C="o",H="s",Z="x")[key],mec=INK,
                mfc="white" if key=="C" else INK,ms=4.3,clip_on=False)


def figures():
    grid,panels,thresholds = derive()
    labels = [f"{x:g}" for x in grid]
    for j,fields in [(1,["L1","L12","L123"]),(2,["mix"])]:
        fig,axs = plt.subplots(len(fields),1,figsize=(7.15,6.8 if j==1 else 3.35),squeeze=False)
        fig.subplots_adjust(top=.90 if j==1 else .78,bottom=.14 if j==1 else .29,left=.09,right=.98,hspace=.43)
        for idx,field in enumerate(fields):
            ax = axs[idx,0]
            ax.set(xlim=(0,16),ylim=(5,0),yticks=[v+.5 for v in range(5)],yticklabels=range(5),ylabel="Capacity k")
            ax.set_xticks([v+.5 for v in range(16)],labels if field==fields[-1] else [""]*16,rotation=55)
            ax.tick_params(length=0,labelsize=8)
            ax.set_title(["L1   On-time service","L1 + L2   Backorder reduction","L1 + L2 + L3   Preparation spending"][idx]
                         if j==1 else "P3 minus the better pure policy   /   vehicles",loc="left",fontsize=9)
            for k,panel in enumerate(panels):
                for t,row in enumerate(panel):
                    v = row[field]
                    if j==1:
                        color = {"1":BLUE,"2":ORANGE,"3":GREEN}.get(v,"#e5ecf4")
                        label = "/".join(v)
                    else:
                        color = {1:GREEN,0:"#e5ecf4",-1:ORANGE,-2:"#732941",None:"#f5f4ee"}[v]
                        label = "X" if v is None else ("+1" if v==1 else str(v))
                    ax.add_patch(Rectangle((t,k),1,1,fc=color,ec="white"))
                    ax.text(t+.5,k+.5,label,ha="center",va="center",fontsize=8,
                            color="white" if color in (BLUE,GREEN,ORANGE,"#732941") else INK)
        fig.text(.09,.067 if j==1 else .12,"Budget grid   /   equally spaced columns; see regions.csv for certificate types",fontsize=8)
        export(fig,j,"Optimal policy domains across budget and capacity" if j==1 else "Strict mixed-inventory advantage",
               "1 generic, 2 dedicated, 3 mixed; slash = tie" if j==1 else "X infeasible; 0 tie; negative = loss")
    for j in (3,4,6):
        fig,axs = plt.subplots(5,1,figsize=(7.15,6.8),sharex=True)
        fig.subplots_adjust(top=.89,bottom=.15,left=.10,right=.91,hspace=.23)
        for k,(panel,ax) in enumerate(zip(panels,axs)):
            def series(field):
                return [r[field] for r in panel]
            ax.set_xlim(-.05,8.07)
            ax.set_ylabel(f"k = {k}",rotation=0,labelpad=20,va="center")
            ax.grid(axis="x",color="#dde3eb",lw=.5)
            ax.set_axisbelow(True)
            if j==4:
                ax.axvspan(0,3,fc="#f5f4ee",hatch="//",ec="#dadada")
                ax.text(1.5,.25,"Infeasible",ha="center",fontsize=8)
                ax.set(ylim=(-2.4,1.4),yticks=[-2,-1,0,1])
                ax.step(grid,series("mix"),where="post",color=GREEN,lw=1.8)
                markers(ax,grid[4:],series("mix")[4:],[s[2] for s in series("method_P1_P2_P3_OPEN")[4:]])
            else:
                ax.set(ylim=(-.3,4.5),yticks=[0,2,4])
                if j==6:
                    ax.stackplot(grid,series("G"),series("A"),series("B"),step="post",colors=[BLUE,ORANGE,GREEN],alpha=.8)
                    ax = ax.twinx()
                    ax.set(ylim=(-.4,8.5),yticks=[0,4,8])
                y = series("OTD" if j==3 else "PRE")
                ax.step(grid,y,where="post",color=INK,lw=1.45)
                markers(ax,grid,y,[s[-1] for s in series("method_P1_P2_P3_OPEN")])
        axs[-1].set_xticks(grid,labels,rotation=60,fontsize=8)
        fig.text(.1,.06,"Preparation budget   /   right-continuous steps; markers show evidence at grid values",fontsize=8)
        fig.text(.06,.931,{3:"Open policy   /   vehicles",4:"P3 minus the better pure policy   /   vehicles",
                           6:"Open policy   /   left: G (blue), A (orange), B (green)   •   right: PRE cost (line)"}[j])
        export(fig,j,{3:"Worst-case on-time deliveries",4:"Mixed-inventory gain across preparation budgets",
                      6:"Prepared inventory at T and expenditure"}[j],"● new   ○ nested   ■ historical   × zero")
    fig,ax = plt.subplots(figsize=(7.15,3.3))
    fig.subplots_adjust(left=.12,right=.97,top=.79,bottom=.24)
    ax.set(xlim=(-.5,4.5),ylim=(.5,4.5),xticks=range(5),yticks=range(1,5),
           xlabel="Day-0 processing capacity, k",ylabel="Target service, q")
    for r in thresholds:
        k,q,y = r["k"],r["q"],r["minimum"]
        ax.add_patch(Rectangle((k-.5,q-.5),1,1,fc="#e8eef3" if y is None else BLUE,ec="white"))
        ax.text(k,q,"X" if y is None else f"{y:g}   {r['method']}",ha="center",va="center",color=INK if y is None else "white")
    export(fig,5,"Minimum preparation budget by service target","Open policy   /   C nested, X unreachable")


if __name__=="__main__":
    figures()
