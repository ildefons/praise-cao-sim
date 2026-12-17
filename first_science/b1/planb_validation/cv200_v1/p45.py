"""CV200 charged initialization (P4) and balanced-run CMMS (P5)."""
import argparse
import os
import platform
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import scipy
import preflight as pf

P=Path(__file__).resolve().parent
for filename,digest in {
    "p3.py":"7eb99689107f38412ccefddb7242f0b5bad04425603a61b55720081147957943",
    "p2.py":"3159af6fea51324044375a1cbb85e978f215c8bbab942eee5f3eab1af3473acc",
    "preflight.py":"50214461cf8ccd9d7dd62fa3e78544ab76fed3a8eda6ab727145305bec4bc913",
}.items():
    pf.hashed_file(P/filename,digest)
import p3
from p3 import p2, ROOTS, R, REPO, BASE, ALL, NESTED, TOP, AD
old=p2.old
KG=p2.KG
INIT=("I1","I2R","I2C")
PAIRS=(("I2C","I2R"),("I2R","I1"),("I2C","I1"))
BALANCED="bef5427b106b6abb9026667286922f0c7264056cfaac3a94e63cfac274b38fb9"
P3_HASH="371f1d1b72c21017cc3eabe4c3d3447aa2dcd0a25dba5cfaeda47a171747529e"


