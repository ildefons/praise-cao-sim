#!/usr/bin/env python3
"""WP5g v1: frozen cross-method centered-factor sharing protocol.
Retrospective fixed-catalogue replay; eta=(0,.5,1), original WP5f priors,
all starts, 20 repeats, 13 nested budgets, same WP5f joint-KG random streams.
No tuning, no fresh evaluations. Finite losses are jointly Gaussian; observed
cells are revealed exactly once. Shared covariance U=eta P F P; diagonal
blocks M=K+sigma^2 I, off-diagonal U. P centers conditions; F is the two
factor covariance components. Marginals and prior covariance of method means
are preserved. This studies centered additive sharing, not arbitrary shared
condition effects, and does not estimate actual sharing. Primary mean regret
and PCS equally averaged over all budgets and start/repetition pairs; paired
stratified bootstrap, 2000 draws, six Bonferroni-adjusted intervals for the
eta-minus-zero contrasts, conditional on the three fixed matrices. Report all
levels and curves; no best-level selection. Same root as WP5f is intentional.
"""
import argparse,csv,hashlib,importlib.util,json,math,platform,sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import scipy
from scipy.special import ndtr
P=Path(__file__).resolve().parent
OLD=P.parent/'wp5f_range_prior_v1'
spec=importlib.util.spec_from_file_location('wp5f',OLD/'replay.py'); old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
ETAS=(0.,.5,1.); REPS=old.REPS; TOL=old.TOL

def prior(A,H,G,params,eta):
    K,s2,m0,h,g=old.covariance(H,G,params,'additive'); C=H*G
    F=K-params[0]**2; P0=np.eye(C)-np.ones((C,C))/C
    M=K+s2*np.eye(C); U=eta*(P0@F@P0); U=(U+U.T)/2
    S=np.kron(np.eye(A),M-U)+np.kron(np.ones((A,A)),U)
    W=np.kron(np.eye(A),np.ones((1,C))/C)
    assert np.linalg.eigvalsh(S).min()>0
    assert np.allclose(U.sum(0),0,atol=1e-14)
    for a in range(A): assert np.allclose(S[a*C:(a+1)*C,a*C:(a+1)*C],M,atol=1e-14)
    assert np.allclose(W@S@W.T,np.eye(A)*M.mean(),atol=1e-14)
    return S,W,m0,1+s2/K.sum(1)[0]

def pdf(z):return np.exp(-.5*z*z)/math.sqrt(2*math.pi)

def score(mu,b):
    # mu [E,A], b [E,N,A]. Line i is minimal where all pairwise
    # inequalities (b_i-b_j) z <= mu_j-mu_i hold. Integrate there.
    a=mu-mu.min(1,keepdims=True)
    d=b[:,:,:,None]-b[:,:,None,:]; rhs=(a[:,None,:]-a[:,:,None])[:,None,:,:]
    cross=np.divide(rhs,d,out=np.zeros_like(d),where=d!=0)
    lo=np.where(d<0,cross,-np.inf).max(-1); hi=np.where(d>0,cross,np.inf).min(-1)
    A=mu.shape[1]; ix=np.arange(A)
    duplicate=(d==0)&((rhs<0)|((rhs==0)&(ix[None,:]<ix[:,None])))
    valid=(lo<hi)&~duplicate.any(-1)
    p=np.where(lo>0,ndtr(-lo)-ndtr(-hi),ndtr(hi)-ndtr(lo))
    val=np.where(valid,-a[:,None,:]*p+b*(pdf(hi)-pdf(lo)),0).sum(-1)
    assert val.min()>=-1e-12
    return np.maximum(val,0)

def scalar_score(mu,b):
    # Independent reference: build the lower envelope in descending slope order.
    a=mu-mu.min(); stack=[]
    for i in sorted(range(len(a)),key=lambda i:(-b[i],a[i],i)):
        if stack and b[i]==b[stack[-1][0]]:continue
        x=-np.inf
        while stack:
            j,l=stack[-1];x=(a[i]-a[j])/(b[j]-b[i])
            if x>l:break
            stack.pop()
        if not stack:x=-np.inf
        stack.append((i,x))
    val=0.
    for n,(i,l) in enumerate(stack):
        u=stack[n+1][1] if n+1<len(stack) else np.inf
        p=ndtr(-l)-ndtr(-u) if l>0 else ndtr(u)-ndtr(l)
        val+=-a[i]*p+b[i]*(pdf(u)-pdf(l))
    return max(0.,val)

def direct(S,W,m0,y,obs):
    cross=S[:,obs]; mat=S[np.ix_(obs,obs)]
    m=m0+cross@np.linalg.solve(mat,y[obs]-m0)
    Q=S-cross@np.linalg.solve(mat,cross.T)
    return m,Q

