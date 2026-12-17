#!/usr/bin/env python3
"""CV200 P3: full original 14-setting prior grid, nine policies, 200 replicates."""
import argparse
import ast
import contextlib
import csv
import importlib.util
import io
import json
import math
import os
import platform
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import scipy
import preflight as pf

P=Path(__file__).resolve().parent
BASE=P.parent
REPO=P.parents[3]
P2_MANIFEST="41b6eeab48f5d6874778d7c1d4e382eda7540277276c39151be77410195381b3"
P2_SCRIPT="e537b55bfcebfaa44fe6b67eba688e04fc72d644"
GRID_BLOBS={"b1_prior_sensitivity_replay_v1.py":"9676ffd08fa321aeb6737ca56a5d9589b6865ea4",
            "wp3a_cmms_replay.py":"65c1503aed9a49a7049b02e71954697d74a28d5c"}
if not __debug__: raise RuntimeError("Run with assertions enabled")
assert pf.blob(P/"p2.py")==P2_SCRIPT
for f,sha in GRID_BLOBS.items(): assert pf.blob(BASE/f)==sha, f
import p2
spec=importlib.util.spec_from_file_location("cv200_p3_wp5h",BASE/"wp5h_precision_v1/replay.py")
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
h.verify_engine()
R=p2.R; ROOTS=p2.ROOTS; TOL=p2.TOL
NESTED=p2.NESTED; TOP=p2.TOP; ALL=p2.REUSED+p2.NEW
AD=p2.AD

def extract_grid(path):
    # Read exact literals from pinned original scripts without importing their
    # run-time dependencies or executing any original experiment.
    tree=ast.parse(path.read_text())
    values={}
    for node in tree.body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            name=node.targets[0].id
            if name=="BASE": values[name]=ast.literal_eval(node.value)
            if name=="SCENARIOS":
                assert isinstance(node.value,ast.Dict)
                values[name]={ast.literal_eval(k):(values[v.id] if isinstance(v,ast.Name) else ast.literal_eval(v)) for k,v in zip(node.value.keys,node.value.values)}
    assert len(values["SCENARIOS"])==14 and values["SCENARIOS"]["base"]==values["BASE"]
    return values["SCENARIOS"]

PRED=extract_grid(BASE/"b1_prior_sensitivity_replay_v1.py")
CMMS=extract_grid(BASE/"wp3a_cmms_replay.py")
ALIASES={"world_half":"configuration_half","world_double":"configuration_double",
         "graph_half":"pattern_half","graph_double":"pattern_double","world_graph_swap":"factor_swap"}
SCENARIOS=tuple(PRED)
NEW=SCENARIOS[1:]
assert SCENARIOS[0]=="base" and len(NEW)==13
assert tuple(ALIASES.get(s,s) for s in SCENARIOS)==tuple(CMMS)
assert PRED["base"]==p2.old.BASE_P and CMMS["base"]==p2.old.BASE_C

def setting(ref,s):
    key=ALIASES.get(s,s) if ref=="cmms" else s
    return key,(CMMS if ref=="cmms" else PRED)[key]

def configured(d,s):
    return (*d[:5],setting(d[0],s)[1],*d[6:])

def jobs(data):
    return [(d,k,b) for d in data for k in ALL for b in ((None,) if k in NESTED else d[4])]

def file_name(d,k,b):
    return p2.fn(d[0],k,b)

def cases(data):
    return {file_name(d,k,b):(d,k,b) for d,k,b in jobs(data)}

def parent_file(d,k,b,i,wp5h,p2out):
    if k in p2.REUSED:
        return wp5h/f"block{i:02d}"/f"{d[0]}_baseline_{k}_additive.npz"
    return p2out/f"block{i:02d}"/file_name(d,k,b)

