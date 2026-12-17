#!/usr/bin/env python3
"""CV200 P1: pilot and resumable 200-repeat controls, factor and sharing replays."""
import argparse
import csv
import hashlib
import importlib.util
import json
import platform
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from pathlib import Path

import numpy as np
import scipy
import pandas
import preflight as pf

P = Path(__file__).resolve().parent
BASE = P.parent
REPO = P.parents[3]
PINNED = dict(pf.SOURCE_BLOBS, **{
    "WP5b_application_v1/audit.py": "68d2f2c8b2195783296a1da8f4f96db3fe39c677",
    "WP5b_application_v1/ttts.py": "2c42bfc98c21364319f59f3559058c146cda6a56",
    "WP5b_application_v1/replay.py": "a8a7c9c002ee9b90f210f19621ac1d214a57812a",
    "wp5g_cross_method_v1/replay.py": "ca94ac7757ddc1778c98b1ef144c1cb30cb0ae80",
})
EXPECTED_MANIFEST = "dcf06709b7d49993744edbe3d75602f7bb78e9434f416f96b49c064faa527030"
EXPECTED_PLAN = "2479a9d69b01d52c30f184b7a1a99921af021a840369c8d234867c0e3eb43c1d"
R = pf.R
ROOTS = pf.ROOTS
NEW = ("kg_balance", "ttts", "factor_W", "factor_G", "eta05", "eta1")
REUSED = {"F": "additive", "D": "exchangeable"}
CONTROL_IDS = {"kg_balance": 100, "ttts": 101}
LEGACY_SHA = {
    "historical": "9c35cddfc6031f4c9aac0a605f0f6b30267cac38233a194b6843ade8a2bbe692",
    "fresh": "f53922ba8244a28eeb5b494aeaaea58c4ba1d31e6c87ac0a4929c2da6d682a32",
    "cmms": "5fbb8dc6ac27325815e17cf90c0df6461cc1930da0df20e382dba33547123053",
}
LEGACY_NAMES = {"historical": "historical", "fresh": "fresh_reference", "cmms": "CMMS"}
CONTRASTS = (
    ("controls", "kg_balance-D", "kg_balance", "D", False),
    ("controls", "kg_balance-F", "kg_balance", "F", False),
    ("controls", "ttts-F", "ttts", "F", False),
    ("factor", "W-D", "factor_W", "D", True),
    ("factor", "G-D", "factor_G", "D", True),
    ("factor", "F-W", "F", "factor_W", True),
    ("factor", "F-G", "F", "factor_G", True),
    ("sharing", "eta05-eta0", "eta05", "F", True),
    ("sharing", "eta1-eta0", "eta1", "F", True),
)
TOL = 1e-12