def run_start(task):
    data,eta,st=task; name,Y,H,G,budgets,params,methods,digest,reconstructed=data
    A,C=Y.shape; N=A*C; E=REPS; B=budgets[-1]; y=Y.ravel();truth=Y.mean(1); ix=np.arange(E)
    S,W,m0,scale=prior(A,H,G,params,eta)
    streams=np.array([np.random.default_rng(np.random.SeedSequence([old.ROOT,st,r,old.IDS['kg_one_step'],0])).random(B) for r in range(E)])
    Q=np.broadcast_to(S,(E,N,N)).copy(); m=np.full((E,N),m0); available=np.ones((E,N),bool)
    path=np.empty((E,B),np.int16); rec=np.empty((E,len(budgets)),np.int16)
    audit=np.zeros(5); checks=0
    def reveal(ac,t):
        assert available[ix,ac].all(); col=Q[ix,:,ac]; v=Q[ix,ac,ac]; assert (v>0).all()
        m[:]+=col*((y[ac]-m[ix,ac])/v)[:,None]; Q[:]-=col[:,:,None]*col[:,None,:]/v[:,None,None]
        # Enforce exact conditioning of known cells against floating round-off.
        Q[ix,ac,:]=0; Q[ix,:,ac]=0;m[ix,ac]=y[ac];available[ix,ac]=False;path[:,t]=ac
    for a in range(A): reveal(np.full(E,a*C+st),a)
    bi=0
    for t in range(A,B+1):
        mu=m@W.T
        if t in budgets:
            rec[:,bi]=mu.argmin(1);bi+=1
            md,qd=direct(S,W,m0,y,path[0,:t]);audit[0]=max(audit[0],np.max(abs(md-m[0])));audit[1]=max(audit[1],np.max(abs(qd-Q[0])))
            audit[2]=max(audit[2],np.max(abs(W@md-mu[0])))
        if t==B:break
        v=np.diagonal(Q,axis1=1,axis2=2);assert (v[available]>0).all()
        b=np.divide(Q@W.T,np.sqrt(np.where(available,v,1.))[:,:,None])
        sc=score(mu,b)
        # WP5f's independent latent KG scores are scaled by the same positive
        # affine finite-target multiplier. Keep its absolute tie tolerance.
        if eta==0:
            own=b.reshape(E,A,C,A)[:,np.arange(A),:,np.arange(A)].transpose(1,0,2)
            ref=old.kg(mu,own**2).reshape(E,N)
            audit[3]=max(audit[3],np.max(abs(sc[available]-ref[available])))
        ac=old.picks(sc/scale,available,streams[:,t])
        if t==A or t in budgets:
            md,qd=direct(S,W,m0,y,path[0,:t]); mm=W@md; valid=np.flatnonzero(available[0]); sd=np.sqrt(np.diag(qd)[valid]); slopes=(W@qd[:,valid]/sd).T
            exact=np.array([scalar_score(mm,z) for z in slopes]); checks+=len(valid)
            audit[4]=max(audit[4],np.max(abs(exact-sc[0,valid])))
            assert exact.max()-exact[np.where(valid==ac[0])[0][0]]<=scale*TOL+1e-12
        reveal(ac,t)
    assert bi==len(budgets) and (np.diff(np.sort(path,axis=1),axis=1)>0).all()
    assert np.max(audit)<1e-10,audit
    regret=np.maximum(0,truth[rec]-truth.min());pcs=regret<=TOL
    return name,eta,st,path,rec,regret,pcs,audit,checks

def selftest():
    rng=np.random.default_rng(42)
    for A in (2,6,7):
        m=rng.normal(size=(8,A)); b=rng.normal(size=(8,23,A));b[:,0,:]=0;b[:,1,:]=1;b[:,2,1]=b[:,2,0];m[0,1]=m[0,0]
        a=score(m,b);r=np.array([[scalar_score(mm,z) for z in bb] for mm,bb in zip(m,b)])
        assert np.max(abs(a-r))<1e-12
    # Synthetic crossed full trajectories: compare independent replay exactly.
    for A,H,G,params in ((7,3,4,old.BASE_P),(6,5,4,old.BASE_C)):
        y=rng.uniform(0,1,(A,H*G));data=('synthetic',y,H,G,(A+3,A+8),params,tuple(range(A)),'synthetic',False)
        ref=old.replay((data,'baseline','kg_one_step','additive'))
        for eta in ETAS:
            rr=run_start((data,eta,0))
            if eta==0:
                assert np.array_equal(rr[3],ref['paths'][:REPS]);assert np.array_equal(rr[4],ref['recs'][:REPS]);assert np.array_equal(rr[5],ref['regret'][:REPS])
    print('SELFTEST PASS',flush=True)