def run_case(d,k,b,root):
    if k in p2.REUSED:
        # Keep the original data tuple/shape, replace its application prior
        # only. The frozen engine uses exactly the original WP5h RNG IDs.
        with contextlib.redirect_stdout(io.StringIO()):
            _,r=h.execute((d,root,"baseline",k,"additive"))
        return dict(paths=r["paths"],recommendations=r["recs"],regret=r["regret"],
                    pcs=r["pcs"].astype(bool),audit=np.asarray(r["audit"]),
                    checks=np.array([d[1].shape[1]*len(d[4])]))
    return p2.replay(d,root,k,b)

def worker(task):
    d,k,b,root=task
    return file_name(d,k,b),run_case(d,k,b,root)

def read_case(p,d,k,b,base=False):
    _,Y,_,_,budgets,*_=d; m,c=Y.shape; bs=budgets if k in NESTED else (b,)
    with np.load(p,allow_pickle=False) as z:
        pp,rec,r,pcs=(z[q] for q in ("paths","recommendations","regret","pcs"))
        E=c*R
        assert pp.shape==(E,bs[-1]) and rec.shape==r.shape==pcs.shape==(E,len(bs))
        assert np.issubdtype(pp.dtype,np.integer) and np.issubdtype(rec.dtype,np.integer)
        assert np.array_equal(pp[:,:m],np.repeat(np.arange(c),R)[:,None]+c*np.arange(m))
        assert (pp>=0).all() and (pp<m*c).all() and (rec>=0).all() and (rec<m).all()
        assert (np.diff(np.sort(pp,axis=1),axis=1)>0).all()
        truth=Y.mean(1); expect=np.maximum(0,truth[rec]-truth.min())
        assert np.array_equal(r,expect) and np.array_equal(pcs,expect<=TOL)
        aud=z["audit"]
        assert aud.shape==(3,) and np.isfinite(aud).all() and (aud>=0).all() and aud.max()<1e-10
        if not (base and k in p2.REUSED): assert np.array_equal(z["checks"],[c*len(bs)])
        return dict(paths=pp.copy(),recommendations=rec.copy(),regret=r.copy(),pcs=pcs.astype(bool),audit=aud.copy())

class Rank:
    def __init__(self,u): self.u=u
    def choice(self,a): return a[int(self.u*len(a))]
    def integers(self,n): return int(self.u*n)

def sample_original(d,k,b,root,raw,model,start,rep):
    name,Y,H,G,budgets,*_=d; m,c=Y.shape
    bs=budgets if k in NESTED else (b,)
    pid=p2.old.IDS[k] if k in p2.REUSED else p2.policy_id(name,k)
    seed=[root,start,rep,pid]+([] if k in NESTED else [b])
    uniforms=[np.random.default_rng(np.random.SeedSequence(seed+[sid])).random(bs[-1]) for sid in (0,33,44)]
    index=start*R+rep
    path=raw["paths"][index]; rec=raw["recommendations"][index]
    hist=p2.core.History(model)
    for a in range(m): hist.reveal(a,start,float(Y[a,start]))
    for t in range(m,bs[-1]+1):
        if t in bs:
            a=int(rec[bs.index(t)])
            assert hist.mu[a]-hist.mu.min()<=TOL, (name,k,b,start,rep,t,"terminal")
        if t==bs[-1]: break
        a,cc=p2.core.select_action(k,hist,None if k in NESTED else b,tuple(Rank(v[t]) for v in uniforms))
        assert a*c+cc==path[t], (name,k,b,start,rep,t,"selector regression")
        hist.reveal(a,cc,float(Y[a,cc]))
    return bs[-1]-m,len(bs)

def model_for(d):
    return p2.core.Gaussian(p2.core.Catalogue(d[6],range(d[2]),range(d[3])),d[5])

