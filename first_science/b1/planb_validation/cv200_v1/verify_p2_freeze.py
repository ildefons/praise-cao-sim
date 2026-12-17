#!/usr/bin/env python3
"""Independent CV200 P2 audit, using raw NPZs and pinned original selectors.

Recompute all summaries, regenerate reused WP5h blocks using pinned engine,
check all terminal scores, and replay one deterministic sampled trajectory per
new NPZ with the coefficient-space core (not the P2 vectorized runner).
The original matrix hashes are required when paths are supplied. Recovered
historical/CMMS exports are explicitly marked as independent audit fallbacks.
No archive or production evidence is modified.
"""
import argparse
import csv
import hashlib
import importlib.util
import json
import math
import platform
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy.stats import t as student

P = Path(__file__).resolve().parent
BASE = P.parent
ROOTS = list(range(2026120300, 2026120310))
R = 20
TOL = 1e-12
REUSED = ("random", "balanced", "kg_one_step", "kg_two_stage_adaptive", "kg_two_stage_uniform")
INFORMED = "informed"
TOP = ("budgeted_top2", "top2_two_stage_adaptive", "top2_two_stage_uniform")
NEW = (INFORMED,) + TOP
ALL = REUSED + NEW
P1_HASH = "3f1902bed4d49e5762037126ccdb7648dc0e834343de155965864e0175cc04f7"
H_HASH = "dcf06709b7d49993744edbe3d75602f7bb78e9434f416f96b49c064faa527030"
H_PLAN = "2479a9d69b01d52c30f184b7a1a99921af021a840369c8d234867c0e3eb43c1d"
REFS = {"historical":"0b58b7b6ff7489aec169a36c88a166fdb75b88e5089f14b1a610721581bb314d",
        "fresh":"5c81f50af9fad98596f0eac17ec3e9afc7848661acf476740af48663119606a3",
        "cmms":"882c7d512a957b1ddb40dec4d4fc6d9b429407a94aa2bb0158b7c3003104ea7e"}
PINNED = {
    "b1_budget_comparison_v1.py": "b433e7d01da10dcad3448eedeea544ba7cefb33c",
    "b1_condition_selection_controlled_v1.py": "a512c2ae3ddd182cf399a06f8089b3f9b61675a3",
    "b1_kg_one_step_v1.py": "69878a751afefd79f4e84521ac438af45f695c19",
    "extend_b1_original_nine_policy_budgets_v1.py": "d50c9086beb18e12d6db8be69c81ff539d9e6e1c",
    "wp3a_policy_core.py": "517f6e1d34da02d788e1585b91ea599cfe25f298",
    "wp5f_range_prior_v1/replay.py": "29aceae5e1949ae0b8029d1a166e0a4db5286034",
    "wp5h_precision_v1/replay.py": "7b4a3ee6f9325fd12e18a17374caa9c5cb1a1df4",
}

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def blob(p):
    b = Path(p).read_bytes()
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()

def readj(p):
    return json.loads(Path(p).read_text())

def csvrows(p, keys):
    with p.open(newline="") as f: rows = list(csv.DictReader(f))
    keyed = {tuple(r[k] for k in keys):r for r in rows}
    assert len(keyed) == len(rows)
    return keyed

def policy_ids(ref):
    return {INFORMED:2, TOP[0]:6, TOP[1]:7, TOP[2]:8 if ref=="cmms" else 7}

def contrasts(ref):
    return [
        ["informed","joint KG minus Informed",REUSED[2],INFORMED,False],
        ["top2","adaptive KG minus joint Top2",REUSED[3],TOP[0],False],
        ["top2","adaptive KG minus adaptive Top2",REUSED[3],TOP[1],False],
        ["top2","adaptive KG minus uniform Top2",REUSED[3],TOP[2],False],
        ["top2_condition","uniform minus adaptive Top2",TOP[2],TOP[1],ref!="cmms"],
    ]

