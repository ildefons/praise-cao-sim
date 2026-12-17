"""Audit unpacked CV200 P3 and P2 evidence. Run with BLAS threads set to one."""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
import verify_p2_freeze as v
import p3 as g

P=Path(__file__).resolve().parent
sha,read=v.sha,v.readj
digest="371f1d1b72c21017cc3eabe4c3d3447aa2dcd0a25dba5cfaeda47a171747529e"
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("p3",type=Path)
ap.add_argument("p2",type=Path)
ap.add_argument("--historical",type=Path)
ap.add_argument("--cmms",type=Path)
args=ap.parse_args()
p,q=args.p3,args.p2
assert sha(p/"manifest.json")==digest and sha(q/"manifest.json")==g.P2_MANIFEST
M=read(p/"manifest.json")
plan=read(p/"plan.json")
assert M["plan"]==plan
for key,f in zip(("script","protocol","p2","preflight"),("p3.py","P3_PROTOCOL.md","p2.py","preflight.py")):
    assert plan[key+"_sha256"]==sha(P/f)
for key,val in dict(refs=v.REFS,roots=list(v.ROOTS),reps_per_block=20,pinned_blobs=v.PINNED,
    grid_blobs=g.GRID_BLOBS,policies=list(v.ALL),scenarios=list(g.SCENARIOS),top2=list(v.TOP),
    nested=list(v.ALL[:6]),wp5h_manifest=v.H_HASH,wp5h_plan=v.H_PLAN,p1_manifest=v.P1_HASH,p2_manifest=g.P2_MANIFEST).items():
    assert plan[key]==val,key
assert M["summary_hashes"]=={f.name:sha(f) for f in p.glob("*.csv")}
assert sha(p/"base_regression.json")==M["baseline_regression_sha256"]
reg=read(p/"base_regression.json")["exact_paths_recommendations_regret_pcs"]
parent=read(q/"manifest.json")["block_hashes"]
assert len(reg)==135
for i in range(10):
    label=f"block{i:02}"
    for f,h in parent[label].items():
        assert sha(q/label/f)==h
        if not i and f.endswith(".npz"): assert reg[f]==h
for s in g.NEW:
    for i in range(10):
        label=f"block{i:02}"
        directory=p/s/label
        hashes=M["block_hashes"][s][label]
        assert read(directory/"complete.json")==hashes
        assert {f.name for f in directory.iterdir()}==set(hashes)|{"complete.json"}
        assert {f for f in hashes if f.endswith(".npz")}==set(reg)
        for f,h in hashes.items(): assert sha(directory/f)==h
        if not i:
            a=read(directory/"regression.json")
            assert (a["scenario"],a["sampled_paths"],a["sampled_actions"],a["sampled_terminals"])==(s,135,6555,351)
print("File hashes passed",flush=True)
cases={}
sources={}
sample=np.zeros(2,dtype=int)
worst=0.
for n,path in zip(("historical","fresh","cmms"),(args.historical,v.BASE/"results/b0001_original_policies_v1/01_baseline/seven_method_matrix.csv",args.cmms)):
    d,sources[n]=v.read_reference(n,path)
    Y=d[1]; m,c=Y.shape
    truth=Y.mean(axis=1)
    fixed={}
    for si,s in enumerate(g.SCENARIOS):
        name,param=g.setting(n,s)
        assert plan["settings"][n][s]==dict(original_name=name,params=list(param))
        model=v.core.Gaussian(v.core.Catalogue(d[6],range(d[2]),range(d[3])),param)
        for k in v.ALL:
            x=np.empty((c,10,20,13))
            pc=np.empty_like(x)
            err=0.
            for i,root in enumerate(v.ROOTS):
                for j,b in enumerate(d[4] if k in v.TOP else [None]):
                    fn=v.file_name(n,k,b)
                    if si==0 and k in v.REUSED:
                        _,raw=v.h.execute((d,root,"baseline",k,"additive"))
                        z=dict(paths=raw["paths"],recommendations=raw["recs"],regret=raw["regret"],pcs=raw["pcs"],audit=raw["audit"])
                    else:
                        f=(p/s if si else q)/f"block{i:02}"/fn
                        with np.load(f,allow_pickle=False) as raw:
                            z=dict(raw)
                        assert np.array_equal(z["checks"],[c*(1 if b else 13)])
                    paths,rec,r,ok,a=[np.asarray(z[t]) for t in ("paths","recommendations","regret","pcs","audit")]
                    L=1 if b else 13
                    assert paths.shape==(c*20,b or d[4][-1]) and paths.dtype.kind in "iu"
                    assert rec.shape==r.shape==ok.shape==(20*c,L) and rec.dtype.kind in "iu"
                    assert paths.min()>=0 and paths.max()<m*c and rec.min()>=0 and rec.max()<m
                    assert np.all(paths[:,:m]==np.arange(m)*c+np.repeat(np.arange(c),20)[:,None])
                    assert np.all(np.diff(np.sort(paths.astype(int),axis=1))>0)
                    assert a.shape==(3,) and a.min()>=0 and a.max()<1e-10
                    err=max(err,float(a.max()))
                    score=truth[rec]-truth.min()
                    assert np.array_equal(ok,score<=1e-12) and np.max(abs(r-score))<1e-12
                    worst=max(worst,float(np.max(abs(r-score))))
                    x[:,i,:,j:j+L]=r.reshape(c,20,L)
                    pc[:,i,:,j:j+L]=ok.reshape(c,20,L)
                    if k in ("random","balanced"):
                        if not si: fixed[i,k]=paths
                        else: assert np.array_equal(paths,fixed[i,k])
                    if si and i==9:
                        sample+=g.sample_original(g.configured(d,s),k,b,root,z,model,(si+5*j+2)%c,(si*3+j+6)%20)
            cases[n,s,k]=(x,pc,err,d[4])
        print(n,s,flush=True)