def load_module(name, rel):
    spec = importlib.util.spec_from_file_location(name, BASE / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Never import historically pinned code until verified.
if not __debug__:
    raise RuntimeError("Run with assertions enabled (no python -O).")
for rel, expected in PINNED.items():
    pf.require(pf.blob(BASE / rel) == expected, f"Pinned source differs: {rel}")
h = load_module("cv200_wp5h", "wp5h_precision_v1/replay.py")
g = load_module("cv200_wp5g", "wp5g_cross_method_v1/replay.py")
controls = load_module("cv200_controls", "WP5b_application_v1/audit.py")
ttts = load_module("cv200_ttts", "WP5b_application_v1/ttts.py")
old = h.old
ORIGINAL_COV = h.ORIGINAL_COV
assert R == g.REPS == old.REPS and not (set(CONTROL_IDS.values()) & set(old.IDS.values()))


def factor_cov(H, G, params, structure):
    """Use original latent/noise split plus diagonal latent residual increments.

    The finite covariance is exactly the moment-matched total covariance of
    Appendix E.3. Keep the original measurement-noise term fixed, so the
    positive finite/latent target scale and KG tie tolerance are common to
    D,W,G,F (and identical to WP5h for D,F).
    """
    K, s2, m0, w, gg = ORIGINAL_COV(H, G, params, "additive")
    if structure in ("additive", "exchangeable"):
        return ORIGINAL_COV(H, G, params, structure)
    if structure == "factor_W":
        v, level, idx = params[2]**2, G, gg
    elif structure == "factor_G":
        v, level, idx = params[1]**2, H, w
    else:
        raise ValueError(structure)
    C = H * G
    db = v * (1 - 1/level) / (1 - 1/C)
    da = v/level - db/C
    reduced = K - v*(idx[:, None] == idx) + da + db*np.eye(C)
    assert np.allclose(np.diag(reduced), np.diag(K), rtol=0, atol=1e-14)
    assert np.allclose(reduced.sum(1), K.sum(1), rtol=0, atol=1e-14)
    assert np.linalg.eigvalsh(reduced+s2*np.eye(C)).min()>0
    return reduced, s2, m0, w, gg


def factor_task(data, root, case):
    old.ROOT = root
    old.REPS = R
    old.covariance = factor_cov
    out = old.replay((data, "baseline", "kg_one_step", case))
    return dict(paths=out["paths"], recommendations=out["recs"], regret=out["regret"],
                pcs=out["pcs"], audit=np.asarray(out["audit"]), checks=np.array([data[1].shape[1]*len(data[4])]))


def controls_start(data, root, case, start, legacy=False, reps=R):
    """Original WP5b finite posterior and action adapters; only the seed changes."""
    name, Y, H, G, budgets, params, methods, digest, reconstructed = data
    A, C = Y.shape
    m0 = params[-1]
    K, D, w, gg = controls.setup(H, G, params[:4])
    model = K if case == "ttts" else D
    truth = Y.mean(1)
    paths = np.empty((reps, budgets[-1]), np.int16)
    recs = np.empty((reps, len(budgets)), np.int16)
    audit = np.zeros(3)
    checks = 0

    @lru_cache(maxsize=None)
    def coverage(mask):
        s = np.array([(mask >> i) & 1 for i in range(C)], bool)
        n = s.sum()
        return np.sum((np.bincount(w[s], minlength=H)/n-1/H)**2)+np.sum((np.bincount(gg[s], minlength=G)/n-1/G)**2)

    try:
        for r in range(reps):
            seed = ([2026112705, list(LEGACY_NAMES).index(name), start, r, int(case == "kg_balance")]
                    if legacy else [root, start, r, CONTROL_IDS[case], 0])
            rng = np.random.default_rng(np.random.SeedSequence(seed))
            obs = np.zeros_like(Y, bool)
            obs[:, start] = True
            seen = np.zeros_like(Y)
            seen[:, start] = Y[:, start]-m0
            masks = np.full(A, 1 << start, dtype=int)
            paths[r, :A] = np.arange(A)*C+start
            bi = 0
            for b in range(A, budgets[-1]+1):
                mu, v, sd = model.moments(masks, seen, m0)
                if b in budgets:
                    recs[r, bi] = mu.argmin()
                    bi += 1
                    # Independent finite conditioning for the first repetition
                    # of every start at every checkpoint, not a second replay.
                    if r == 0:
                        for a in range(A):
                            s = np.flatnonzero(obs[a])
                            cross = model.K[:, s]
                            mat = model.K[np.ix_(s,s)]
                            md = m0 + cross @ np.linalg.solve(mat, Y[a,s]-m0)
                            qd = model.K-cross@np.linalg.solve(mat,cross.T)
                            vd = max(0., float(model.q@qd@model.q))
                            u = np.flatnonzero(~obs[a])
                            gd = (qd[u]@model.q)**2/np.diag(qd)[u] if len(u) else np.array([0.])
                            audit[0] = max(audit[0], abs(md.mean()-mu[a]))
                            audit[1] = max(audit[1], abs(vd-v[a]))
                            if len(u):
                                audit[2] = max(audit[2], np.max(abs(gd-sd[a,u]**2)))
                        checks += 1
                if b == budgets[-1]:
                    break
                if case == "ttts":
                    a, c = ttts.choose_action(mu, v, sd**2, obs, rng)
                else:
                    sc = controls.kgscore(mu, sd, obs)
                    a, _ = divmod(int(rng.choice(np.flatnonzero(sc.ravel() >= sc.max()-TOL))), C)
                    cc = np.flatnonzero(~obs[a])
                    ss = np.array([coverage(int(masks[a]) | (1 << int(c))) for c in cc])
                    c = int(rng.choice(cc[ss <= ss.min()+TOL]))
                assert not obs[a,c]
                obs[a,c] = True
                seen[a,c] = Y[a,c]-m0
                masks[a] |= 1 << c
                paths[r,b] = a*C+c
            assert bi == len(budgets)
    finally:
        # lru_cache is shared by the Model class; free stale task instances.
        controls.Model.get.cache_clear()
    assert audit.max() < 1e-10, audit
    regret = np.maximum(0, truth[recs]-truth.min())
    return dict(paths=paths, recommendations=recs, regret=regret, pcs=regret<=TOL,
                audit=audit, checks=np.array([checks]))


def sharing_start(data, root, case, start):
    g.old.ROOT = root
    g.REPS = R
    eta = {"eta0": 0., "eta05": .5, "eta1": 1.}[case]
    rr = g.run_start((data, eta, start))
    return dict(paths=rr[3], recommendations=rr[4], regret=rr[5], pcs=rr[6],
                audit=rr[7], checks=np.array([rr[8]]))


def worker(task):
    data, root, case, start = task
    if case.startswith("factor_") or case in REUSED:
        out = factor_task(data, root, REUSED.get(case, case))
    elif case in CONTROL_IDS:
        out = controls_start(data, root, case, start)
    else:
        out = sharing_start(data, root, case, start)
    return data[0], case, start, out


def combine(parts):
    parts = [parts[k] for k in sorted(parts)]
    return dict(**{k: np.concatenate([p[k] for p in parts]) for k in ("paths","recommendations","regret","pcs")},
                audit=np.max([p["audit"] for p in parts], axis=0),
                checks=np.sum([p["checks"] for p in parts], axis=0))


def frozen_path(wp5h, index, name, case):
    structure = REUSED[case]
    return wp5h/f"block{index:02d}"/f"{name}_baseline_kg_one_step_{structure}.npz"


def exact(out, path):
    with np.load(path,allow_pickle=False) as z:
        for k in ("paths","recommendations","regret","pcs"):
            assert np.array_equal(out[k], z[k]), f"Exact regression failed: {path} {k}"


def legacy_regression(data):
    """Reproduce first original WP5b archived history for both policies/reference."""
    checks = []
    for d in data:
        n = d[0]
        path = BASE/"WP5b_application_v1"/f"{LEGACY_NAMES[n]}_paths.npz"
        pf.hashed_file(path, LEGACY_SHA[n])
        with np.load(path,allow_pickle=False) as z:
            for case in CONTROL_IDS:
                r = controls_start(d, 0, case, 0, legacy=True, reps=1)
                assert np.array_equal(r["paths"][0], z[case][0]), f"Original control regression: {n} {case}"
                checks.append({"reference":n,"case":case,"archive_sha256":pf.sha(path)})
    return checks


def selftest():
    rng = np.random.default_rng(42)
    for A,H,G,params in ((7,3,4,old.BASE_P),(6,5,4,old.BASE_C)):
        Y=rng.uniform(0,1,(A,H*G))
        budgets=(A+2,A+6)
        d=("synthetic",Y,H,G,budgets,params,tuple(range(A)),"synthetic",False)
        K,s2,_,w,gg = ORIGINAL_COV(H,G,params,"additive")
        # Independent parameterization in total covariance, not latent split.
        for case,removed,lev,idx in (("factor_W",params[2]**2,G,gg),("factor_G",params[1]**2,H,w)):
            C=H*G; db=removed*(1-1/lev)/(1-1/C); da=removed/lev-db/C
            target=K+s2*np.eye(C)-removed*(idx[:,None]==idx)+da+db*np.eye(C)
            Q,noise,*_=factor_cov(H,G,params,case)
            assert np.allclose(Q+noise*np.eye(C),target,rtol=0,atol=1e-14)
            factor_task(d,ROOTS[0],case)
        for case in REUSED:
            a = factor_task(d,ROOTS[0],REUSED[case])
            _,b = h.execute((d,ROOTS[0],"baseline","kg_one_step",REUSED[case]))
            assert np.array_equal(a["paths"],b["paths"]) and np.array_equal(a["recommendations"],b["recs"])
        for c in CONTROL_IDS:
            out=controls_start(d,ROOTS[0],c,0,reps=3)
            assert out["paths"].shape==(3,budgets[-1])
        a=factor_task(d,ROOTS[0],"additive")
        b=sharing_start(d,ROOTS[0],"eta0",0)
        assert np.array_equal(b["paths"],a["paths"][:R]) and np.array_equal(b["recommendations"],a["recommendations"][:R])
        for c in ("eta05","eta1"):
            sharing_start(d,ROOTS[0],c,0)
    # The original WP5g independent scalar-envelope check is also run below.
    g.selftest()
    print("CV200 P1 SELFTEST PASS",flush=True)


def writej(p, obj):
    p.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")


def fname(name,case):
    return name+"_"+case+".npz"


def verify_block(folder,index,data):
    manifest=pf.readj(folder/"complete.json")
    expected={fname(d[0],c) for d in data for c in NEW}
    if index==0:
        expected.add("regression.json")
    assert set(manifest)==expected and {p.name for p in folder.iterdir()}==expected|{"complete.json"}
    for f,sha in manifest.items():
        pf.hashed_file(folder/f,sha)
    for d in data:
        for c in NEW:
            p=folder/fname(d[0],c)
            pf.audit_npz(p,d[1],d[4],TOL,expected_audit=False)
            with np.load(p,allow_pickle=False) as z:
                a=z["audit"]
                assert a.shape==((5,) if c in ("eta05","eta1") else (3,))
                assert np.isfinite(a).all() and (a>=0).all() and a.max()<1e-10
                assert z["checks"].shape==(1,) and z["checks"][0]>0
    if index==0:
        r=pf.readj(folder/"regression.json")
        assert len(r["legacy_controls"])==6 and len(r["wp5h_exact"])==9
    return manifest


def run_block(index,data,wp5h,out,workers):
    label=f"block{index:02d}"
    folder=out/label
    if folder.exists():
        verify_block(folder,index,data)
        print("Verified existing",label,flush=True)
        return
    tick=time.perf_counter()
    root=ROOTS[index]
    # The full existing D,F and eta=0 paths independently reproduced at pilot
    # only. Subsequent blocks compare against the hash-verified original files.
    legacy = legacy_regression(data) if index==0 else []
    tasks=[]
    cases=NEW+("F","D","eta0") if index==0 else NEW
    for d in data:
        for case in cases:
            if case.startswith("factor_") or case in REUSED:
                tasks.append((d,root,case,-1))
            else:
                tasks.extend((d,root,case,s) for s in range(d[1].shape[1]))
    grouped={}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures=[pool.submit(worker,t) for t in tasks]
        for j,f in enumerate(as_completed(futures),1):
            n,c,s,r=f.result()
            grouped.setdefault((n,c),{})[s]=r
            if j%20==0 or j==len(futures):
                print(label,f"{j}/{len(futures)} tasks",flush=True)
    tmp=Path(tempfile.mkdtemp(prefix="."+label+"-",dir=out))
    regress=[]
    for d in data:
        n=d[0]
        for c in cases:
            parts=grouped[n,c]
            assert set(parts)==({-1} if c.startswith("factor_") or c in REUSED else set(range(d[1].shape[1])))
            r=combine(parts)
            if c in ("F","D","eta0"):
                fp=frozen_path(wp5h,index,n,"F" if c=="eta0" else c)
                exact(r,fp)
                regress.append({"reference":n,"case":c,"archive_sha256":pf.sha(fp)})
            else:
                np.savez_compressed(tmp/fname(n,c),**r)
    if index==0:
        writej(tmp/"regression.json",{"legacy_controls":legacy,"wp5h_exact":regress})
    writej(tmp/"complete.json",{p.name:pf.sha(p) for p in sorted(tmp.iterdir())})
    verify_block(tmp,index,data)
    tmp.rename(folder)
    print("COMPLETE",label,"5280 new paths; 68640 terminal decisions;",
          round(time.perf_counter()-tick,2),"seconds",flush=True)


def report(data,wp5h,out):
    aggregates=[]; curves=[]; contrasts=[]; block_means=[]; audit=[]
    block_hashes={f"block{i:02d}":verify_block(out/f"block{i:02d}",i,data) for i in range(len(ROOTS))}
    for d in data:
        n,Y,H,G,budgets,*_=d; C=H*G; results={}
        for c in ("F","D")+NEW:
            rr=[]; pp=[]; aa=[]; checks=0
            for i in range(len(ROOTS)):
                path=(frozen_path(wp5h,i,n,c) if c in REUSED else out/f"block{i:02d}"/fname(n,c))
                with np.load(path,allow_pickle=False) as z:
                    rr.append(z["regret"].reshape(C,R,-1))
                    pp.append(z["pcs"].reshape(C,R,-1))
                    aa.append(z["audit"])
                    if c not in REUSED:
                        checks+=int(z["checks"][0])
                block_means.append(dict(reference=n,case=c,block=i,root=ROOTS[i],
                                        mean_regret=float(rr[-1].mean()),mean_pcs=float(pp[-1].mean())))
            r=np.stack(rr,axis=1); p=np.stack(pp,axis=1); x=r.mean(-1)
            results[c]=x
            m,se,df,lo,hi=h.summarize_difference(x,np.zeros_like(x),True,.05)
            aggregates.append(dict(reference=n,case=c,source="WP5h" if c in REUSED else "CV200_P1",
                                   mean_regret=m,mean_pcs=float(p.mean()),se=se,df=df,lo95=lo,hi95=hi,
                                   block_se=float(x.mean((0,2)).std(ddof=1)/np.sqrt(len(ROOTS)))))
            for j,b in enumerate(budgets):
                curves.append(dict(reference=n,case=c,budget=b,mean_regret=float(r[:,:,:,j].mean()),pcs=float(p[:,:,:,j].mean())))
            audit.append(dict(reference=n,case=c,source="WP5h" if c in REUSED else "CV200_P1",
                              paths=C*R*len(ROOTS),terminals=r.size,max_recorded_error=float(np.max(aa)),
                              new_audit_checks=checks))
        for family,label,left,right,paired in CONTRASTS:
            x,y=results[left],results[right]
            m,se,df,lo,hi=h.summarize_difference(x,y,paired,.05)
            size=len(data)*sum(t[0]==family for t in CONTRASTS)
            _,_,_,la,ha=h.summarize_difference(x,y,paired,.05/size)
            bs=float((x-y).mean((0,2)).std(ddof=1)/np.sqrt(len(ROOTS)))
            contrasts.append(dict(reference=n,family=family,contrast=label,paired=paired,
                                  mean_difference=m,se=se,df=df,lo95=lo,hi95=hi,
                                  lo_adjusted=la,hi_adjusted=ha,family_size=size,block_se=bs))
    for name,rows in (("aggregate",aggregates),("curves",curves),("contrasts",contrasts),("block_means",block_means),("audit",audit)):
        tmp=out/f".{name}.csv.tmp"
        with tmp.open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)
        tmp.replace(out/f"{name}.csv")
    assert len(aggregates)==24 and len(curves)==312 and len(contrasts)==27
    manifest=dict(plan=pf.readj(out/"plan.json"),block_hashes=block_hashes,
                  summary_hashes={p.name:pf.sha(p) for p in sorted(out.glob("*.csv"))},
                  new_paths=52800,new_terminal_decisions=686400,
                  reused_paths=17600,reused_terminal_decisions=228800)
    writej(out/"manifest.json",manifest)
    print("CV200_P1_COMPLETE: 52800 new paths; 686400 new terminal decisions",flush=True)
    print("Summary:",out/"aggregate.csv",out/"contrasts.csv",flush=True)