def checked_block(folder,data,s,i,wp5h):
    expected=cases(data); manifest=pf.readj(folder/"complete.json")
    extras={"regression.json"} if i==0 else set()
    assert set(manifest)==set(expected)|extras and {f.name for f in folder.iterdir()}==set(manifest)|{"complete.json"}
    for f,sha in manifest.items(): pf.hashed_file(folder/f,sha)
    for fn,(d,k,b) in expected.items():
        raw=read_case(folder/fn,d,k,b)
        if k in ("random","balanced"):
            # Acquisition rules ignore the prior. Their terminal posterior
            # recommendations are nevertheless recalculated under this setting.
            with np.load(parent_file(d,k,b,i,wp5h,None),allow_pickle=False) as z:
                assert np.array_equal(raw["paths"],z["paths"]), (s,i,fn,"prior-independent acquisition")
    if i==0:
        rr=pf.readj(folder/"regression.json")
        assert rr["scenario"]==s and rr["sampled_paths"]==len(expected)
        assert rr["sampled_actions"]==sum((d[4][-1] if k in NESTED else b)-d[1].shape[0] for d,k,b in expected.values())
        assert rr["sampled_terminals"]==sum(len(d[4]) if k in NESTED else 1 for d,k,b in expected.values())
    return manifest

def run_block(data,s,i,out,wp5h,workers):
    folder=out/s/f"block{i:02d}"
    folder.parent.mkdir(exist_ok=True)
    if folder.exists():
        checked_block(folder,data,s,i,wp5h)
        print("Verified existing",s,folder.name,flush=True);return
    tick=time.perf_counter()
    temp=Path(tempfile.mkdtemp(prefix="."+folder.name+"-",dir=folder.parent))
    tasks=[(configured(d,s),k,b,ROOTS[i]) for d,k,b in jobs(data)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures=[pool.submit(worker,x) for x in tasks]
        for f in as_completed(futures):
            fn,raw=f.result();np.savez_compressed(temp/fn,**raw)
    if i==0:
        # One deterministic path per [reference,policy,budget] for every
        # sensitivity setting, using independent coefficient-space selection
        # rules with that exact setting (all other rules fixed).
        models={d[0]:model_for(configured(d,s)) for d in data}
        a=t=0
        for j,(d,k,b) in enumerate(jobs(data)):
            d2=configured(d,s); C=d[1].shape[1]
            raw=read_case(temp/file_name(d,k,b),d,k,b)
            e,v=sample_original(d2,k,b,ROOTS[i],raw,models[d[0]],(j+SCENARIOS.index(s))%C,(3*j+SCENARIOS.index(s))%R)
            a+=e;t+=v
        p2.writej(temp/"regression.json",dict(scenario=s,sampled_paths=len(tasks),sampled_actions=a,sampled_terminals=t,
            method="independent coefficient-space original selector, deterministic fixed rank"))
    p2.writej(temp/"complete.json",{f.name:pf.sha(f) for f in sorted(temp.iterdir())})
    checked_block(temp,data,s,i,wp5h)
    temp.rename(folder)
    print("COMPLETE",s,folder.name,"39600 histories; 102960 terminals;",round(time.perf_counter()-tick,2),"seconds",flush=True)

def base_regression(data,out,wp5h,p2out,workers):
    record=out/"base_regression.json"
    files={file_name(d,k,b):parent_file(d,k,b,0,wp5h,p2out) for d,k,b in jobs(data)}
    expected={fn:pf.sha(f) for fn,f in files.items()}
    if record.exists():
        assert pf.readj(record)==dict(exact_paths_recommendations_regret_pcs=expected)
        print("Verified existing baseline regression record",flush=True);return
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for fn,raw in pool.map(worker,[(d,k,b,ROOTS[0]) for d,k,b in jobs(data)]):
            with np.load(files[fn],allow_pickle=False) as z:
                for key in ("paths","recommendations","regret","pcs"):
                    assert np.array_equal(raw[key],z[key]),(fn,key,"base regression")
    p2.writej(record,dict(exact_paths_recommendations_regret_pcs=expected))
    print("CV200_P3_BASE_EXACT_REGRESSION_PASS: 135 frozen block00 files",flush=True)

def summarize_pair(x,y,k1,k2,paired,family_size,global_size):
    args=(x,y,k1 in NESTED,k2 in NESTED,paired)
    m,se,df,lo,hi,bs=p2.summarize(*args)
    _,_,_,la,ha,_=p2.summarize(*args,alpha=.05/family_size)
    _,_,_,lg,hg,_=p2.summarize(*args,alpha=.05/global_size)
    return dict(paired=paired,mean_difference=m,se=se,df=df,lo95=lo,hi95=hi,
                lo_adjusted=la,hi_adjusted=ha,family_size=family_size,
                lo_global=lg,hi_global=hg,global_family_size=global_size,block_se=bs)

def csvwrite(out,name,rows):
    tmp=out/f".{name}.csv.tmp"
    with tmp.open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    tmp.replace(out/f"{name}.csv")

def report(data,out,wp5h,p2out):
    hashes={}
    for s in NEW:
        hashes[s]={f"block{i:02d}":checked_block(out/s/f"block{i:02d}",data,s,i,wp5h) for i in range(10)}
        print("Verified all raw blocks",s,flush=True)
    agg=[];curves=[];block=[];audit=[];within=[];sensitivity=[];robust=[]
    base_agg={(r["reference"],r["policy"]):r for r in pf.rows(p2out/"aggregate.csv")}
    base_curves={(r["reference"],r["policy"],int(r["budget"])):r for r in pf.rows(p2out/"curves.csv")}
    new_paths=new_terminals=old_paths=old_terminals=0
    for d in data:
        n,Y,H,G,budgets,*_=d; C=H*G; base={}
        for s in SCENARIOS:
            name,params=setting(n,s)
            ctx=dict(reference=n,scenario=s,original_scenario=name)
            result={}
            for k in ALL:
                rr=[]; pp=[]; paths=0; maxerr=0.
                for i in range(10):
                    parts=[]
                    for b in ((None,) if k in NESTED else budgets):
                        f=parent_file(d,k,b,i,wp5h,p2out) if s=="base" else out/s/f"block{i:02d}"/file_name(d,k,b)
                        r=read_case(f,d,k,b,base=s=="base")
                        parts.append(r)
                        paths+=len(r["paths"]);maxerr=max(maxerr,float(r["audit"].max()))
                    Rr=np.concatenate([p["regret"] for p in parts],1)
                    Pc=np.concatenate([p["pcs"] for p in parts],1)
                    rr.append(Rr.reshape(C,R,13)); pp.append(Pc.reshape(C,R,13))
                    block.append(dict(**ctx,policy=k,block=i,root=ROOTS[i],mean_regret=float(Rr.mean()),mean_pcs=float(Pc.mean())))
                x=np.stack(rr,1); pc=np.stack(pp,1); result[k]=x
                m,se,df,lo,hi,bs=p2.summarize(x,nested_x=k in NESTED)
                source=("WP5h" if k in p2.REUSED else "CV200_P2") if s=="base" else "CV200_P3"
                row=dict(**ctx,policy=k,source=source,mean_regret=m,mean_pcs=float(pc.mean()),se=se,df=df,lo95=lo,hi95=hi,block_se=bs)
                if s=="base":
                    old=base_agg[n,k]
                    for label in ("mean_regret","mean_pcs","se","df","lo95","hi95","block_se"):
                        assert abs(float(old[label])-row[label])<= (1e-7 if label=="df" else 1e-12),(n,k,label)
                agg.append(row)
                for j,b in enumerate(budgets):
                    row=dict(**ctx,policy=k,budget=b,mean_regret=float(x[:,:,:,j].mean()),pcs=float(pc[:,:,:,j].mean()))
                    if s=="base":
                        old=base_curves[n,k,b]
                        assert abs(float(old["mean_regret"])-row["mean_regret"])<1e-12 and abs(float(old["pcs"])-row["pcs"])<1e-12
                    curves.append(row)
                audit.append(dict(**ctx,policy=k,source=source,paths=paths,terminals=x.size,max_recorded_error=maxerr))
                if s=="base": old_paths+=paths;old_terminals+=x.size
                else: new_paths+=paths;new_terminals+=x.size
                if s!="base":
                    sensitivity.append(dict(**ctx,policy=k,contrast="scenario minus base",
                        **summarize_pair(x,base[k],k,k,True,39,351)))
            if s=="base": base=result.copy()
            means={k:float(v.mean()) for k,v in result.items()}
            for k in ALL:
                if k!=AD:
                    within.append(dict(**ctx,left=AD,right=k,
                        **summarize_pair(result[AD],result[k],AD,k,False,42,336)))
            best_top=min(TOP,key=lambda k:means[k])
            best=min(ALL,key=lambda k:means[k])
            robust.append(dict(**ctx,adaptive_regret=means[AD],
                joint_regret=means[p2.KG],uniform_regret=means["kg_two_stage_uniform"],
                random_regret=means["random"],balanced_regret=means["balanced"],
                informed_regret=means[p2.I],best_top2_policy=best_top,best_top2_regret=means[best_top],
                adaptive_minus_best_top2=means[AD]-means[best_top],
                adaptive_rank_of_nine=1+sum(v<means[AD]-TOL for v in means.values()),
                best_policy=best,best_regret=means[best]))
        print("Summarized",n,flush=True)
    assert (new_paths,new_terminals,old_paths,old_terminals)==(5148000,13384800,396000,1029600)
    assert tuple(map(len,(agg,curves,block,audit,within,sensitivity,robust)))==(378,4914,3780,378,336,351,42)
    for name,rows in (("aggregate",agg),("curves",curves),("block_means",block),("audit",audit),
                      ("within_prior_contrasts",within),("prior_vs_base_contrasts",sensitivity),("robustness",robust)):
        csvwrite(out,name,rows)
    p2.writej(out/"manifest.json",dict(plan=pf.readj(out/"plan.json"),block_hashes=hashes,
        baseline_regression_sha256=pf.sha(out/"base_regression.json"),
        summary_hashes={p.name:pf.sha(p) for p in sorted(out.glob("*.csv"))},
        new_paths=new_paths,new_terminal_decisions=new_terminals,reused_paths=old_paths,reused_terminal_decisions=old_terminals))
    print("CV200_P3_COMPLETE: 5148000 new histories; 13384800 new terminal decisions",flush=True)

def selftest():
    rng=np.random.default_rng(42)
    for n,m,H,G,params in (("historical",7,3,4,p2.old.BASE_P),("cmms",6,5,4,p2.old.BASE_C)):
        Y=rng.uniform(0,1,(m,H*G)); budgets=(m+1,m+4,m*H*G-1)
        d=(n,Y,H,G,budgets,params,tuple(range(m)),"synthetic",False)
        base_random={}
        # All original 14 settings, both geometries, every policy; test
        # short and almost-full Top2 budget regressions, no scientific outcomes.
        for s in SCENARIOS:
            d2=configured(d,s); model=model_for(d2)
            for k in ALL:
                for b in ((None,) if k in NESTED else (budgets[0],budgets[-1])):
                    raw=run_case(d2,k,b,ROOTS[0])
                    sample_original(d2,k,b,ROOTS[0],raw,model,H*G-1,2)
                    if k in ("random","balanced"):
                        if s=="base": base_random[k]=raw["paths"]
                        else: assert np.array_equal(raw["paths"],base_random[k])
    # Sensitivity is paired across settings within a policy, but Top2
    # paths are independent over budgets.
    x=rng.normal(size=(12,10,20,13));y=x+.02
    for k in (p2.I,p2.J):
        res=summarize_pair(x,y,k,k,True,39,351)
        assert abs(res["mean_difference"]+.02)<1e-13 and res["se"]<1e-13
    print("CV200_P3_SELFTEST_PASS: exact original grids, all nine rules, matched streams",flush=True)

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
    ap.add_argument("--out",type=Path,default=home/"cv200_p3_v1")
    ap.add_argument("--workers",type=int,default=3)
    args=ap.parse_args()
    if args.selftest: selftest();return
    assert args.workers>0
    subprocess.run([sys.executable,str(P/"preflight.py"),"--repo",str(REPO),"--wp5h",str(args.wp5h),"--wp5f",str(args.wp5f),
        "--historical",str(args.historical),"--fresh",str(args.fresh),"--cmms",str(args.cmms)],check=True)
    pf.hashed_file(args.wp5h/"manifest.json",p2.WP5H_MANIFEST)
    pf.hashed_file(args.wp5h/"plan.json",p2.WP5H_PLAN)
    pf.hashed_file(args.p1/"manifest.json",p2.P1_MANIFEST)
    pf.hashed_file(args.p2/"manifest.json",P2_MANIFEST)
    data=[p2.old.load(n,f) for n,f in (("historical",args.historical),("fresh",args.fresh),("cmms",args.cmms))]
    m2=pf.readj(args.p2/"manifest.json"); plan2=pf.readj(args.p2/"plan.json")
    assert m2["plan"]==plan2
    for f,digest in m2["summary_hashes"].items(): pf.hashed_file(args.p2/f,digest)
    for i in range(10):
        label=f"block{i:02d}"
        assert p2.verify_block(args.p2/label,i,data)==m2["block_hashes"][label]
    print("CV200_P3_PARENT_ARCHIVES_PASS: WP5h and all 1200 P2 raw files verified",flush=True)
    versions=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__)
    assert versions==pf.readj(args.wp5h/"plan.json")["versions"]==plan2["versions"]
    thread={k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")}
    assert all(v=="1" for v in thread.values())
    plan=dict(script_sha256=pf.sha(__file__),protocol_sha256=pf.sha(P/"P3_PROTOCOL.md"),preflight_sha256=pf.sha(P/"preflight.py"),
              p2_sha256=pf.sha(P/"p2.py"),pinned_blobs=p2.PINNED,grid_blobs=GRID_BLOBS,
              wp5h_manifest=p2.WP5H_MANIFEST,wp5h_plan=p2.WP5H_PLAN,p1_manifest=p2.P1_MANIFEST,p2_manifest=P2_MANIFEST,
              refs={d[0]:d[7] for d in data},versions=versions,thread_environment=thread,
              roots=list(ROOTS),reps_per_block=R,policies=list(ALL),nested=list(NESTED),top2=list(TOP),
              scenarios=list(SCENARIOS),
              settings={d[0]:{s:dict(original_name=setting(d[0],s)[0],params=list(setting(d[0],s)[1])) for s in SCENARIOS} for d in data},
              prior_contrasts=dict(left="scenario",right="base",paired=True,family_size=39,global_family_size=351),
              allocation_contrasts=dict(left=AD,right=[k for k in ALL if k!=AD],paired=False,family_size=42,global_family_size=336),
              streams="exact parent policy IDs, same seeds across prior settings; budget-specific only for Top2",
              new_paths=5148000,new_terminal_decisions=13384800,reused_paths=396000,reused_terminal_decisions=1029600)
    out=args.out.resolve()
    for frozen in (args.wp5h,args.wp5f,args.p1,args.p2,REPO,args.historical,args.fresh,args.cmms):
        frozen=frozen.resolve();assert out!=frozen and frozen not in out.parents and out not in frozen.parents,"Use separate output directory"
    if out.exists(): assert pf.readj(out/"plan.json")==plan,"Resume plan mismatch"
    else:
        assert args.pilot,"Run --pilot first"
        out.mkdir(parents=True,exist_ok=False);p2.writej(out/"plan.json",plan)
    if args.pilot:
        base_regression(data,out,args.wp5h,args.p2,args.workers)
        for s in NEW: run_block(data,s,0,out,args.wp5h,args.workers)
        print("CV200_P3_PILOT_PASS: all 13 nonbase settings; 514800 histories; 1338480 terminals; no production summary",flush=True)
    else:
        assert (out/"base_regression.json").is_file()
        base_regression(data,out,args.wp5h,args.p2,args.workers)
        for s in NEW: checked_block(out/s/"block00",data,s,0,args.wp5h)
        for s in NEW:
            for i in range(1,len(ROOTS)): run_block(data,s,i,out,args.wp5h,args.workers)
        report(data,out,args.wp5h,args.p2)

if __name__=="__main__":
    main()