if not __debug__: raise RuntimeError("Run with assertions enabled.")
for path,digest in PINNED.items(): assert blob(BASE/path)==digest, path
sys.path.insert(0,str(BASE))
import wp3a_policy_core as core
spec = importlib.util.spec_from_file_location("verify_p2_wp5h",BASE/"wp5h_precision_v1/replay.py")
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)

def read_reference(ref,path):
    if path is not None:
        return h.old.load(ref,path),"original_hash_verified"
    f=BASE/"WP5b_evidence_audit_v1"/("CMMS_matrix.csv" if ref=="cmms" else "historical_matrix.csv")
    df=pd.read_csv(f,index_col=0,float_precision="round_trip")
    if ref=="cmms":
        methods,hs,gs=h.old.CMMS_METHODS,h.old.CMMS_H,h.old.CMMS_G
        budgets,prior=h.old.B_C,h.old.BASE_C
    else:
        methods,hs,gs=h.old.PRED_METHODS,h.old.PRED_H,h.old.PRED_G
        budgets,prior=h.old.B_P,h.old.BASE_P
    assert tuple(df.index)==methods and tuple(df.columns)==tuple(f"{w}__{g}" for w in hs for g in gs)
    Y=df.to_numpy()
    assert np.isfinite(Y).all() and (Y>=0).all() and (Y<=1).all()
    return (ref,Y,len(hs),len(gs),budgets,prior,methods,sha(f),True),"committed_recovered_matrix_export"

def file_name(ref,k,b=None):
    return f"{ref}_{k}"+("" if b is None else f"_B{b}")+".npz"

def jobs(d):
    return [(INFORMED,None)]+[(k,b) for k in TOP for b in d[4]]

class Rank:
    def __init__(self, value): self.value=value
    def choice(self, options): return options[int(len(options)*self.value)]

def sampled_original(d,model,root,block,policy,b,paths,recs):
    # Deterministic varied start/repetition, independent of realized regret.
    n,Y,H,G,budgets,*_=d; m,c=Y.shape
    bs=budgets if b is None else (b,)
    j=0 if b is None else 1+budgets.index(b)
    start=(block+3*j)%c; rep=(3*block+7*j)%R
    index=start*R+rep
    path=paths[index]; expected_rec=recs[index]
    hist=core.History(model)
    seed=[root,start,rep,policy_ids(n)[policy]]+([] if b is None else [b])
    uniforms=[np.random.default_rng(np.random.SeedSequence(seed+[sid])).random(bs[-1]) for sid in (0,33,44)]
    for a in range(m): hist.reveal(a,start,float(Y[a,start]))
    terminals=0
    for t in range(m,bs[-1]+1):
        if t in bs:
            a=int(expected_rec[bs.index(t)])
            assert hist.mu[a]-hist.mu.min()<=TOL,(n,policy,t,"recommendation")
            terminals+=1
        if t==bs[-1]: break
        a,cc=core.select_action(policy,hist,b,tuple(Rank(v[t]) for v in uniforms))
        assert a*c+cc==path[t],(n,block,policy,b,start,rep,t,"sampled path")
        hist.reveal(a,cc,float(Y[a,cc]))
    return bs[-1]-m,terminals

def first_second_moments(a):
    # a is starts x observations. Explicit sums of centered squared residuals.
    n=a.shape[1]; mu=np.sum(a,axis=1)/n
    return np.sum((a-mu[:,None])**2,axis=1)/(n-1)

def variance_components(z,nested):
    C,B,R,K=z.shape; N=B*R
    if nested:
        # All checkpoints within a path are paired. First average within path.
        a=z.mean(axis=3).reshape(C,N)
        return first_second_moments(a)/(C*C*N)
    # Independent histories across budgets; combine start/budget variances.
    return np.concatenate([first_second_moments(z[:,:,:,j].reshape(C,N))/(C*C*N*K*K) for j in range(K)])

