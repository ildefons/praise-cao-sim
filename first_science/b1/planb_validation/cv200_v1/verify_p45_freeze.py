"""Read-only CV200 P4/P5 audit. Use single-thread BLAS and assertions."""
import argparse
import contextlib
import io
import json
import math
from pathlib import Path
import numpy as np
from scipy.special import ndtr
import verify_p2_freeze as v
import wp3a_cmms_replay as cm

P=v.P
sha,read=v.sha,v.readj
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("archive",type=Path)
ap.add_argument("p2",type=Path)
ap.add_argument("cmms_zip",type=Path)
ap.add_argument("--historical",type=Path)
args=ap.parse_args()
p,q=args.archive,args.p2
assert sha(p/"manifest.json")=="060debafd935e53b973ea1653da82b1d9133bd949450c3b477f00bf279bb0a06"
M=read(p/"manifest.json")
plan=read(p/"plan.json")
assert M["plan"]==plan and plan["roots"]==v.ROOTS and plan["reps_per_block"]==20
assert plan["pinned_blobs"]==v.PINNED and plan["refs"]==v.REFS
assert plan["wp5h_manifest"]==v.H_HASH and plan["wp5h_plan"]==v.H_PLAN
assert plan["script_sha256"]==sha(P/"p45.py") and plan["protocol_sha256"]==sha(P/"P45_PROTOCOL.md")
for f,h in plan["runner_hashes"].items(): assert sha(P/f)==h
for stage in ("p1","p2","p3"):
    assert sha(P/(stage+"_frozen")/"manifest.json")==plan[stage+"_manifest"]
assert sha(q/"manifest.json")==plan["p2_manifest"]
assert M["summary_hashes"]=={f.name:sha(f) for f in p.glob("*.csv")}
assert M["pilot_sha256"]==sha(p/"pilot.json")
assert read(p/"pilot.json")==dict(plan_sha256=sha(p/"plan.json"),
    block_hashes={k:{"block00":h["block00"]} for k,h in M["block_hashes"].items()})
for stage,count in (("p4",9),("p5",45)):
    for i in range(10):
        label=f"block{i:02}"
        folder=p/stage/label
        files=M["block_hashes"][stage][label]
        assert len(files)==count and read(folder/"complete.json")==files
        assert {f.name for f in folder.iterdir()}==set(files)|{"complete.json"}
        for f,h in files.items(): assert sha(folder/f)==h
print("Hashes passed",flush=True)

source=cm.load_source(args.cmms_zip)
data={}
data["historical"],hist_source=v.read_reference("historical",args.historical)
data["fresh"]=v.read_reference("fresh",v.BASE/"results/b0001_original_policies_v1/01_baseline/seven_method_matrix.csv")[0]
for k,balanced in (("cmms",False),("balanced_runs",True)):
    y,table=cm.reference(source,balanced)
    digest=v.hashlib.sha256(table.to_csv(index=False,lineterminator="\n").encode()).hexdigest()
    assert digest==(plan["balanced_sha256"] if balanced else v.REFS["cmms"])
    data[k]=("cmms",y,5,4,cm.BUDGETS,cm.BASE,cm.METHODS,digest,False)
data["primary"]=data["cmms"]
assert np.sum(data["primary"][1]!=data["balanced_runs"][1])<=8
assert list(v.ALL)==plan["p5"]["policies"]
kg=v.REUSED[2]
ad=v.REUSED[3]
starts=("I1","I2R","I2C")
scores={}
init={}
worst=dict(score=0.,mse=0.,variance=0.,posterior_gap=0.)
actions=0
def close(key,a,b):
    e=float(np.max(np.abs(a-b)))
    assert e<=1e-12,(key,e)
    worst[key]=max(e,worst[key])

