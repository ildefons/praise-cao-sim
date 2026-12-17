#!/usr/bin/env python3
"""CV200 P2: Informed and three budget-aware Top2 policies, frozen design."""
import argparse
import csv
import importlib.util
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
from scipy.stats import t as student
import preflight as pf

P = Path(__file__).resolve().parent
BASE = P.parent
REPO = P.parents[3]
ROOTS = tuple(pf.ROOTS)
R = pf.R
TOL = 1e-12
I = "informed"
J = "budgeted_top2"
A = "top2_two_stage_adaptive"
U = "top2_two_stage_uniform"
TOP = (J, A, U)
NEW = (I,) + TOP
REUSED = tuple(pf.POLICIES)
NESTED = REUSED + (I,)
KG = "kg_one_step"
AD = "kg_two_stage_adaptive"
PINNED = dict(pf.SOURCE_BLOBS, **{
    "wp3a_policy_core.py": "517f6e1d34da02d788e1585b91ea599cfe25f298",
    "b1_budget_comparison_v1.py": "b433e7d01da10dcad3448eedeea544ba7cefb33c",
    "b1_condition_selection_controlled_v1.py": "a512c2ae3ddd182cf399a06f8089b3f9b61675a3",
    "b1_kg_one_step_v1.py": "69878a751afefd79f4e84521ac438af45f695c19",
    "extend_b1_original_nine_policy_budgets_v1.py": "d50c9086beb18e12d6db8be69c81ff539d9e6e1c",
})
WP5H_MANIFEST = "dcf06709b7d49993744edbe3d75602f7bb78e9434f416f96b49c064faa527030"
WP5H_PLAN = "2479a9d69b01d52c30f184b7a1a99921af021a840369c8d234867c0e3eb43c1d"
P1_MANIFEST = "3f1902bed4d49e5762037126ccdb7648dc0e834343de155965864e0175cc04f7"

# Same policy numbering as WP3a, except the original prediction controlled
# Top2 pair shares one family stream. No ID collides with WP5h or P1.
def policy_id(name, policy):
    return {I: 2, J: 6, A: 7, U: 8 if name == "cmms" else 7}[policy]

def pairs(name):
    return (
        ("informed", "joint KG minus Informed", KG, I, False),
        ("top2", "adaptive KG minus joint Top2", AD, J, False),
        ("top2", "adaptive KG minus adaptive Top2", AD, A, False),
        ("top2", "adaptive KG minus uniform Top2", AD, U, False),
        ("top2_condition", "uniform minus adaptive Top2", U, A, name != "cmms"),
    )

if not __debug__:
    raise RuntimeError("Run with assertions enabled.")
for rel, digest in PINNED.items():
    pf.require(pf.blob(BASE / rel) == digest, "Pinned source differs: " + rel)