def interval(x,y=None,nested_x=True,nested_y=True,paired=False,alpha=.05):
    if y is None:
        delta=x.mean(); comp=variance_components(x,nested_x); block_means=x.mean(axis=(0,2,3))
    elif paired:
        assert nested_x==nested_y and x.shape==y.shape
        delta=x.mean()-y.mean(); comp=variance_components(x-y,nested_x)
        block_means=x.mean(axis=(0,2,3))-y.mean(axis=(0,2,3))
    else:
        delta=x.mean()-y.mean()
        comp=np.r_[variance_components(x,nested_x),variance_components(y,nested_y)]
        block_means=x.mean(axis=(0,2,3))-y.mean(axis=(0,2,3))
    N=x.shape[1]*x.shape[2]; var=float(math.fsum(comp))
    se=math.sqrt(var)
    df=var**2/math.fsum(v*v/(N-1) for v in comp) if var else float("inf")
    margin=se*student.ppf(1-alpha/2,df)
    return float(delta),se,df,float(delta-margin),float(delta+margin),float(block_means.std(ddof=1)/math.sqrt(x.shape[1]))

def baseline(task):
    d,i,k=task
    _,r=h.execute((d,ROOTS[i],"baseline",k,"additive"))
    return d[0],i,k,r["regret"],r["pcs"],float(np.max(r["audit"]))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive_dir",type=Path)
    parser.add_argument("--archive",type=Path,help="Optional uploaded tarball for provenance hash")
    parser.add_argument("--historical",type=Path)
    parser.add_argument("--cmms",type=Path)
    parser.add_argument("--fresh",type=Path,default=BASE/"results/b0001_original_policies_v1/01_baseline/seven_method_matrix.csv")
    parser.add_argument("--workers",type=int,default=3)
    args=parser.parse_args(); p=args.archive_dir
    manifest=readj(p/"manifest.json"); plan=readj(p/"plan.json")
    assert manifest["plan"]==plan
    assert [manifest[k] for k in ("new_paths","new_terminal_decisions","reused_paths","reused_terminal_decisions")]==[352000,457600,44000,572000]
    for k,f in (("script","p2.py"),("protocol","P2_PROTOCOL.md"),("preflight","preflight.py")):
        assert plan[k+"_sha256"]==sha(P/f),k
    assert plan["pinned_blobs"]==PINNED and plan["roots"]==ROOTS and plan["reps_per_block"]==R
    assert plan["refs"]==REFS and plan["new_cases"]==list(NEW) and plan["reused"]==list(REUSED)
    assert plan["wp5h_manifest"]==H_HASH and plan["wp5h_plan"]==H_PLAN and plan["p1_manifest"]==P1_HASH
    assert sha(P/"p1_frozen/manifest.json")==P1_HASH
    assert plan["contrasts"]=={n:contrasts(n) for n in REFS} and plan["policy_ids"]=={n:policy_ids(n) for n in REFS}
    assert plan["stream_convention"]=="uniform rank per acquisition as WP5h, budget in Top2 only; prediction controlled pair matched; CMMS separate"
    assert plan["thread_environment"]=={k:"1" for k in ("MKL_NUM_THREADS","OMP_NUM_THREADS","OPENBLAS_NUM_THREADS")}
    assert plan["versions"]=={"numpy":"2.2.5","python":"3.10.20","scipy":"1.15.3"}
    summaries={"aggregate.csv","audit.csv","block_means.csv","contrasts.csv","curves.csv"}
    labels={f"block{i:02d}" for i in range(10)}
    assert set(manifest["summary_hashes"])==summaries and set(manifest["block_hashes"])==labels
    assert {f.name for f in p.iterdir()}==summaries|labels|{"manifest.json","plan.json"}
    for f,digest in manifest["summary_hashes"].items(): assert sha(p/f)==digest,f
    data=[]; source_status={}
    for n,path in (("historical",args.historical),("fresh",args.fresh),("cmms",args.cmms)):
        d,status=read_reference(n,path); data.append(d); source_status[n]=status
    models={d[0]:core.Gaussian(core.Catalogue(d[6],range(d[2]),range(d[3])),d[5]) for d in data}
    regs={(d[0],k):[] for d in data for k in ALL}
    pcs={(d[0],k):[] for d in data for k in ALL}
    err={(d[0],k):0. for d in data for k in ALL}
    max_score={d[0]:0. for d in data}
    files=paths=terminals=sample_actions=sample_terminals=0
    for i,root in enumerate(ROOTS):
        folder=p/f"block{i:02d}"; complete=readj(folder/"complete.json")
        assert complete==manifest["block_hashes"][folder.name]
        names={file_name(d[0],k,b) for d in data for k,b in jobs(d)}
        if i==0: names.add("regression.json")
        assert set(complete)==names and {f.name for f in folder.iterdir()}==names|{"complete.json"}
        for f,digest in complete.items(): assert sha(folder/f)==digest,(i,f)
        for d in data:
            n,Y,H,G,budgets,*_=d; m,c=Y.shape; truth=Y.mean(axis=1)
            raw_reg={k:[] for k in NEW}; raw_pcs={k:[] for k in NEW}
            for k,b in jobs(d):
                bs=budgets if b is None else (b,)
                with np.load(folder/file_name(n,k,b),allow_pickle=False) as z:
                    assert set(z.files)=={"paths","recommendations","regret","pcs","audit","checks"}
                    pp,rec,r,pc,a,ch=(z[q] for q in ("paths","recommendations","regret","pcs","audit","checks"))
                    assert pp.shape==(c*R,bs[-1]) and rec.shape==r.shape==pc.shape==(c*R,len(bs))
                    assert np.issubdtype(pp.dtype,np.integer) and np.issubdtype(rec.dtype,np.integer) and pc.dtype==np.bool_
                    assert (pp>=0).all() and (pp<m*c).all() and (rec>=0).all() and (rec<m).all()
                    assert np.array_equal(pp[:,:m],np.repeat(np.arange(c),R)[:,None]+c*np.arange(m))
                    assert (np.diff(np.sort(pp,axis=1),axis=1)>0).all()
                    assert np.isfinite(r).all() and (r>=0).all()
                    expected=np.maximum(0,truth[rec]-truth.min())
                    score_err=float(np.max(abs(expected-r))); max_score[n]=max(max_score[n],score_err)
                    assert score_err<=1e-12 and np.array_equal(pc,expected<=TOL) and np.array_equal(pc,r<=TOL)
                    if source_status[n]=="original_hash_verified": assert score_err==0
                    assert a.shape==(3,) and np.isfinite(a).all() and (a>=0).all() and a.max()<1e-10
                    assert np.array_equal(ch,[c*len(bs)])
                    e,t=sampled_original(d,models[n],root,i,k,b,pp,rec)
                    sample_actions+=e; sample_terminals+=t
                    err[n,k]=max(err[n,k],float(np.max(a)))
                    raw_reg[k].append(r.copy()); raw_pcs[k].append(pc.copy())
                    files+=1; paths+=len(pp); terminals+=r.size
            for k in NEW:
                regs[n,k].append(np.concatenate(raw_reg[k],axis=1).reshape(c,R,13))
                pcs[n,k].append(np.concatenate(raw_pcs[k],axis=1).reshape(c,R,13))
        print("Audited raw block",i,flush=True)
    assert (files,paths,terminals)==(1200,352000,457600)
    assert readj(p/"block00/regression.json")=={"checked_cases":120,"checks":"original coefficient core; prediction also legacy selectors; one trajectory per start"}
    # These are regenerated comparator results, not copies of production NPZs.
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        replay={(n,k,i):(r,pc,e) for n,i,k,r,pc,e in pool.map(baseline,[(d,i,k) for d in data for k in REUSED for i in range(10)])}
    assert len(replay)==150
    for d in data:
        n,Y,*_=d; c=Y.shape[1]
        for k in REUSED:
            for i in range(10):
                r,pc,e=replay[n,k,i];regs[n,k].append(r.reshape(c,R,13)); pcs[n,k].append(pc.reshape(c,R,13));err[n,k]=max(err[n,k],e)
        print("Regenerated reused comparator blocks",n,flush=True)
    aggregates=csvrows(p/"aggregate.csv",("reference","policy"))
    curves=csvrows(p/"curves.csv",("reference","policy","budget"))
    blocks=csvrows(p/"block_means.csv",("reference","policy","block"))
    audits=csvrows(p/"audit.csv",("reference","policy"))
    comps=csvrows(p/"contrasts.csv",("reference","family","contrast"))
    assert [len(q) for q in (aggregates,curves,blocks,audits,comps)]==[27,351,270,27,15]
    max_summary_error=0.; max_df_error=0.
    def field(row,k,val):
        nonlocal max_summary_error,max_df_error
        v=float(row[k])
        if k=="df":
            assert abs(v-val)<=1e-7,(k,v,val)
            max_df_error=max(max_df_error,abs(v-val))
        else:
            assert abs(v-val)<=1e-12,(k,v,val)
            max_summary_error=max(max_summary_error,abs(v-val))
    arrangement={}
    for d in data:
        n,Y,H,G,budgets,*_=d; C=H*G
        for k in ALL:
            x=np.stack(regs[n,k],axis=1); pc=np.stack(pcs[n,k],axis=1); arrangement[n,k]=x
            row=aggregates[n,k]
            source="WP5h" if k in REUSED else "CV200_P2"
            assert row["source"]==source
            m,se,df,lo,hi,bs=interval(x,nested_x=k not in TOP)
            for label,val in (("mean_regret",m),("mean_pcs",pc.mean()),("se",se),("df",df),("lo95",lo),("hi95",hi),("block_se",bs)): field(row,label,val)
            for j,b in enumerate(budgets):
                row=curves[n,k,str(b)];field(row,"mean_regret",x[:,:,:,j].mean());field(row,"pcs",pc[:,:,:,j].mean())
            for i,root in enumerate(ROOTS):
                row=blocks[n,k,str(i)];assert int(row["root"])==root
                field(row,"mean_regret",x[:,i].mean());field(row,"mean_pcs",pc[:,i].mean())
            row=audits[n,k]
            assert row["source"]==source and int(row["paths"])==C*200*(13 if k in TOP else 1) and int(row["terminals"])==x.size
            ae=float(row["max_recorded_error"])
            assert 0<=ae<1e-10 and err[n,k]<1e-10
            if k in NEW: assert abs(ae-err[n,k])<1e-20
        for family,label,left,right,paired in contrasts(n):
            x,y=arrangement[n,left],arrangement[n,right]
            row=comps[n,family,label]
            args2=(x,y,left not in TOP,right not in TOP,paired)
            size=3*sum(v[0]==family for v in contrasts(n))
            assert row["paired"]==str(paired) and int(row["family_size"])==size
            m,se,df,lo,hi,bs=interval(*args2)
            _,_,_,la,ha,_=interval(*args2,alpha=.05/size)
            for label2,val in (("mean_difference",m),("se",se),("df",df),("lo95",lo),("hi95",hi),("lo_adjusted",la),("hi_adjusted",ha),("block_se",bs)): field(row,label2,val)
    report=dict(status="CV200_P2_FREEZE_AUDIT_PASS",source_status=source_status,
        verified_raw_files=files,new_paths=paths,new_terminal_decisions=terminals,
        regret_reconstruction_max_abs_error=max_score,independent_sampled_paths=files,
        independent_sampled_acquisition_actions=sample_actions,independent_sampled_terminal_recommendations=sample_terminals,
        baseline_regenerated_blocks=len(replay),summary_rows=[27,351,270,27,15],
        maximum_summary_absolute_error_excluding_df=max_summary_error,maximum_df_error=max_df_error,
        provided_regression_record_checks=120,manifest_sha256=sha(p/"manifest.json"),
        audit_environment=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,pandas=pd.__version__),
        archive_scope="New P2 raw blocks; original WP5h comparator paths not included.")
    if args.archive is not None: report["uploaded_archive_sha256"]=sha(args.archive)
    print(json.dumps(report,indent=2),flush=True)

if __name__=="__main__":
    main()