def validate(d,z,bs):
    y=d[1]
    m,c=y.shape
    paths,rec=z["paths"],z["recommendations"]
    assert paths.shape==(c*20,bs[-1]) and paths.dtype.kind in "iu"
    assert np.all(paths[:,:m]==np.repeat(np.arange(c),20)[:,None]+c*np.arange(m))
    assert paths.min()>=0 and paths.max()<m*c and (np.diff(np.sort(paths.astype(int),axis=1))>0).all()
    assert rec.shape==z["regret"].shape==z["pcs"].shape==(c*20,len(bs))
    assert rec.dtype.kind in "iu" and rec.min()>=0 and rec.max()<m
    truth=y.mean(1)
    regret=truth[rec]-min(truth)
    close("score",regret,z["regret"])
    assert np.array_equal(regret<=1e-12,z["pcs"])

def finite_check(d,z,bs,kind,i):
    # Condition the noisy finite vector itself, without the production latent update.
    global actions
    n,Y,H,G,_,params=d[:6]
    m,c=Y.shape
    N=20*c
    ix=np.arange(N)
    a,b,g,s,mu=params
    w,h=np.divmod(np.arange(c),G)
    K=a*a+b*b*np.equal.outer(w,w)+g*g*np.equal.outer(h,h)+s*s*np.eye(c)
    scale=K.sum(1)[0]/(K.sum(1)[0]-s*s)
    Q=np.broadcast_to(K,(N,m,c,c)).copy()
    means=np.full((N,m,c),mu)
    seen=np.zeros((N,m*c),bool)
    paths=z["paths"]
    if kind:
        first=np.repeat(np.arange(c),20)
        cells=first[:,None]
        if kind!="I1":
            second=[]
            for j,f in enumerate(first):
                opts=[l for l in range(c) if l!=f and (kind=="I2R" or (w[l]!=w[f] and h[l]!=h[f]))]
                seed=[v.ROOTS[i],int(f),j%20,2026120101,("historical","fresh","cmms").index(n)]
                second.append(opts[int(len(opts)*np.random.default_rng(seed).random())])
            cells=np.column_stack((first,second))
        assert np.array_equal(z["initial_cells"],cells)
        count=m*cells.shape[1]
        assert np.array_equal(paths[:,:count],(cells[:,:,None]+c*np.arange(m)).reshape(N,count))
        u=np.array([np.random.default_rng([v.ROOTS[i],j//20,j%20,3,0]).random(bs[-1]) for j in ix])
    for t,col in enumerate(paths.T):
        if kind and t>=count:
            # Convert finite means and innovation SDs into latent units for tie tolerance.
            post=means.mean(2)
            others=np.where(np.eye(m,dtype=bool),np.inf,post[:,None,:]).min(2)
            gap=np.abs(post-others)[:,:,None]/scale
            sd=np.abs(Q.mean(3))/np.sqrt(np.maximum(np.diagonal(Q,axis1=2,axis2=3),1e-30))/scale
            std=gap/np.maximum(sd,1e-30)
            kgv=(sd*np.exp(-std**2/2)/np.sqrt(2*np.pi)-gap*ndtr(-std)).reshape(N,-1)
            kgv[seen]=-np.inf
            ties=kgv>=kgv.max(1,keepdims=True)-1e-12
            index=(ties.sum(1)*u[:,t]).astype(int)
            assert np.all(ties[ix,col] & (ties.cumsum(1)[ix,col]==index+1)),(n,kind,i,t)
            actions+=N
        arm,cell=np.divmod(col,c)
        seen[ix,col]=True
        vec=Q[ix,arm,cell,:]
        den=vec[ix,cell]
        assert den.min()>0
        means[ix,arm]+=vec*((Y[arm,cell]-means[ix,arm,cell])/den)[:,None]
        Q[ix,arm]-=vec[:,:,None]*vec[:,None,:]/den[:,None,None]
        if kind and t+1==count: close("variance",Q[:,0].mean((1,2)),z["initial_variance"])
        if t+1 in bs:
            j=bs.index(t+1)
            post=means.mean(2)
            close("posterior_gap",post[ix,z["recommendations"][:,j]],post.min(1))
            if kind: close("mse",np.mean((post-Y.mean(1))**2,axis=1),z["mse"][:,j])

def save(n,k,records,bs):
    def stack(field):
        return np.stack([r[field].reshape(-1,20,len(bs)) for r in records],axis=1)
    scores[n,k]=stack("regret"),stack("pcs"),stack("mse") if k in starts else None,bs

def baseline(d,i,k):
    with contextlib.redirect_stdout(io.StringIO()):
        _,r=v.h.execute((d,v.ROOTS[i],"baseline",k,"additive"))
    return dict(paths=r["paths"],recommendations=r["recs"],pcs=r["pcs"],regret=r["regret"])

for n in ("historical","fresh","cmms"):
    d=data[n]
    bs=tuple(b for b in d[4] if b>=2*len(d[1]))
    assert list(bs)==plan["p4"]["budgets"][n]
    for k in starts:
        records=[]
        for i in range(10):
            with np.load(p/"p4"/f"block{i:02}"/f"{n}_{k}.npz") as f: z=dict(f)
            validate(d,z,bs)
            finite_check(d,z,bs,k,i)
            if k=="I1":
                parent=baseline(d,i,kg)
                for key,val in parent.items():
                    val=val if key=="paths" else val[:,-len(bs):]
                    assert np.allclose(z[key],val,atol=1e-12,rtol=0)
            records.append(z)
        save(n,k,records,bs)
        cells=np.vstack([z["initial_cells"] for z in records])
        w,g=np.divmod(cells,d[3])
        init[n,k]=(cells.shape[1]*len(d[1]),1+np.mean(w[:,0]!=w[:,-1]),1+np.mean(g[:,0]!=g[:,-1]),
                   np.mean([r["initial_variance"] for r in records]))
        print(n,k,"PASS",flush=True)

class Rank(v.Rank):
    def integers(self,n): return int(n*self.value)

def selector(d,k,b,i,z,model):
    # Different sample from production, using the original coefficient-space policy.
    Y=d[1]
    m,c=Y.shape
    bs=d[4] if b is None else (b,)
    pid=v.h.old.IDS[k] if k in v.REUSED else v.policy_ids("cmms")[k]
    s=(pid+3*i+bs[-1])%c
    rep=(5*pid+i+bs[-1])%20
    idx=20*s+rep
    seed=[v.ROOTS[i],s,rep,pid]+([] if b is None else [b])
    us=[np.random.default_rng(seed+[tag]).random(bs[-1]) for tag in (0,33,44)]
    hist=v.core.History(model)
    for t,ac in enumerate(z["paths"][idx]):
        a,l=divmod(int(ac),c)
        if t>=m:
            assert (a,l)==v.core.select_action(k,hist,b,tuple(Rank(u[t]) for u in us))
        hist.reveal(a,l,float(Y[a,l]))
    return bs[-1]-m

sample=0
parent_hash=read(q/"manifest.json")["block_hashes"]
fixed={}
for n in ("primary","balanced_runs"):
    d=data[n]
    model=v.core.Gaussian(v.core.Catalogue(d[6],range(5),range(4)),d[5])
    for k in v.ALL:
        records=[]
        for i in range(10):
            label=f"block{i:02}"
            parts=[]
            for b in (d[4] if k in v.TOP else (None,)):
                fn=v.file_name("cmms",k,b)
                bs=d[4] if b is None else (b,)
                if n=="primary" and k in v.REUSED:
                    z=baseline(d,i,k)
                else:
                    f=(q if n=="primary" else p/"p5")/label/fn
                    if n=="primary": assert sha(f)==parent_hash[label][fn]
                    with np.load(f) as raw: z=dict(raw)
                    assert z["audit"].shape==(3,) and z["audit"].min()>=0 and z["audit"].max()<1e-10
                    assert np.array_equal(z["checks"],[20*len(bs)])
                validate(d,z,bs)
                if k in ("random","balanced"):
                    if n=="primary": fixed[i,k]=z["paths"]
                    else: assert np.array_equal(fixed[i,k],z["paths"])
                if n=="balanced_runs":
                    finite_check(d,z,bs,None,i)
                    sample+=selector(d,k,b,i,z,model)
                parts.append(z)
            records.append({a:np.hstack([z[a] for z in parts]) for a in ("regret","pcs")})
        save(n,k,records,d[4])
        print(n,k,"PASS",flush=True)

# Compare by keys to detect duplicates, missing rows and unexpected results.
tables={}
keys=["reference","policy"]
for t,extra in dict(aggregate=[],curves=["budget"],block_means=["block"],initialization=[]).items():
    tables[t]=v.csvrows(p/(t+".csv"),keys+extra)
tables["contrasts"]=v.csvrows(p/"contrasts.csv",["family","reference","left","right","policy"])
counts={k:len(rows) for k,rows in tables.items()}
def check(table,ids,**fields):
    row=tables[table].pop(tuple(map(str,ids)))
    for key,value in fields.items():
        actual=row[key]
        if isinstance(value,(float,np.floating)):
            assert math.isclose(value,float(actual),rel_tol=0,abs_tol=1e-7 if key=="df" else 1e-12),(table,ids,key,value,actual)
        else: assert str(value)==actual,(table,ids,key,value,actual)

totals={"P4":[0,0],"P5":[0,0]}
for (n,k),(x,pc,mse,bs) in scores.items():
    stage="P4" if k in starts else "P5"
    ctx=dict(stage=stage,starts=x.shape[0])
    size=x.size if k in v.TOP else x.size//len(bs)
    totals[stage][0]+=size
    totals[stage][1]+=x.size
    m,se,df,lo,hi,be=v.interval(x,nested_x=k not in v.TOP)
    check("aggregate",(n,k),**ctx,histories=size,terminals=x.size,mean_regret=m,mean_pcs=pc.mean(),
          mean_mse=mse.mean() if mse is not None else "",se=se,df=df,lo95=lo,hi95=hi,block_se=be)
    for i,root in enumerate(v.ROOTS):
        check("block_means",(n,k,i),**ctx,root=root,mean_regret=x[:,i].mean(),pcs=pc[:,i].mean())
    for j,b in enumerate(bs):
        check("curves",(n,k,b),**ctx,mean_regret=x[...,j].mean(),pcs=pc[...,j].mean(),
              mse=mse[...,j].mean() if mse is not None else "")
    if k in starts:
        charge,w,g,var=init[n,k]
        check("initialization",(n,k),**ctx,charged=charge,first_factor_levels=w,
              second_factor_levels=g,mean_finite_variance=var)

def compare(family,n,left,right,k=""):
    paired=family!="P5_allocation"
    size=9 if paired else 15
    a,b=((left,k),(right,k)) if k else ((n,left),(n,right))
    args=(scores[a][0],scores[b][0],a[1] not in v.TOP,b[1] not in v.TOP,paired)
    m,se,df,lo,hi,be=v.interval(*args)
    l,h=v.interval(*args,alpha=.05/size)[3:5]
    check("contrasts",(family,n,left,right,k),paired=paired,mean_difference=m,se=se,df=df,
          lo95=lo,hi95=hi,lo_adjusted=l,hi_adjusted=h,family_size=size,block_se=be)
for n in ("historical","fresh","cmms"):
    for l,r in (("I2R","I1"),("I2C","I1"),("I2C","I2R")): compare("P4_initialization",n,l,r)
for k in v.ALL:
    compare("P5_reference","cmms","balanced_runs","primary",k)
    for l in (kg,ad):
        if k!=l and (l,k)!=(kg,ad): compare("P5_allocation","balanced_runs",l,k)
assert not any(tables.values()) and totals=={"P4":[26400,328800],"P5":[360000,936000]}
print(json.dumps(dict(status="CV200_P45_AUDIT_PASS",manifest_sha256=sha(p/"manifest.json"),
    verifier_sha256=sha(__file__),historical_source=hist_source,cmms_source_sha256=cm.ZIP_SHA,
    fresh_source_sha256=data["fresh"][7],verified_rows=counts,histories_and_terminals=totals,
    p4_files=90,p5_files=450,p4_joint_kg_actions=actions,p5_sample_paths=450,p5_sample_actions=sample,
    finite_posterior_decisions=328800+468000,maximum_discrepancies=worst),indent=2))