sys.path.insert(0, str(BASE))
import wp3a_policy_core as core
import b1_budget_comparison_v1 as pred
import b1_condition_selection_controlled_v1 as controlled
import b1_kg_one_step_v1 as predkg
from extend_b1_original_nine_policy_budgets_v1 import balanced_score_full_catalog
spec = importlib.util.spec_from_file_location("cv200_p2_wp5f", BASE / "wp5f_range_prior_v1/replay.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
assert not ({2,6,7,8} & set(old.IDS.values()))
assert not ({2,6,7,8} & {100,101})

class RankRNG:
    """Map a fixed U[0,1) to a rank in the original ordered choice set."""
    def __init__(self, u):
        self.u = u
    def choice(self, choices):
        return choices[int(self.u * len(choices))]

def streams(name, root, starts, reps, policy, budget, last):
    pid = policy_id(name, policy)
    return np.array([[np.random.default_rng(np.random.SeedSequence(
        [root, int(s), int(r), pid] + ([] if budget is None else [budget]) + [sid]
    )).random(last) for sid in (0,33,44)] for s,r in zip(starts,reps)])

def select(policy, t, B, mu, q, gain, avail, count, nh, ng, h, g, draws):
    E, m, c = avail.shape
    ix = np.arange(E)
    balance_cond = -10*nh[:,:,h]-2*ng[:,:,g]
    balance = -100*count[:,:,None]+balance_cond
    if policy == I:
        gap = mu[:,:,None]-mu[:,None,:]
        v = np.maximum(1e-10,q[:,:,None]+q[:,None,:])
        weights = np.exp(-.5*gap**2/v)
        weights[:,np.arange(m),np.arange(m)] = 0
        scores = gain*weights.sum(2)[:,:,None]
        ac = old.picks(scores.reshape(E,-1),avail.reshape(E,-1),draws[:,0,t])
        return ac//c,ac%c
    coverage = t < m+(B-m+1)//2
    leaders = np.argsort(mu,axis=1,kind="stable")[:,:2]
    lead = np.zeros((E,m),bool)
    lead[ix[:,None],leaders] = True
    shortlist = avail & lead[:,:,None]
    has = shortlist.any((1,2))
    if policy == J:
        use = np.zeros(E,bool) if coverage else has
        allowed = np.where(use[:,None,None],shortlist,avail)
        scores = np.where(use[:,None,None],gain,balance)
        ac = old.picks(scores.reshape(E,-1),allowed.reshape(E,-1),draws[:,0,t])
        return ac//c,ac%c
    if coverage:
        allowed, arms, cond = avail, -count.astype(float), balance_cond
    else:
        allowed = np.where(has[:,None,None],shortlist,avail)
        n = shortlist.sum(2)
        focus = np.divide(np.where(shortlist,gain,0).sum(2),n,out=np.full((E,m),-np.inf),where=n>0)
        arms = np.where(has[:,None],focus,-count.astype(float))
        cond = np.where(has[:,None,None],gain,0.)
    a = old.picks(arms,allowed.any(2),draws[:,1,t])
    scores = cond[ix,a] if policy == A else np.zeros((E,c))
    cell = old.picks(scores,allowed[ix,a],draws[:,2,t])
    return a,cell

def replay(data, root, policy, budget=None, repeats=R, regression=False):
    name,Y,H,G,budgets,params,methods,*_ = data
    m,c = Y.shape
    checkpoints = budgets if policy==I else (budget,)
    B = checkpoints[-1]
    starts = np.repeat(np.arange(c),repeats)
    reps = np.tile(np.arange(repeats),c)
    E = len(starts); ix = np.arange(E)
    K,s2,m0,h,g = old.covariance(H,G,params,"additive")
    draws = streams(name,root,starts,reps,policy,budget,B)
    Q = np.broadcast_to(K,(E,m,c,c)).copy()
    M = np.full((E,m,c),m0)
    avail = np.ones((E,m,c),bool)
    count = np.zeros((E,m),int)
    nh = np.zeros((E,m,H),int)
    ng = np.zeros((E,m,G),int)
    path = np.empty((E,B),np.int16)
    rec = np.empty((E,len(checkpoints)),np.int16)
    regret = np.empty(rec.shape,float)
    pcs = np.empty(rec.shape,bool)
    audit = np.zeros(3); checks=0
    truth = Y.mean(1)
    def reveal(a,cell,t):
        assert avail[ix,a,cell].all()
        mat = Q[ix,a]; col = mat[ix,:,cell]
        denom = s2+mat[ix,cell,cell]
        M[ix,a] += col*((Y[a,cell]-M[ix,a,cell])/denom)[:,None]
        Q[ix,a] = mat-col[:,:,None]*col[:,None,:]/denom[:,None,None]
        avail[ix,a,cell] = False
        count[ix,a] += 1
        nh[ix,a,h[cell]] += 1
        ng[ix,a,g[cell]] += 1
        path[:,t] = a*c+cell
    # A pure coefficient-space selector provides an independent action and
    # posterior oracle on each representative regression trajectory.
    model = core.Gaussian(core.Catalogue(methods,range(H),range(G)),params)
    reps_to_check = list(range(0,E,repeats))
    histories = {e:core.History(model) for e in reps_to_check} if regression else {}
    for a in range(m):
        reveal(np.full(E,a),starts,a)
        for e,hist in histories.items(): hist.reveal(a,int(starts[e]),float(Y[a,starts[e]]))
    j=0
    for t in range(m,B+1):
        mu = M.mean(2)
        if t in checkpoints:
            rec[:,j] = mu.argmin(1)
            regret[:,j] = np.maximum(0,truth[rec[:,j]]-truth.min())
            pcs[:,j] = regret[:,j]<=TOL
            assert np.all(count.sum(1)==t)
            for e in reps_to_check:
                for a in range(m):
                    o=np.flatnonzero(~avail[e,a]); u=np.flatnonzero(avail[e,a])
                    D=K[np.ix_(o,o)]+s2*np.eye(len(o)); cross=K[:,o]
                    md=m0+cross@np.linalg.solve(D,Y[a,o]-m0)
                    qd=K-cross@np.linalg.solve(D,cross.T)
                    finite=(Y[a,o].sum()+md[u].sum())/c
                    scaled=m0+(1+s2/K.sum(1)[0])*(mu[e,a]-m0)
                    gd=qd.mean(0)**2/(s2+np.diag(qd))
                    ga=Q[e,a].mean(0)**2/(s2+np.diag(Q[e,a]))
                    audit=np.maximum(audit,[max(np.max(abs(md-M[e,a])),np.max(abs(qd-Q[e,a]))),abs(finite-scaled),np.max(abs(gd-ga))])
                checks+=1
                if regression:
                    assert abs(histories[e].mu[rec[e,j]]-histories[e].mu.min())<TOL
            j+=1
        if t==B: break
        q=Q.mean((2,3))
        gain=Q.mean(2)**2/(s2+np.diagonal(Q,axis1=2,axis2=3))
        a,cell=select(policy,t,B,mu,q,gain,avail,count,nh,ng,h,g,draws)
        for e,hist in histories.items():
            rngs = tuple(RankRNG(draws[e,i,t]) for i in range(3))
            expected = core.select_action(policy,hist,None if policy==I else B,rngs)
            assert expected==(a[e],cell[e]), (name,policy,t,e,expected,(a[e],cell[e]))
            if name!="cmms":
                seen=[(int(ac)//c,int(ac)%c,float(Y[int(ac)//c,int(ac)%c])) for ac in path[e,:t]]
                if policy in (I,J):
                    expected=pred.select_action(policy,seen,B,rngs[0],m)
                else:
                    arms,cond,remaining=controlled.acquisition(seen,"top2",B,pred,predkg)
                    aa=controlled.pick(arms,rngs[1]); cs=remaining[aa]
                    cc=cs[controlled.pick(cond[aa],rngs[2])] if policy==A else int(rngs[2].choice(cs))
                    expected=aa,cc
                assert expected==(a[e],cell[e]),("legacy prediction",policy,t,e,expected,(a[e],cell[e]))
            hist.reveal(int(a[e]),int(cell[e]),float(Y[a[e],cell[e]]))
        reveal(a,cell,t)
    assert j==len(checkpoints) and audit.max()<1e-10
    assert (np.diff(np.sort(path,axis=1),axis=1)>0).all()
    return dict(paths=path,recommendations=rec,regret=regret,pcs=pcs,audit=audit,checks=np.array([checks]))

def check_raw(p,data,policy,budget,repeats=R):
    _,Y,_,_,budgets,*_ = data
    m,c=Y.shape; E=c*repeats
    bs=budgets if policy==I else (budget,)
    with np.load(p,allow_pickle=False) as z:
        assert set(z.files)=={"paths","recommendations","regret","pcs","audit","checks"}
        path,rec,r,pcs=(z[k] for k in ("paths","recommendations","regret","pcs"))
        assert path.shape==(E,bs[-1]) and rec.shape==r.shape==pcs.shape==(E,len(bs))
        assert np.issubdtype(path.dtype,np.integer) and np.issubdtype(rec.dtype,np.integer)
        assert np.array_equal(path[:,:m],np.repeat(np.arange(c),repeats)[:,None]+c*np.arange(m))
        assert (path>=0).all() and (path<m*c).all() and (np.diff(np.sort(path,axis=1),axis=1)>0).all()
        assert (rec>=0).all() and (rec<m).all()
        truth=Y.mean(1)
        rr=np.maximum(0,truth[rec]-truth.min())
        assert np.array_equal(r,rr) and np.array_equal(pcs,rr<=TOL)
        assert z["audit"].shape==(3,) and np.isfinite(z["audit"]).all() and (z["audit"]>=0).all() and z["audit"].max()<1e-10
        assert np.array_equal(z["checks"],[c*len(bs)])
        return r.copy(),pcs.copy(),len(path),float(z["audit"].max())

def fn(name,policy,budget):
    return name+"_"+policy+("" if budget is None else "_B"+str(budget))+".npz"

def jobs(data):
    return [(d,k,b) for d in data for k in NEW for b in ((None,) if k==I else d[4])]

def worker(task):
    d,root,policy,b=task
    return fn(d[0],policy,b),replay(d,root,policy,b)

def writej(p,obj):
    p.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")

def verify_block(folder,index,data):
    manifest=pf.readj(folder/"complete.json")
    expected={fn(d[0],k,b) for d,k,b in jobs(data)}
    if index==0: expected.add("regression.json")
    assert set(manifest)==expected and {p.name for p in folder.iterdir()}==expected|{"complete.json"}
    for f,sha in manifest.items(): pf.hashed_file(folder/f,sha)
    for d,k,b in jobs(data): check_raw(folder/fn(d[0],k,b),d,k,b)
    if index==0:
        assert pf.readj(folder/"regression.json")["checked_cases"]==3*40
    return manifest

def run_block(index,data,out,workers):
    folder=out/f"block{index:02d}"
    if folder.exists():
        verify_block(folder,index,data)
        print("Verified existing",folder.name,flush=True)
        return
    tick=time.perf_counter()
    temp=Path(tempfile.mkdtemp(prefix="."+folder.name+"-",dir=out))
    if index==0:
        # One representative trajectory per start for every reference/policy/
        # budget, checked step-by-step against the original selectors.
        pred.balanced_score=balanced_score_full_catalog
        for d,k,b in jobs(data):
            replay(d,ROOTS[index],k,b,repeats=1,regression=True)
        writej(temp/"regression.json",{"checked_cases":len(jobs(data)),"checks":"original coefficient core; prediction also legacy selectors; one trajectory per start"})
        print("PILOT ORIGINAL SELECTOR REGRESSION PASS",flush=True)
    tasks=[(d,ROOTS[index],k,b) for d,k,b in jobs(data)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures=[pool.submit(worker,x) for x in tasks]
        for j,f in enumerate(as_completed(futures),1):
            name,res=f.result()
            np.savez_compressed(temp/name,**res)
            if j%20==0 or j==len(futures): print(folder.name,f"{j}/{len(futures)} tasks",flush=True)
    writej(temp/"complete.json",{p.name:pf.sha(p) for p in sorted(temp.iterdir())})
    verify_block(temp,index,data)
    temp.rename(folder)
    print("COMPLETE",folder.name,"35200 histories; 45760 terminals;",round(time.perf_counter()-tick,2),"seconds",flush=True)

def summarize(x,y=None,nested_x=True,nested_y=True,paired=False,alpha=.05):
    # x,y: starts x independent seed blocks x replicates x budgets.
    # Independence across budget-specific trials is retained in the variance.
    c,nb,r,k=x.shape; n=nb*r
    if y is None:
        delta=x.mean()
        zs=[(x,nested_x)]
    elif paired:
        assert nested_x==nested_y and x.shape==y.shape
        delta=(x-y).mean()
        zs=[(x-y,nested_x)]
    else:
        delta=x.mean()-y.mean()
        zs=[(x,nested_x),(y,nested_y)]
    terms=[]
    for z,nested in zs:
        z=z.reshape(c,n,k)
        if nested: terms.extend(z.mean(2).var(1,ddof=1)/(c*c*n))
        else: terms.extend((z.var(1,ddof=1)/(c*c*n*k*k)).ravel())
    v=np.asarray(terms); se=math.sqrt(v.sum())
    df=float(v.sum()**2/(v@v/(n-1))) if se else float("inf")
    width=student.ppf(1-alpha/2,df)*se
    bm=x.mean((0,2,3)) if y is None else (x-y).mean((0,2,3))
    return float(delta),se,df,float(delta-width),float(delta+width),float(bm.std(ddof=1)/math.sqrt(nb))

def report(data,out,wp5h):
    block_hashes={f"block{i:02d}":verify_block(out/f"block{i:02d}",i,data) for i in range(10)}
    aggregates=[]; curves=[]; contrasts=[]; blocks=[]; audits=[]
    new_paths=new_terminals=0
    for d in data:
        name,Y,H,G,budgets,*_=d; c=H*G
        results={}
        for k in REUSED+NEW:
            rr=[]; pp=[]; errs=[]; paths=0
            for i in range(10):
                if k in REUSED:
                    p=wp5h/f"block{i:02d}"/f"{name}_baseline_{k}_additive.npz"
                    r,pcs,n,_=pf.audit_npz(p,Y,budgets,TOL)
                    with np.load(p,allow_pickle=False) as z: err=float(z["audit"].max())
                    paths+=n; errs.append(err)
                else:
                    parts=[check_raw(out/f"block{i:02d}"/fn(name,k,b),d,k,b) for b in ((None,) if k==I else budgets)]
                    r=np.concatenate([a[0] for a in parts],1)
                    pcs=np.concatenate([a[1] for a in parts],1)
                    paths+=sum(a[2] for a in parts); errs.extend(a[3] for a in parts)
                rr.append(r.reshape(c,R,-1)); pp.append(pcs.reshape(c,R,-1))
                blocks.append(dict(reference=name,policy=k,block=i,root=ROOTS[i],mean_regret=float(r.mean()),mean_pcs=float(pcs.mean())))
            x=np.stack(rr,1); pc=np.stack(pp,1); results[k]=x
            m,se,df,lo,hi,bs=summarize(x,nested_x=k in NESTED)
            source="WP5h" if k in REUSED else "CV200_P2"
            aggregates.append(dict(reference=name,policy=k,source=source,mean_regret=m,mean_pcs=float(pc.mean()),se=se,df=df,lo95=lo,hi95=hi,block_se=bs))
            for j,b in enumerate(budgets):
                curves.append(dict(reference=name,policy=k,budget=b,mean_regret=float(x[:,:,:,j].mean()),pcs=float(pc[:,:,:,j].mean())))
            audits.append(dict(reference=name,policy=k,source=source,paths=paths,terminals=x.size,max_recorded_error=max(errs)))
            if k in NEW: new_paths+=paths; new_terminals+=x.size
        for family,label,left,right,paired in pairs(name):
            size=3*sum(v[0]==family for v in pairs(name))
            x,y=results[left],results[right]
            args=(x,y,left in NESTED,right in NESTED,paired)
            m,se,df,lo,hi,bs=summarize(*args)
            _,_,_,la,ha,_=summarize(*args,alpha=.05/size)
            contrasts.append(dict(reference=name,family=family,contrast=label,paired=paired,mean_difference=m,se=se,df=df,lo95=lo,hi95=hi,lo_adjusted=la,hi_adjusted=ha,family_size=size,block_se=bs))
    assert (new_paths,new_terminals)==(352000,457600)
    assert (len(aggregates),len(curves),len(contrasts),len(blocks),len(audits))==(27,351,15,270,27)
    for label,rows in (("aggregate",aggregates),("curves",curves),("contrasts",contrasts),("block_means",blocks),("audit",audits)):
        tmp=out/f".{label}.csv.tmp"
        with tmp.open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        tmp.replace(out/f"{label}.csv")
    writej(out/"manifest.json",dict(plan=pf.readj(out/"plan.json"),block_hashes=block_hashes,
        summary_hashes={p.name:pf.sha(p) for p in sorted(out.glob("*.csv"))},
        new_paths=new_paths,new_terminal_decisions=new_terminals,
        reused_paths=44000,reused_terminal_decisions=572000))
    print("CV200_P2_COMPLETE: 352000 new histories; 457600 terminal decisions",flush=True)

def selftest():
    pred.balanced_score=balanced_score_full_catalog
    rng=np.random.default_rng(42)
    for name,m,H,G,params in (("historical",7,3,4,old.BASE_P),("cmms",6,5,4,old.BASE_C)):
        Y=rng.uniform(0,1,(m,H*G))
        budgets=(m+1,m+4,m*H*G-1)
        d=(name,Y,H,G,budgets,params,tuple(range(m)),"synthetic",False)
        for k in NEW:
            for b in ((None,) if k==I else budgets):
                result=replay(d,ROOTS[0],k,b,repeats=2,regression=True)
                with tempfile.TemporaryDirectory() as tmp:
                    p=Path(tmp)/"test.npz"
                    np.savez_compressed(p,**result);check_raw(p,d,k,b,repeats=2)
        start=np.array([0]); rep=np.array([0])
        da=streams(name,ROOTS[0],start,rep,A,budgets[0],budgets[0])
        du=streams(name,ROOTS[0],start,rep,U,budgets[0],budgets[0])
        assert np.array_equal(da,du)==(name!="cmms")
        assert not np.array_equal(da,streams(name,ROOTS[0],start,rep,A,budgets[1],budgets[1])[:,:,:budgets[0]])
        # Informed must be prefix-invariant; terminal budget cannot enter seeds or selection.
        a=replay(d,ROOTS[0],I,repeats=2)
        smaller=(*d[:4],budgets[:2],*d[5:])
        b=replay(smaller,ROOTS[0],I,repeats=2)
        assert np.array_equal(a["paths"][:,:budgets[1]],b["paths"])
        assert np.array_equal(a["recommendations"][:,:2],b["recommendations"])
    x=rng.normal(size=(12,10,20,13)); y=x+.2
    d,se,*_=summarize(x,y,False,False,True)
    assert abs(d+.2)<1e-13 and se<1e-13
    # Perfectly correlated budget columns are not allowed to shrink nested SE.
    z=np.repeat(x[:,:,:,:1],13,axis=3)
    assert np.isclose(summarize(z,nested_x=True)[1],math.sqrt(13)*summarize(z,nested_x=False)[1])
    print("CV200_P2_SELFTEST_PASS",flush=True)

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
    ap.add_argument("--out",type=Path,default=home/"cv200_p2_v1")
    ap.add_argument("--workers",type=int,default=3)
    args=ap.parse_args()
    if args.selftest: selftest(); return
    assert args.workers>0
    subprocess.run([sys.executable,str(P/"preflight.py"),"--repo",str(REPO),"--wp5h",str(args.wp5h),"--wp5f",str(args.wp5f),"--historical",str(args.historical),"--fresh",str(args.fresh),"--cmms",str(args.cmms)],check=True)
    pf.hashed_file(args.wp5h/"manifest.json",WP5H_MANIFEST)
    pf.hashed_file(args.wp5h/"plan.json",WP5H_PLAN)
    pf.hashed_file(args.p1/"manifest.json",P1_MANIFEST)
    data=[old.load(n,p) for n,p in (("historical",args.historical),("fresh",args.fresh),("cmms",args.cmms))]
    versions=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__)
    assert versions==pf.readj(args.wp5h/"plan.json")["versions"]
    plan=dict(script_sha256=pf.sha(__file__),protocol_sha256=pf.sha(P/"P2_PROTOCOL.md"),preflight_sha256=pf.sha(P/"preflight.py"),pinned_blobs=PINNED,wp5h_manifest=WP5H_MANIFEST,wp5h_plan=WP5H_PLAN,p1_manifest=P1_MANIFEST,
        refs={d[0]:d[7] for d in data},versions=versions,roots=list(ROOTS),reps_per_block=R,new_cases=list(NEW),reused=list(REUSED),
        policy_ids={d[0]:{k:policy_id(d[0],k) for k in NEW} for d in data},contrasts={d[0]:[list(x) for x in pairs(d[0])] for d in data},
        stream_convention="uniform rank per acquisition as WP5h, budget in Top2 only; prediction controlled pair matched; CMMS separate",
        thread_environment={k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")})
    out=args.out.resolve()
    for frozen in (args.wp5h.resolve(),args.wp5f.resolve(),args.p1.resolve(),REPO.resolve(),args.historical.resolve(),args.fresh.resolve(),args.cmms.resolve()):
        assert out!=frozen and frozen not in out.parents and out not in frozen.parents,"Choose separate output directory"
    if out.exists(): assert pf.readj(out/"plan.json")==plan,"Resume plan differs"
    else:
        assert args.pilot,"Run --pilot first"
        out.mkdir(parents=True,exist_ok=False);writej(out/"plan.json",plan)
    if args.complete:
        verify_block(out/"block00",0,data)
        for i in range(1,len(ROOTS)): run_block(i,data,out,args.workers)
        report(data,out,args.wp5h)
    else:
        run_block(0,data,out,args.workers)
        print("CV200_P2_PILOT_PASS: all four new policies; 20 repeats per start; no production summary",flush=True)

if __name__=="__main__":
    main()