def main():
    home=Path.home()/"praise"
    ap=argparse.ArgumentParser(description=__doc__)
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--selftest",action="store_true")
    mode.add_argument("--pilot",action="store_true")
    mode.add_argument("--complete",action="store_true")
    ap.add_argument("--wp5h",type=Path,default=home/"wp5h_precision_v1")
    ap.add_argument("--wp5f",type=Path,default=home/"wp5f_range_prior_v1")
    ap.add_argument("--historical",type=Path,default=home/"planb_b1_fixed_budget_v1/seven_method_matrix.csv")
    ap.add_argument("--fresh",type=Path,default=BASE/"results/b0001_original_policies_v1/01_baseline/seven_method_matrix.csv")
    ap.add_argument("--cmms",type=Path,default=home/"wp3a_cmms_2026_11_27_v1/reference/primary.csv")
    ap.add_argument("--out",type=Path,default=home/"cv200_p1_v1")
    ap.add_argument("--workers",type=int,default=3)
    args=ap.parse_args()
    if args.selftest:
        selftest(); return
    assert args.workers>0
    subprocess.run([sys.executable,str(P/"preflight.py"),"--repo",str(REPO),
                    "--wp5h",str(args.wp5h),"--wp5f",str(args.wp5f),
                    "--historical",str(args.historical),"--fresh",str(args.fresh),"--cmms",str(args.cmms)],check=True)
    pf.hashed_file(args.wp5h/"manifest.json",EXPECTED_MANIFEST)
    pf.hashed_file(args.wp5h/"plan.json",EXPECTED_PLAN)
    data=[old.load(n,p) for n,p in (("historical",args.historical),("fresh",args.fresh),("cmms",args.cmms))]
    versions=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,pandas=pandas.__version__)
    assert {k:versions[k] for k in ("python","numpy","scipy")}==pf.readj(args.wp5h/"plan.json")["versions"]
    plan=dict(script_sha256=pf.sha(__file__),protocol_sha256=pf.sha(P/"P1_PROTOCOL.md"),
              preflight_sha256=pf.sha(P/"preflight.py"),pinned_blobs=PINNED,wp5h_manifest=EXPECTED_MANIFEST,
              wp5h_plan=EXPECTED_PLAN,refs={d[0]:d[7] for d in data},versions=versions,roots=ROOTS,
              new_cases=list(NEW),reused=REUSED,reps_per_block=R,control_ids=CONTROL_IDS,
              legacy_source_hashes=LEGACY_SHA,contrasts=[list(c) for c in CONTRASTS])
    out=args.out.resolve()
    for frozen in (args.wp5h.resolve(),args.wp5f.resolve(),REPO.resolve()):
        assert out!=frozen and frozen not in out.parents and out not in frozen.parents, "Choose a separate output directory"
    if out.exists():
        assert pf.readj(out/"plan.json")==plan, "Resume plan differs; do not overwrite"
    else:
        assert args.pilot, "Run --pilot first"
        out.mkdir(parents=True,exist_ok=False)
        writej(out/"plan.json",plan)
    if args.complete:
        verify_block(out/"block00",0,data)
        for i in range(1,len(ROOTS)):
            run_block(i,data,args.wp5h,out,args.workers)
        report(data,args.wp5h,out)
    else:
        run_block(0,data,args.wp5h,out,args.workers)
        print("CV200_P1_PILOT_PASS: all six new configurations; 20 repeats per start; no production summary",flush=True)


if __name__=="__main__":
    main()