# Compare by key so that missing or duplicate rows cannot pass.
tables={}
for t,extra in dict(aggregate=["policy"],audit=["policy"],curves=["policy","budget"],
        block_means=["policy","block"],within_prior_contrasts=["right"],
        prior_vs_base_contrasts=["policy"],robustness=[]).items():
    tables[t]=v.csvrows(p/(t+".csv"),["reference","scenario"]+extra)
counts={k:len(a) for k,a in tables.items()}
def check(t,*ids,**values):
    row=tables[t].pop((n,s,*map(str,ids)))
    assert row["original_scenario"]==g.setting(n,s)[0]
    for key,val in values.items():
        a=row[key]
        if isinstance(val,(float,np.floating)):
            assert math.isclose(float(a),val,rel_tol=0,abs_tol=1e-7 if key=="df" else 1e-12),(t,n,s,ids,key,a,val)
        else: assert a==str(val),(t,key,a,val)

def stats(x,y=None,k2=None,paired=False):
    a=(x,y,k not in v.TOP,k2 not in v.TOP,paired)
    mu,se,df,lo,hi,bs=v.interval(*a)
    out=dict(se=se,df=df,lo95=lo,hi95=hi,block_se=bs)
    if y is None: return dict(out,mean_regret=mu)
    F,G=(39,351) if paired else (42,336)
    l,h=v.interval(*a,alpha=.05/F)[3:5]
    u,w=v.interval(*a,alpha=.05/G)[3:5]
    return dict(out,mean_difference=mu,paired=paired,family_size=F,global_family_size=G,
        lo_adjusted=l,hi_adjusted=h,lo_global=u,hi_global=w)

ad=v.REUSED[3]
totals=np.zeros((2,2),dtype=int)
for n in sources:
    for s in g.SCENARIOS:
        means={}
        for k in v.ALL:
            x,pc,e,budgets=cases[n,s,k]
            means[k]=x.mean()
            src="CV200_P3" if s!="base" else ("WP5h" if k in v.REUSED else "CV200_P2")
            paths=x.size if k in v.TOP else x.size//13
            totals[int(s=="base")]+=[paths,x.size]
            check("aggregate",k,source=src,mean_pcs=pc.mean(),**stats(x))
            check("audit",k,source=src,paths=paths,terminals=x.size,max_recorded_error=e)
            for i,root in enumerate(v.ROOTS):
                check("block_means",k,i,root=root,mean_regret=x[:,i].mean(),mean_pcs=pc[:,i].mean())
            for j,b in enumerate(budgets):
                check("curves",k,b,mean_regret=x[...,j].mean(),pcs=pc[...,j].mean())
            if s!="base":
                check("prior_vs_base_contrasts",k,contrast="scenario minus base",**stats(x,cases[n,"base",k][0],k,True))
        k=ad
        for other in v.ALL:
            if other!=ad:
                check("within_prior_contrasts",other,left=ad,**stats(cases[n,s,ad][0],cases[n,s,other][0],other))
        top=min(v.TOP,key=means.get)
        best=min(means,key=means.get)
        check("robustness",adaptive_regret=means[ad],joint_regret=means[v.REUSED[2]],uniform_regret=means[v.REUSED[4]],
            random_regret=means["random"],balanced_regret=means["balanced"],informed_regret=means["informed"],
            best_top2_policy=top,best_top2_regret=means[top],adaptive_minus_best_top2=means[ad]-means[top],
            adaptive_rank_of_nine=1+sum(a<means[ad]-1e-12 for a in means.values()),best_policy=best,best_regret=means[best])
assert not any(tables.values())
assert totals.tolist()==[[5148000,13384800],[396000,1029600]]
assert sample.tolist()==[85215,4563]
print(json.dumps(dict(status="CV200_P3_AUDIT_PASS",manifest_sha256=digest,reference_sources=sources,
    verified_rows=counts,new_files=17550,p2_files=1200,regenerated_wp5h_files=150,
    new_histories_and_terminals=totals[0].tolist(),base_histories_and_terminals=totals[1].tolist(),
    maximum_scoring_difference=worst,block09_sample_paths=1755,selector_actions=int(sample[0]),
    sampled_recommendations=int(sample[1]),verifier_sha256=sha(__file__)),indent=2))