def initial(d,root,kind):
    n,Y,H,G=d[:4]
    c=H*G
    first=np.repeat(np.arange(c),R)
    if kind=="I1":
        return first[:,None]
    assert kind in INIT
    cells=np.arange(c)
    second=[]
    for j,s in enumerate(first):
        valid=cells!=s if kind=="I2R" else (cells//G!=s//G)&(cells%G!=s%G)
        options=cells[valid]
        rng=np.random.default_rng([root,int(s),j%R,2026120101,("historical","fresh","cmms").index(n)])
        second.append(options[int(rng.random()*len(options))])
    return np.column_stack((first,second))


def checkpoints(d):
    return tuple(b for b in d[4] if b>=2*len(d[1]))


def initialization_case(task):
    # Same latent Gaussian recursion, absolute tie indices and arithmetic as WP5h.
    d,i,kind=task
    n,Y,H,G,_,params=d[:6]
    m,c=Y.shape
    start=initial(d,ROOTS[i],kind)
    E=len(start)
    ix=np.arange(E)
    bs=checkpoints(d)
    draws=np.array([np.random.default_rng([ROOTS[i],int(s),j%R,old.IDS[KG],0]).random(bs[-1])
                    for j,s in enumerate(start[:,0])])
    K,s2,m0,_,_=old.covariance(H,G,params,"additive")
    scale=1+s2/K.sum(1)[0]
    Q=np.broadcast_to(K,(E,m,c,c)).copy()
    M=np.full((E,m,c),m0)
    avail=np.ones_like(M,dtype=bool)
    paths=np.empty((E,bs[-1]),np.int16)
    rec=np.empty((E,len(bs)),np.int16)
    mse=np.empty(rec.shape)
    truth=Y.mean(1)
    def reveal(a,cell,t):
        assert avail[ix,a,cell].all()
        mat=Q[ix,a]
        col=mat[ix,:,cell]
        denom=s2+mat[ix,cell,cell]
        M[ix,a]+=col*((Y[a,cell]-M[ix,a,cell])/denom)[:,None]
        Q[ix,a]=mat-col[:,:,None]*col[:,None,:]/denom[:,None,None]
        avail[ix,a,cell]=False
        paths[:,t]=a*c+cell
    for j,cell in enumerate(start.T):
        for a in range(m):
            reveal(np.full(E,a),cell,j*m+a)
    # Finite mean variance from direct conditioning on the initial observations.
    T=K+s2*np.eye(c)
    def variance(obs):
        cross=T[obs].mean(1)
        return T.mean()-cross@np.linalg.solve(T[np.ix_(obs,obs)],cross)
    var=np.array([variance(o) for o in start])
    for t in range(m*start.shape[1],bs[-1]+1):
        mu=M.mean(2)
        if t in bs:
            j=bs.index(t)
            rec[:,j]=mu.argmin(1)
            mse[:,j]=np.mean((m0+scale*(mu-m0)-truth)**2,axis=1)
        if t==bs[-1]: break
        gain=Q.mean(2)**2/(s2+np.diagonal(Q,axis1=2,axis2=3))
        scores=old.kg(mu,gain)
        action=old.picks(scores.reshape(E,-1),avail.reshape(E,-1),draws[:,t])
        reveal(action//c,action%c,t)
    regret=truth[rec]-truth.min()
    return dict(paths=paths,recommendations=rec,regret=regret,pcs=regret<=1e-12,
                mse=mse,initial_variance=var,initial_cells=start)


def check_init(d,i,kind,z,parent):
    n,Y,H,G=d[:4]
    m,c=Y.shape
    bs=checkpoints(d)
    cells=initial(d,ROOTS[i],kind)
    paths=z["paths"]
    rec=z["recommendations"]
    assert np.array_equal(cells,z["initial_cells"])
    prefix=(cells[:,:,None]+c*np.arange(m)).reshape(c*R,-1)
    assert paths.shape==(c*R,bs[-1]) and paths.dtype.kind in "iu"
    assert np.array_equal(paths[:,:prefix.shape[1]],prefix)
    assert paths.min()>=0 and paths.max()<m*c and (np.diff(np.sort(paths,axis=1))>0).all()
    assert rec.shape==(c*R,len(bs)) and rec.dtype.kind in "iu" and rec.min()>=0 and rec.max()<m
    truth=Y.mean(1)
    r=truth[rec]-truth.min()
    assert np.array_equal(z["regret"],r) and np.array_equal(z["pcs"],r<=1e-12)
    for k,shape in (("mse",r.shape),("initial_variance",(c*R,))):
        assert z[k].shape==shape and np.isfinite(z[k]).all() and z[k].min()>=0
    if kind=="I1":
        for key in ("paths","recommendations","regret","pcs"):
            expected=parent[key] if key=="paths" else parent[key][:,-len(bs):]
            assert np.array_equal(z[key],expected),(n,i,key,"I1 parent")
    # Independent coefficient-space replay for one replicate at every first cell.
    model=p3.model_for(d)
    worst=0.
    for s in range(c):
        rep=(7*s+3*i)%R
        j=s*R+rep
        hist=p2.core.History(model)
        u=np.random.default_rng(np.random.SeedSequence([ROOTS[i],s,rep,3,0])).random(bs[-1])
        for t,ac in enumerate(paths[j]):
            a,b=divmod(int(ac),c)
            if t>=prefix.shape[1]:
                choice=p2.core.select_action(KG,hist,None,(p3.Rank(u[t]),None,None))
                assert choice==(a,b),(n,i,kind,s,t,"KG selector")
            hist.reveal(a,b,float(Y[a,b]))
            if t+1 in bs:
                l=bs.index(t+1)
                assert hist.finite[rec[j,l]]-hist.finite.min()<1e-12
                worst=max(worst,abs(np.mean((hist.finite-truth)**2)-z["mse"][j,l]))
    assert worst<1e-10
    return float(worst)


def init_block(data,out,wp5h,i,workers,require=False):
    folder=out/"p4"/f"block{i:02}"
    tasks=[(d,i,k) for d in data for k in INIT]
    names=[f"{d[0]}_{k}.npz" for d,_,k in tasks]
    new=not folder.exists()
    if new:
        assert not require,"Missing P4 pilot"
        folder.parent.mkdir(exist_ok=True)
        tmp=Path(tempfile.mkdtemp(dir=folder.parent,prefix=".partial-"))
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for fn,z in zip(names,pool.map(initialization_case,tasks)):
                np.savez_compressed(tmp/fn,**z)
    else:
        tmp=folder
        assert {f.name for f in folder.iterdir()}==set(names)|{"complete.json"}
    hashes={fn:pf.sha(tmp/fn) for fn in names}
    if not new: assert hashes==pf.readj(folder/"complete.json")
    for fn,(d,_,k) in zip(names,tasks):
        with np.load(tmp/fn) as raw,np.load(p3.parent_file(d,KG,None,i,wp5h,None)) as parent:
            check_init(d,i,k,dict(raw),dict(parent))
    if new:
        p2.writej(tmp/"complete.json",hashes)
        tmp.rename(folder)
    print("P4 PASS",folder.name,"2640 paths, 32880 terminals",flush=True)
    return hashes


def balanced_input(path,primary):
    pf.hashed_file(path,BALANCED)
    d=old.load("cmms",path,reconstructed=True)
    mask=np.zeros_like(d[1],dtype=bool)
    mask[-1,:8]=True
    assert np.array_equal(d[1][~mask],primary[1][~mask]) and np.any(d[1][mask]!=primary[1][mask])
    return (*d[:-1],False)


def balanced_block(d,out,wp5h,i,workers,require=False):
    folder=out/"p5"/f"block{i:02}"
    jobs=p3.jobs([d])
    new=not folder.exists()
    if new:
        assert not require,"Missing P5 pilot"
        folder.parent.mkdir(exist_ok=True)
        tmp=Path(tempfile.mkdtemp(dir=folder.parent,prefix=".partial-"))
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for fn,z in pool.map(p3.worker,[(d,k,b,ROOTS[i]) for _,k,b in jobs]):
                np.savez_compressed(tmp/fn,**z)
        p2.writej(tmp/"complete.json",{f.name:pf.sha(f) for f in tmp.iterdir()})
    else:
        tmp=folder
    expected={p3.file_name(d,k,b) for _,k,b in jobs}
    assert {f.name for f in tmp.iterdir()}==expected|{"complete.json"}
    hashes=pf.readj(tmp/"complete.json")
    assert set(hashes)==expected
    model=p3.model_for(d)
    for j,(_,k,b) in enumerate(jobs):
        fn=p3.file_name(d,k,b)
        pf.hashed_file(tmp/fn,hashes[fn])
        z=p3.read_case(tmp/fn,d,k,b)
        if k in ("random","balanced"):
            with np.load(p3.parent_file(d,k,b,i,wp5h,None)) as parent:
                assert np.array_equal(z["paths"],parent["paths"])
        p3.sample_original(d,k,b,ROOTS[i],z,model,(i+j)%20,(7*i+3*j)%R)
    if new: tmp.rename(folder)
    print("P5 PASS",folder.name,"18000 paths, 46800 terminals",flush=True)
    return hashes


def report(data,bal,out,wp5h,p2out,hashes):
    agg,curves,blocks,contrasts,init=[],[],[],[],[]
    def collect(ctx,bs,nested,records):
        # Flattened rows are start-major, then repetition, within each block.
        def stack(field):
            return np.stack([r[field].reshape(-1,R,len(bs)) for r in records],axis=1)
        x,pc=stack("regret"),stack("pcs")
        mse=stack("mse") if "mse" in records[0] else None
        assert x.shape==(ctx["starts"],10,R,len(bs))
        m,se,df,lo,hi,be=p2.summarize(x,nested_x=nested)
        agg.append(dict(**ctx,histories=x.size//len(bs) if nested else x.size,terminals=x.size,
            mean_regret=m,mean_pcs=pc.mean(),mean_mse="" if mse is None else mse.mean(),
            se=se,df=df,lo95=lo,hi95=hi,block_se=be))
        for j,b in enumerate(bs):
            curves.append(dict(**ctx,budget=b,mean_regret=x[...,j].mean(),pcs=pc[...,j].mean(),
                               mse="" if mse is None else mse[...,j].mean()))
        for i,root in enumerate(ROOTS):
            blocks.append(dict(**ctx,block=i,root=root,mean_regret=x[:,i].mean(),pcs=pc[:,i].mean()))
        return x

    def contrast(family,ref,left,right,x,y,paired,size):
        args=(x,y,left not in TOP,right not in TOP,paired)
        m,se,df,lo,hi,be=p2.summarize(*args)
        l,h=p2.summarize(*args,alpha=.05/size)[3:5]
        contrasts.append(dict(family=family,reference=ref,left=left,right=right,
            paired=paired,mean_difference=m,se=se,df=df,lo95=lo,hi95=hi,
            family_size=size,lo_adjusted=l,hi_adjusted=h,block_se=be))

    for d in data:
        n=d[0]
        results={}
        for k in INIT:
            records=[]
            for i in range(10):
                with np.load(out/"p4"/f"block{i:02}"/f"{n}_{k}.npz") as z:
                    records.append(dict(z))
            ctx=dict(stage="P4",reference=n,policy=k,starts=d[1].shape[1])
            results[k]=collect(ctx,checkpoints(d),True,records)
            cells=np.vstack([r["initial_cells"] for r in records])
            init.append(dict(**ctx,charged=len(d[1])*cells.shape[1],
                first_factor_levels=1+np.mean(cells[:,0]//d[3]!=cells[:,-1]//d[3]),
                second_factor_levels=1+np.mean(cells[:,0]%d[3]!=cells[:,-1]%d[3]),
                mean_finite_variance=np.mean([r["initial_variance"] for r in records])))
        for l,r in PAIRS:
            contrast("P4_initialization",n,l,r,results[l],results[r],True,9)

    results={}
    for label,d in (("primary",data[-1]),("balanced_runs",bal)):
        for k in ALL:
            records=[]
            for i in range(10):
                parts=[]
                for b in ((None,) if k in NESTED else d[4]):
                    f=(p3.parent_file(d,k,b,i,wp5h,p2out) if label=="primary" else
                       out/"p5"/f"block{i:02}"/p3.file_name(d,k,b))
                    parts.append(p3.read_case(f,d,k,b,base=label=="primary"))
                records.append({a:np.hstack([z[a] for z in parts]) for a in ("regret","pcs")})
            ctx=dict(stage="P5",reference=label,policy=k,starts=20)
            results[label,k]=collect(ctx,d[4],k in NESTED,records)
    for k in ALL:
        contrast("P5_reference",k,k,k,results["balanced_runs",k],results["primary",k],True,9)
        contrasts[-1].update(reference="cmms",left="balanced_runs",right="primary",policy=k)
    for l in (KG,AD):
        for r in ALL:
            if l==r or (l==KG and r==AD): continue
            contrast("P5_allocation","balanced_runs",l,r,results["balanced_runs",l],
                     results["balanced_runs",r],False,15)
    for row in contrasts: row.setdefault("policy","")
    assert [len(t) for t in (agg,curves,blocks,contrasts,init)]==[27,345,270,33,9]
    for stage,h,t in (("P4",26400,328800),("P5",360000,936000)):
        subset=[r for r in agg if r["stage"]==stage]
        assert sum(r["histories"] for r in subset)==h and sum(r["terminals"] for r in subset)==t
    tables=dict(aggregate=agg,curves=curves,block_means=blocks,contrasts=contrasts,initialization=init)
    for name,rows in tables.items(): p3.csvwrite(out,name,rows)
    p2.writej(out/"manifest.json",dict(plan=pf.readj(out/"plan.json"),block_hashes=hashes,
        pilot_sha256=pf.sha(out/"pilot.json"),summary_hashes={k+".csv":pf.sha(out/(k+".csv")) for k in tables}))
    print("CV200_P45_COMPLETE: P4 328800 terminals, P5 468000 balanced + 468000 primary")


def selftest():
    rng=np.random.default_rng(42)
    for n,m,H,G,param in (("historical",7,3,4,old.BASE_P),("cmms",6,5,4,old.BASE_C)):
        d=(n,rng.random((m,H*G)),H,G,(m+2,2*m+1,3*m,m*H*G-1),param,tuple(range(m)),"test",False)
        base=p3.run_case(d,KG,None,ROOTS[0])
        for kind in INIT:
            z=initialization_case((d,0,kind))
            check_init(d,0,kind,z,base)
            first,last=z["initial_cells"][:,0],z["initial_cells"][:,-1]
            if kind!="I1": assert np.all(first!=last)
            if kind=="I2C": assert np.all((first//G!=last//G)&(first%G!=last%G))
        model=p3.model_for(d)
        for _,k,b in p3.jobs([d]):
            raw=p3.run_case(d,k,b,ROOTS[0])
            p3.sample_original(d,k,b,ROOTS[0],raw,model,H*G-1,4)
    print("CV200_P45_SELFTEST_PASS: three charged starts, both geometries, nine selectors")

def main():
    home=Path.home()/"praise"
    ap=argparse.ArgumentParser(description=__doc__)
    mode=ap.add_mutually_exclusive_group(required=True)
    for k in ("selftest","pilot","complete"): mode.add_argument("--"+k,action="store_true")
    ap.add_argument("--wp5h",type=Path,default=home/"wp5h_precision_v1")
    ap.add_argument("--wp5f",type=Path,default=home/"wp5f_range_prior_v1")
    ap.add_argument("--historical",type=Path,default=home/"planb_b1_fixed_budget_v1/seven_method_matrix.csv")
    ap.add_argument("--fresh",type=Path,default=BASE/"results/b0001_original_policies_v1/01_baseline/seven_method_matrix.csv")
    ap.add_argument("--cmms",type=Path,default=home/"wp3a_cmms_2026_11_27_v1/reference/primary.csv")
    ap.add_argument("--p1",type=Path,default=home/"cv200_p1_v1")
    ap.add_argument("--p2",type=Path,default=home/"cv200_p2_v1")
    ap.add_argument("--out",type=Path,default=home/"cv200_p45_v1")
    ap.add_argument("--workers",type=int,default=3)
    ap.add_argument("--balanced",type=Path)
    args=ap.parse_args()
    if args.selftest: selftest();return
    assert args.workers>0
    subprocess.run([sys.executable,str(P/"preflight.py"),"--repo",str(REPO),"--wp5h",str(args.wp5h),"--wp5f",str(args.wp5f),
        "--historical",str(args.historical),"--fresh",str(args.fresh),"--cmms",str(args.cmms)],check=True)
    pf.hashed_file(args.wp5h/"manifest.json",p2.WP5H_MANIFEST)
    pf.hashed_file(args.wp5h/"plan.json",p2.WP5H_PLAN)
    pf.hashed_file(args.p1/"manifest.json",p2.P1_MANIFEST)
    pf.hashed_file(args.p2/"manifest.json",p3.P2_MANIFEST)
    data=[p2.old.load(n,f) for n,f in (("historical",args.historical),("fresh",args.fresh),("cmms",args.cmms))]
    m2=pf.readj(args.p2/"manifest.json"); plan2=pf.readj(args.p2/"plan.json")
    assert m2["plan"]==plan2
    for f,digest in m2["summary_hashes"].items(): pf.hashed_file(args.p2/f,digest)
    for i in range(10):
        label=f"block{i:02d}"
        assert p2.verify_block(args.p2/label,i,data)==m2["block_hashes"][label]
    print("CV200_P45_PARENT_ARCHIVES_PASS: WP5h and all 1200 P2 raw files verified",flush=True)
    versions=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__)
    assert versions==pf.readj(args.wp5h/"plan.json")["versions"]==plan2["versions"]
    thread={k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")}
    assert all(v=="1" for v in thread.values())
    pf.hashed_file(P/"p3_frozen/manifest.json",P3_HASH)
    balanced=args.balanced or args.cmms.with_name("balanced.csv")
    bal=balanced_input(balanced,data[-1])
    plan=dict(script_sha256=pf.sha(__file__),protocol_sha256=pf.sha(P/"P45_PROTOCOL.md"),
        runner_hashes={f:pf.sha(P/f) for f in ("p3.py","p2.py","preflight.py")},
        pinned_blobs=p2.PINNED,wp5h_manifest=p2.WP5H_MANIFEST,wp5h_plan=p2.WP5H_PLAN,
        p1_manifest=p2.P1_MANIFEST,p2_manifest=p3.P2_MANIFEST,p3_manifest=P3_HASH,
        refs={d[0]:d[7] for d in data},balanced_sha256=BALANCED,versions=versions,
        thread_environment=thread,roots=list(ROOTS),reps_per_block=R,
        p4=dict(policy=KG,starts=list(INIT),pairs=[list(x) for x in PAIRS],
                budgets={d[0]:list(checkpoints(d)) for d in data},second_seed_tag=2026120101,
                histories=26400,terminals=328800),
        p5=dict(policies=list(ALL),nested=list(NESTED),top2=list(TOP),budgets=list(bal[4]),
                balanced_histories=180000,balanced_terminals=468000,
                primary_histories=180000,primary_terminals=468000))
    out=args.out.resolve()
    for frozen in (args.wp5h,args.wp5f,args.p1,args.p2,REPO,args.historical,args.fresh,args.cmms,balanced,home/"cv200_p3_v1"):
        f=frozen.resolve()
        assert out!=f and f not in out.parents and out not in f.parents,"Use separate output directory"
    if out.exists():
        assert pf.readj(out/"plan.json")==plan,"Resume plan mismatch"
    else:
        assert args.pilot,"Run --pilot first"
        out.mkdir(parents=True,exist_ok=False)
        p2.writej(out/"plan.json",plan)
    hashes={"p4":{},"p5":{}}
    def block(i):
        label=f"block{i:02}"
        hashes["p4"][label]=init_block(data,out,args.wp5h,i,args.workers,args.complete and i==0)
        hashes["p5"][label]=balanced_block(bal,out,args.wp5h,i,args.workers,args.complete and i==0)
    block(0)
    gate=out/"pilot.json"
    pilot=dict(plan_sha256=pf.sha(out/"plan.json"),block_hashes=hashes)
    if gate.exists() or args.complete:
        assert pf.readj(gate)==pilot,"Pilot record mismatch"
    else:
        p2.writej(gate,pilot)
    if args.pilot:
        print("CV200_P45_PILOT_PASS: P4 and P5 block00 verified, no production summary")
        return
    for i in range(1,10): block(i)
    report(data,bal,out,args.wp5h,args.p2,hashes)


if __name__=="__main__":
    main()
