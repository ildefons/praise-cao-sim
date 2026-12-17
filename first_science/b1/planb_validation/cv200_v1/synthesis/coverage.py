"""Descriptive extension of the sustained checkpoint analysis to the P1 curves."""
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parent
file=root.parent/"p1_frozen/curves.csv"
assert hashlib.sha256(file.read_bytes()).hexdigest()=="f2b2c074f92d2e6f421104ce196c4ebe8c52b58a9ec724a7412b9bac25bcd946"
data=pd.read_csv(file,float_precision="round_trip")
assert not data.duplicated(["reference","case","budget"]).any()
rows=[]
for (n,k),g in data.groupby(["reference","case"]):
    g=g.sort_values("budget")
    assert len(g)==13
    for target in (.001,.002,.004):
        good=np.maximum.accumulate(g.mean_regret.to_numpy()[::-1])[::-1]<=target
        rows.append((n,k,target,g.budget[good].min() if good.any() else ">"+str(g.budget.max())))
assert len(rows)==72
df=pd.DataFrame(rows,columns=["reference","case","target","sustained_budget"])
df.to_csv(root/"coverage.csv",index=False)
fig,axes=plt.subplots(1,3,figsize=(11.6,4.35))
colors=["#924322","#127469","#304B97"]
labels=["Exchangeable KG","KG-Balance","Structured joint KG"]
for ax,n,title in zip(axes,["historical","fresh","cmms"],["Historical prediction","Fresh prediction","CMMS scheduling"]):
    subset=data[data.reference==n]
    for j,(k,color,lab) in enumerate(zip(["D","kg_balance","F"],colors,labels)):
        s=subset[subset.case==k].sort_values("budget")
        ax.plot(s.budget,1000*s.mean_regret,["s--","^:","o-"][j],color=color,lw=1.7,ms=4,label=lab)
    ax.axhline(2,color="#596575",lw=1,ls=(0,(4,4)))
    ax.set_xticks([14,43,64,93,114] if n=="cmms" else [10,25,40,55,80])
    ax.set_ylim(-.45,1000*subset[subset.case.isin(["D","F","kg_balance"])].mean_regret.max()*1.1)
    ax.set_title(title,loc="left",weight="bold",fontsize=11)
    ax.spines[["top","right","left"]].set_visible(False)
    ax.grid(axis="y",alpha=.16)
    ax.tick_params(length=0,pad=5)
    ax.set_xlabel("Evaluations",labelpad=7)
axes[0].set_ylabel("Mean regret (× 10⁻³)",labelpad=7)
fig.legend(*axes[0].get_legend_handles_labels(),loc="upper left",bbox_to_anchor=(.055,1),ncol=3,frameon=False)
fig.text(.065,.022,"Dashed horizontal line marks the illustrative 0.002 target. Markers show tested budgets. Vertical scales differ.",fontsize=9,color="#394652")
fig.subplots_adjust(left=.065,right=.985,wspace=.22,bottom=.2,top=.8)
fig.savefig(root/"coverage.png",dpi=150)
