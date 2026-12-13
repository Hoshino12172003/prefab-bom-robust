"""Plot only reconciled CSV data. Discrete capacity, no interpolation."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

DOC = Path(__file__).resolve().parents[1]/"docs/v301_phase5b"
colors = ["#156A8A","#CC5A20","#287557","#433760"]
plt.rcParams.update({"font.size":10,"font.family":"DejaVu Sans","pdf.fonttype":42,
                     "axes.spines.top":False,"axes.spines.right":False})


def read(n):
    with (DOC/f"table{n}.csv").open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def canvas(title):
    fig,ax = plt.subplots(figsize=(7.1,3.65))
    fig.subplots_adjust(left=.12,right=.97,bottom=.2,top=.72)
    fig.text(.06,.91,title,weight="bold",fontsize=13)
    fig.text(.06,.84,"Restricted synthetic Case B   /   N = D = 4   /   Due day 2",color="#445263")
    ax.set_xticks(range(5))
    ax.set_xlim(-.53,4.53)
    ax.set_xlabel("Day-0 processing capacity, k (units)",labelpad=6)
    ax.grid(axis="y",color="#d9dfe5",lw=.6)
    ax.set_axisbelow(True)
    return fig,ax


def save(fig,ax,n,cols):
    if cols:
        ax.legend(loc="lower center",bbox_to_anchor=(.5,1),ncol=cols,frameon=False,
                  handletextpad=.4,columnspacing=1.4,borderaxespad=0,fontsize=9)
    for fmt in ("pdf","png"):
        fig.savefig(DOC/f"figure{n}.{fmt}",dpi=400)
    plt.close(fig)


def plots():
    fig,ax = canvas("Worst-case on-time deliveries")
    for j,(p,name,marker) in enumerate(zip(("P1","P2","P3","OPEN"),
            ("P1  Generic","P2  Dedicated","P3  Mixed","Open"),("o","s","^","D"))):
        rows = [r for r in read(1) if r["policy"]==p]
        ax.scatter([int(r["k"])+.105*(j-1.5) for r in rows],[int(r["certified"]) for r in rows],
                   color=colors[j],marker=marker,s=50,label=name)
    ax.set(yticks=range(5),ylim=(-.3,4.3),ylabel="On-time vehicles")
    save(fig,ax,1,4)

    fig,ax = canvas("Inventory at T under the open policy after level 3")
    stock = [r for r in read(3) if r["policy"]=="OPEN"]
    bottom = [0]*5
    for j,(item,label,hatch) in enumerate(zip(("G","M_A","M_B"),("Generic G","Module A","Module B"),
                                               ("","//",".."))):
        y = [int(r[item]) for r in stock]
        bars = ax.bar(range(5),y,width=.6,bottom=bottom,color=colors[j],label=label,
                      edgecolor="white",hatch=hatch)
        ax.bar_label(bars,labels=[str(v) if v else "" for v in y],label_type="center",
                     color="white",weight="bold",bbox=dict(fc=colors[j],ec="none",pad=1))
        bottom = [a+b for a,b in zip(y,bottom)]
    ax.set(yticks=range(5),ylim=(0,4.2),ylabel="Prepared units")
    save(fig,ax,2,3)

    fig,ax = canvas("Service gain over the better pure policy")
    for j,(field,label) in enumerate((("delta_mix","Strictly mixed"),("delta_open","Open"))):
        y = [int(r[field]) for r in read(4)]
        bars = ax.bar([k+.31*(j-.5) for k in range(5)],y,width=.3,label=label,
                      color=colors[2+j],hatch="/"*j,edgecolor="white")
        ax.bar_label(bars,labels=[f"{v:+d}" if v else "0" for v in y],padding=2)
    ax.axhline(0,color="#273346",lw=.85)
    ax.set(yticks=[-1,0,1],ylim=(-1.42,1.42),ylabel="Gain (vehicles)")
    save(fig,ax,3,2)

    fig,ax = canvas("Optimal policy sets at successive objective levels")
    fig.subplots_adjust(left=.22)
    ax.grid(False)
    ax.set_ylim(2.5,-.5)
    ax.set_yticks(range(3),["L1   OTD","L2   + BD","L3   + PRE"])
    for row in read(5):
        for j in range(3):
            label = row[f"L{j+1}"]
            policies = label.split(" + ")
            for idx,p in enumerate(policies):
                ax.add_patch(plt.Rectangle((int(row["k"])-.48+idx*.96/len(policies),j-.46),
                             .96/len(policies),.92,color=colors[int(p[-1])-1]))
            ax.text(int(row["k"]),j,label,ha="center",va="center",color="white",weight="bold")
    for j,label in enumerate(("P1  Generic","P2  Dedicated","P3  Mixed")):
        ax.bar([],[],label=label,color=colors[j])
    save(fig,ax,4,3)


if __name__=="__main__":
    plots()