def bootstrap(v,C):
    a=v.mean(1).reshape(C,REPS);rng=np.random.default_rng(20261204); ids=rng.integers(REPS,size=(2000,C,REPS));b=a[np.arange(C)[None,:,None],ids].mean((1,2));p=.05/12
    return [float(v.mean()),*map(float,np.quantile(b,[p,1-p])),*map(float,np.quantile(b,[.025,.975]))]

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--selftest',action='store_true');ap.add_argument('--historical',type=Path);ap.add_argument('--fresh',type=Path,default=OLD/'fresh.csv');ap.add_argument('--cmms',type=Path);ap.add_argument('--wp5f',type=Path);ap.add_argument('--out',type=Path);ap.add_argument('--workers',type=int,default=4);args=ap.parse_args()
    selftest()
    if args.selftest:return
    assert all((args.historical,args.cmms,args.wp5f,args.out)),'All three references and prior WP5f output directory required'
    data=[old.load('historical',args.historical),old.load('fresh',args.fresh),old.load('cmms',args.cmms)]
    m5=json.loads((args.wp5f/'manifest.json').read_text()); assert m5['script_sha256']==old.sha(OLD/'replay.py'); assert m5['root']==old.ROOT and m5['repeats']==REPS
    refs={r['name']:r for r in m5['references']}; archived={}
    for d in data:
        n=d[0];assert refs[n]['source_sha256']==d[7] and not refs[n]['reconstructed'];assert refs[n]['budgets']==list(d[4])
        f=args.wp5f/f'{n}_baseline_kg_one_step_additive.npz';assert old.sha(f)==m5['results_sha256'][f.name];archived[n]=np.load(f)
    args.out.mkdir(parents=True,exist_ok=False)
    tasks=[(d,e,s) for d in data for e in ETAS for s in range(d[2]*d[3])];res={}
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for rr in ex.map(run_start,tasks):
            n,e,s=rr[:3];res[n,e,s]=rr[3:];print(n,e,'start',s,'PASS',flush=True)
    agg=[];curves=[];contrasts=[];audits=[];R={}
    for d in data:
        n,Y,H,G,budgets,*_=d;C=H*G;truth=Y.mean(1)
        for e in ETAS:
            rows=[res[n,e,s] for s in range(C)];path,rec,r,p=(np.concatenate([x[i] for x in rows]) for i in range(4));a=np.max([x[4] for x in rows],axis=0);checks=sum(x[5] for x in rows)
            assert np.array_equal(r,np.maximum(0,truth[rec]-truth.min())) and np.array_equal(p,r<=TOL)
            assert np.all(path[:,:len(Y)]==np.repeat(np.arange(C),REPS)[:,None]+C*np.arange(len(Y)))
            if e==0:
                for key,val in [('paths',path),('recommendations',rec),('regret',r),('pcs',p)]:assert np.array_equal(val,archived[n][key]),f'WP5f exact regression failed: {n} {key}'
            np.savez_compressed(args.out/f'{n}_eta{e:g}.npz',paths=path,recommendations=rec,regret=r,pcs=p);R[n,e]=r
            agg.append(dict(reference=n,eta=e,mean_regret=float(r.mean()),mean_pcs=float(p.mean())))
            for i,b in enumerate(budgets):curves.append(dict(reference=n,eta=e,budget=b,mean_regret=float(r[:,i].mean()),pcs=float(p[:,i].mean())))
            audits.append(dict(reference=n,eta=e,trajectories=len(path),terminals=r.size,score_checks=checks,mean_error=a[0],covariance_error=a[1],target_error=a[2],independent_score_error=a[3],envelope_score_error=a[4],wp5f_exact_regression=e==0))
        for e in ETAS[1:]:
            m,l,u,ln,un=bootstrap(R[n,e]-R[n,0.],C);contrasts.append(dict(reference=n,eta=e,mean_difference=m,lo_bonf=l,hi_bonf=u,lo95=ln,hi95=un))
    for name,rows in [('aggregate',agg),('curves',curves),('contrasts',contrasts),('audit',audits)]:
        with (args.out/(name+'.csv')).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    manifest=dict(script_sha256=old.sha(__file__),wp5f_script_sha256=old.sha(OLD/'replay.py'),wp5f_manifest_sha256=old.sha(args.wp5f/'manifest.json'),references=[refs[d[0]] for d in data],etas=ETAS,root=old.ROOT,repeats=REPS,versions=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__),results_sha256={f.name:old.sha(f) for f in args.out.iterdir()})
    (args.out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('PASS: all three references; exact WP5f zero-sharing regression; audit passed',flush=True)
    for row in agg+contrasts:print(row,flush=True)
if __name__=='__main__':main()
