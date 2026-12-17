#!/usr/bin/env python3
"""Independent freeze audit: verify uploaded P1 data, replay the 60 reused F/D blocks,
check all terminal scores, and recompute the report (not a P1 production rerun).
Historical/CMMS recovered matrix exports are fallbacks, not original file hashes.
"""
import argparse, csv, json, math, sys, hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from scipy.stats import t
import p1

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def close(a,b, name, atol=1e-12):
    if not np.allclose(a,b,atol=atol,rtol=0,equal_nan=False):
        raise AssertionError(f"{name}: {a!r} != {b!r}")

def read_json(p):
    return json.loads(p.read_text())

def keyed_csv(p,keys):
    with p.open(newline="") as f: rows=list(csv.DictReader(f))
    out={tuple(row[k] for k in keys):row for row in rows}
    assert len(out)==len(rows)
    return out

def independent_interval(x,y,paired,alpha):
    # Independent arithmetic for balanced, start-stratified Welch-Satterthwaite.
    C,B,R=x.shape
    x=x.reshape(C,B*R); y=y.reshape(C,B*R)
    assert x.shape==y.shape
    n=B*R
    variances=(x-y).var(axis=1,ddof=1) if paired else np.concatenate((x.var(axis=1,ddof=1),y.var(axis=1,ddof=1)))
    v=variances/(C*C*n)
    se=math.sqrt(float(v.sum()))
    df=float(v.sum()**2 / np.sum(v**2/(n-1))) if se else float('inf')
    m=float(x.mean()-y.mean())
    margin=float(t.ppf(1-alpha/2,df))*se
    return m,se,df,m-margin,m+margin

def baseline(task):
    d,i,c=task
    _,r=p1.h.execute((d,p1.ROOTS[i],"baseline","kg_one_step",p1.REUSED[c]))
    return d[0],i,c,dict(paths=r["paths"],recommendations=r["recs"],regret=r["regret"],pcs=r["pcs"],audit=np.asarray(r["audit"]))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive_dir",type=Path)
    parser.add_argument("--historical",type=Path)
    parser.add_argument("--cmms",type=Path)
    parser.add_argument("--fresh",type=Path,default=p1.BASE/"results/b0001_original_policies_v1/01_baseline/seven_method_matrix.csv")
    parser.add_argument("--workers",type=int,default=3)
    args=parser.parse_args()
    p=args.archive_dir
    manifest=read_json(p/"manifest.json"); plan=read_json(p/"plan.json")
    assert manifest["plan"]==plan
    assert manifest["new_paths"]==52800 and manifest["new_terminal_decisions"]==686400
    assert manifest["reused_paths"]==17600 and manifest["reused_terminal_decisions"]==228800
    assert plan["script_sha256"]==sha(p1.P/"p1.py")
    assert plan["protocol_sha256"]==sha(p1.P/"P1_PROTOCOL.md")
    assert plan["preflight_sha256"]==sha(p1.P/"preflight.py")
    assert plan["pinned_blobs"]==p1.PINNED and plan["roots"]==p1.ROOTS and plan["reps_per_block"]==p1.R
    assert plan["refs"]==p1.old.SHA and plan["new_cases"]==list(p1.NEW) and plan["reused"]==p1.REUSED
    assert plan["wp5h_manifest"]==p1.EXPECTED_MANIFEST and plan["wp5h_plan"]==p1.EXPECTED_PLAN
    assert plan["legacy_source_hashes"]==p1.LEGACY_SHA and plan["control_ids"]==p1.CONTROL_IDS
    assert plan["contrasts"]==[list(c) for c in p1.CONTRASTS]
    assert set(manifest["summary_hashes"])=={"aggregate.csv","audit.csv","block_means.csv","contrasts.csv","curves.csv"}
    for f,digest in manifest["summary_hashes"].items(): assert sha(p/f)==digest, f
    assert set(manifest["block_hashes"])=={f"block{i:02d}" for i in range(10)}
    data=[]; source_status={}
    for n,path in (("historical",args.historical),("fresh",args.fresh),("cmms",args.cmms)):
        if path is not None:
            d=p1.old.load(n,path);source_status[n]="original_hash_verified"
        else:
            path=p1.BASE/"WP5b_evidence_audit_v1"/f"{p1.LEGACY_NAMES[n]}_matrix.csv"
            frame=pd.read_csv(path,index_col=0,float_precision="round_trip")
            methods=p1.old.CMMS_METHODS if n=="cmms" else p1.old.PRED_METHODS
            hs=p1.old.CMMS_H if n=="cmms" else p1.old.PRED_H
            gs=p1.old.CMMS_G if n=="cmms" else p1.old.PRED_G
            assert tuple(frame.index)==methods and tuple(frame.columns)==tuple(f"{h}__{g}" for h in hs for g in gs)
            b=p1.old.B_C if n=="cmms" else p1.old.B_P
            params=p1.old.BASE_C if n=="cmms" else p1.old.BASE_P
            d=(n,frame.to_numpy(),len(hs),len(gs),b,params,methods,sha(path),True)
            source_status[n]="committed_recovered_matrix_export"
        data.append(d)
    R={}; P={}; A={}; checks={}; maxerr={}
    for d in data:
        n,Y,H,G,budgets,*_=d; M,C=Y.shape; truth=Y.mean(1)
        for c in p1.NEW:
            R[n,c]=[];P[n,c]=[];A[n,c]=[];checks[n,c]=0
    files=paths=terminals=0
    for i,root in enumerate(p1.ROOTS):
        folder=p/f"block{i:02d}"; complete=read_json(folder/"complete.json")
        assert complete==manifest["block_hashes"][folder.name]
        names={p1.fname(d[0],c) for d in data for c in p1.NEW}
        if i==0: names.add("regression.json")
        assert set(complete)==names and set(x.name for x in folder.iterdir())==names|{"complete.json"}
        for f,digest in complete.items(): assert sha(folder/f)==digest, f
        for d in data:
            n,Y,H,G,budgets,*_=d;M,C=Y.shape;truth=Y.mean(1)
            for c in p1.NEW:
                with np.load(folder/p1.fname(n,c),allow_pickle=False) as z:
                    pp,rec,r,pcs,a,ch=(z[k] for k in ("paths","recommendations","regret","pcs","audit","checks"))
                    assert pp.shape==(C*20,budgets[-1]) and rec.shape==r.shape==pcs.shape==(C*20,13)
                    assert np.issubdtype(pp.dtype,np.integer) and np.issubdtype(rec.dtype,np.integer)
                    assert (pp>=0).all() and (pp<M*C).all() and (rec>=0).all() and (rec<M).all()
                    assert np.array_equal(pp[:,:M],np.repeat(np.arange(C),20)[:,None]+C*np.arange(M))
                    assert np.all(np.diff(np.sort(pp,axis=1),axis=1)>0)
                    assert np.isfinite(r).all() and (r>=0).all()
                    expected=np.maximum(0,truth[rec]-truth.min())
                    err=float(np.max(abs(expected-r))); maxerr[n]=max(maxerr.get(n,0),err)
                    close(expected,r,(n,c,i),atol=1e-12)
                    assert np.array_equal(pcs,expected<=p1.TOL) and np.array_equal(pcs,r<=p1.TOL)
                    assert a.shape==((5,) if c in ("eta05","eta1") else (3,)) and np.isfinite(a).all() and (a>=0).all() and a.max()<1e-10
                    assert ch.shape==(1,) and ch[0]>0
                    R[n,c].append(r.reshape(C,20,13));P[n,c].append(pcs.reshape(C,20,13));A[n,c].append(a);checks[n,c]+=int(ch[0])
                    files+=1;paths+=len(pp);terminals+=r.size
        print("Verified raw block",i,flush=True)
    assert (files,paths,terminals)==(180,52800,686400)
    regression=read_json(p/"block00"/"regression.json")
    assert {(x["reference"],x["case"],x["archive_sha256"]) for x in regression["legacy_controls"]}=={(n,c,p1.LEGACY_SHA[n]) for n in p1.LEGACY_NAMES for c in p1.CONTROL_IDS}
    rr={(x["reference"],x["case"]):x["archive_sha256"] for x in regression["wp5h_exact"]}
    assert set(rr)=={(n,c) for n in p1.LEGACY_NAMES for c in ("F","D","eta0")}
    assert all(rr[n,"F"]==rr[n,"eta0"] for n in p1.LEGACY_NAMES)
    # Baseline raw NPZs were not included in the upload; regenerate F/D from pinned
    # engine and source matrices. Compare every block/budget mean and contrast,
    # not file bytes (production numerical environment may differ).
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        replay={(n,c,i):r for n,i,c,r in pool.map(baseline,[(d,i,c) for d in data for c in p1.REUSED for i in range(10)])}
    for d in data:
        n,Y,*_=d; C=Y.shape[1]
        for c in p1.REUSED:
            R[n,c]=[replay[n,c,i]["regret"].reshape(C,20,13) for i in range(10)]
            P[n,c]=[replay[n,c,i]["pcs"].reshape(C,20,13) for i in range(10)]
        print("Regenerated reused F/D blocks",n,flush=True)
    sums=keyed_csv(p/"aggregate.csv",("reference","case")); curves=keyed_csv(p/"curves.csv",("reference","case","budget"))
    blocks=keyed_csv(p/"block_means.csv",("reference","case","block")); audits=keyed_csv(p/"audit.csv",("reference","case"))
    contrasts=keyed_csv(p/"contrasts.csv",("reference","family","contrast"))
    assert (len(sums),len(curves),len(blocks),len(audits),len(contrasts))==(24,312,240,24,27)
    x={}
    max_summary_error=0.
    def field(row,k,val,atol=1e-12):
        nonlocal max_summary_error
        v=float(row[k]);close(v,val,k,atol=atol)
        if np.isfinite(v) and np.isfinite(val) and k!="df":max_summary_error=max(max_summary_error,abs(v-val))
    for d in data:
        n,Y,H,G,budgets,*_=d
        for c in (*p1.REUSED,*p1.NEW):
            rs=np.stack(R[n,c],axis=1);ps=np.stack(P[n,c],axis=1);x[n,c]=rs.mean(-1)
            row=sums[n,c]; mean,se,df,lo,hi=independent_interval(x[n,c],np.zeros_like(x[n,c]),True,.05)
            for k,val in (("mean_regret",mean),("mean_pcs",ps.mean()),("se",se),("df",df),("lo95",lo),("hi95",hi),("block_se",x[n,c].mean((0,2)).std(ddof=1)/math.sqrt(10))):
                field(row,k,val,1e-7 if k=="df" else 1e-12)
            for i,root in enumerate(p1.ROOTS):
                row=blocks[n,c,str(i)];assert int(row["root"])==root
                field(row,"mean_regret",rs[:,i].mean());field(row,"mean_pcs",ps[:,i].mean())
            for j,b in enumerate(budgets):
                row=curves[n,c,str(b)];field(row,"mean_regret",rs[:,:,:,j].mean());field(row,"pcs",ps[:,:,:,j].mean())
            row=audits[n,c]; assert int(row["paths"])==Y.shape[1]*200 and int(row["terminals"])==rs.size
            if c in p1.NEW:
                field(row,"max_recorded_error",np.max(A[n,c]),atol=1e-20)
                assert int(row["new_audit_checks"])==checks[n,c]
            else: assert int(row["new_audit_checks"])==0 and 0<=float(row["max_recorded_error"])<1e-10
        for family,label,left,right,paired in p1.CONTRASTS:
            a,b=x[n,left],x[n,right]
            row=contrasts[n,family,label]; size=len(data)*sum(t[0]==family for t in p1.CONTRASTS)
            assert row["paired"]==str(paired) and int(row["family_size"])==size
            m,se,df,lo,hi=independent_interval(a,b,paired,.05)
            _,_,_,la,ha=independent_interval(a,b,paired,.05/size)
            for k,val in (("mean_difference",m),("se",se),("df",df),("lo95",lo),("hi95",hi),("lo_adjusted",la),("hi_adjusted",ha),("block_se",(a-b).mean((0,2)).std(ddof=1)/math.sqrt(10))):
                field(row,k,val,1e-7 if k=="df" else 1e-12)
    print(json.dumps({"status":"CV200_P1_FREEZE_AUDIT_PASS","source_status":source_status,
                      "verified_raw_files":files,"new_paths":paths,"new_terminal_decisions":terminals,
                      "regret_reconstruction_max_abs_error":maxerr,
                      "baseline_regenerated_blocks":60,"summary_rows":[24,312,240,24,27],
                      "maximum_summary_absolute_error_excluding_df":max_summary_error,
                      "provided_regression_record_checks":15,
                      "manifest_sha256":sha(p/"manifest.json")},indent=2))
if __name__=="__main__":
    main()
