#!/usr/bin/env python3
"""Range-only retrospective prior test; vectorized covariance posterior implementation.
Policies mirror the frozen wp3a_policy_core.py nested rules. New matched uniform
streams (not byte-identical old RNG streams). Evaluator is the sole reader of Y.
"""
import argparse,csv,hashlib,json,math,platform
from pathlib import Path
import numpy as np
import scipy
from scipy.special import ndtr
from concurrent.futures import ProcessPoolExecutor
ROOT=20261203; REPS=20; TOL=1e-12
P=Path(__file__).resolve().parent
PRED_METHODS=('M1','M2','M3_FULL343','ORIGINAL_TOP14_B1400','ORIGINAL_TOP1_B1400','FIXED_CV_TOP14','FIXED_CV_TOP1')
PRED_H=('P1','P3','P4'); PRED_G=('G_PAR','G_PARSEQ','G_SEQ','G_SEQPAR')
CMMS_METHODS=('NoOp','LL','Heuristic','Myopic','DQN','AIF-Hier')
CMMS_H=('2-node-homo-light','2-node-het-light','5-node-light','8-node-light','8-node-heavy')
CMMS_G=('ramp_up','burst','steady_overload','oscillating')
B_P=(10,15,20,25,30,35,40,45,55,65,70,75,80)
B_C=(14,21,29,36,43,50,57,64,79,93,100,107,114)
BASE_P=(.12,.07,.045,.055,.17);BASE_C=(.20,.12,.08,.09,.50)
GENERIC=(1/math.sqrt(48),)*4+(.5,)
CASES=[('random','additive'),('balanced','additive'),('kg_one_step','additive'),('kg_two_stage_adaptive','additive'),('kg_two_stage_uniform','additive'),('kg_one_step','exchangeable'),('kg_two_stage_adaptive','exchangeable')]
IDS={'random':0,'balanced':1,'kg_one_step':3,'kg_two_stage_adaptive':4,'kg_two_stage_uniform':5}
SHA={'historical':'0b58b7b6ff7489aec169a36c88a166fdb75b88e5089f14b1a610721581bb314d','fresh':'5c81f50af9fad98596f0eac17ec3e9afc7848661acf476740af48663119606a3','cmms':'882c7d512a957b1ddb40dec4d4fc6d9b429407a94aa2bb0158b7c3003104ea7e'}

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(name,p,reconstructed=False):
    p=Path(p); digest=sha(p)
    if name=='cmms':
        ms,hs,gs,b,base=CMMS_METHODS,CMMS_H,CMMS_G,B_C,BASE_C; cols=('method','cluster','pattern','loss')
    else:
        ms,hs,gs,b,base=PRED_METHODS,PRED_H,PRED_G,B_P,BASE_P;cols=('method','world','graph','mae')
    if not reconstructed and digest!=SHA[name]: raise ValueError(f'{name} input SHA mismatch: {digest}; use original frozen matrix')
    with p.open(newline='') as f: rows=list(csv.DictReader(f))
    d={tuple(r[c] for c in cols[:3]):float(r[cols[3]]) for r in rows}
    expected={(m,h,g) for m in ms for h in hs for g in gs}
    assert len(rows)==len(d)==len(expected) and d.keys()==expected
    Y=np.array([[d[m,h,g] for h in hs for g in gs] for m in ms]);assert np.isfinite(Y).all() and (Y>=0).all() and (Y<=1).all()
    return (name,Y,len(hs),len(gs),b,base,ms,digest,reconstructed)

def covariance(H,G,params,structure):
    ta,tw,tg,s,m=params; h=np.repeat(np.arange(H),G); g=np.tile(np.arange(G),H)
    K=ta**2+tw**2*(h[:,None]==h)+tg**2*(g[:,None]==g); C=H*G
    if structure=='exchangeable':
        r=(K.sum()-np.trace(K))/(C*(C-1)); K=(K[0,0]-r)*np.eye(C)+r*np.ones((C,C))
    assert np.allclose(K.sum(0),K.sum(0)[0]); return K,s*s,m,h,g

def picks(scores, allowed, u):
    x=np.where(allowed,scores,-np.inf); mx=x.max(axis=1,keepdims=True)
    assert np.isfinite(mx).all(); ties=allowed & (x>=mx-TOL)
    n=ties.sum(axis=1); kth=np.floor(u*n).astype(int)+1
    return (ties.cumsum(axis=1)>=kth[:,None]).argmax(axis=1)

def kg(mu,gain):
    E,A=mu.shape; oth=np.where(np.eye(A,dtype=bool)[None,:,:],np.inf,mu[:,None,:]).min(2)
    d=abs(mu-oth)[:,:,None]; s=np.sqrt(np.maximum(gain,0)); z=np.divide(d,s,out=np.zeros_like(s),where=s>0)
    return np.where(s>0,np.maximum(0,s*np.exp(-.5*z*z)/np.sqrt(2*np.pi)-d*ndtr(-z)),0)

def replay(arg):
    data,prior,policy,structure=arg
    name,Y,H,G,budgets,base,methods,digest,reconstructed=data
    params=base if prior=='baseline' else GENERIC
    K,s2,m0,h,g=covariance(H,G,params,structure);A,C=Y.shape; E=C*REPS; B=budgets[-1]; starts=np.repeat(np.arange(C),REPS); reps=np.tile(np.arange(REPS),C);ix=np.arange(E)
    draws=np.array([[np.random.default_rng(np.random.SeedSequence([ROOT,int(st),int(r),IDS[policy],sid])).random(B) for sid in (0,33,44)] for st,r in zip(starts,reps)])
    Q=np.broadcast_to(K,(E,A,C,C)).copy(); M=np.full((E,A,C),m0); avail=np.ones((E,A,C),bool)
    count=np.zeros((E,A),int); nh=np.zeros((E,A,H),int); ng=np.zeros((E,A,G),int)
    paths=np.empty((E,B),dtype=np.int16); regrets=np.empty((E,len(budgets))); pcs=np.empty_like(regrets); recs=np.empty_like(regrets,dtype=np.int16)
    truth=Y.mean(axis=1); max_posterior_error=0.; max_finite_error=0.; max_gain_error=0.
    def reveal(a,c,t):
        assert avail[ix,a,c].all(); y=Y[a,c]; mat=Q[ix,a]; col=mat[ix,:,c]; denom=s2+mat[ix,c,c]; delta=y-M[ix,a,c]
        M[ix,a]+=col*(delta/denom)[:,None]; Q[ix,a]=mat-col[:,:,None]*col[:,None,:]/denom[:,None,None]
        avail[ix,a,c]=False; count[ix,a]+=1;nh[ix,a,h[c]]+=1;ng[ix,a,g[c]]+=1;paths[:,t]=a*C+c
    def audit(e):
        nonlocal max_posterior_error,max_finite_error,max_gain_error
        for a in range(A):
            o=np.flatnonzero(~avail[e,a]); u=np.flatnonzero(avail[e,a]); D=K[np.ix_(o,o)]+s2*np.eye(len(o)); cross=K[:,o]
            coef=np.linalg.solve(D,Y[a,o]-m0); md=m0+cross@coef; qd=K-cross@np.linalg.solve(D,cross.T)
            max_posterior_error=max(max_posterior_error,float(np.max(abs(md-M[e,a]))),float(np.max(abs(qd-Q[e,a]))))
            fd=(Y[a,o].sum()+md[u].sum())/C; fm=m0+(1+s2/K.sum(1)[0])*(M[e,a].mean()-m0)
            max_finite_error=max(max_finite_error,abs(fd-fm))
            gd=qd.mean(0)**2/(s2+np.diag(qd)); ga=Q[e,a].mean(0)**2/(s2+np.diag(Q[e,a]))
            max_gain_error=max(max_gain_error,float(np.max(abs(gd-ga))))
    for a in range(A): reveal(np.full(E,a),starts,a)
    bi=0
    for t in range(A,B+1):
        if t in budgets:
            mu=M.mean(2); a=mu.argmin(1); recs[:,bi]=a; regrets[:,bi]=np.maximum(0,truth[a]-truth.min()); pcs[:,bi]=regrets[:,bi]<=TOL
            assert (count.sum(1)==t).all(); assert np.all((~avail).sum((1,2))==t)
            for e in range(0,E,REPS):audit(e)
            bi+=1
        if t==B:break
        if policy=='random': scores=np.zeros((E,A,C))
        elif policy=='balanced':scores=-100*count[:,:,None]-10*nh[:,:,h]-2*ng[:,:,g]
        else:
            mu=M.mean(2);gain=Q.mean(2)**2/(s2+np.diagonal(Q,axis1=2,axis2=3));scores=kg(mu,gain)
        if policy in ('kg_two_stage_adaptive','kg_two_stage_uniform'):
            n=avail.sum(2); arm=np.divide(np.where(avail,scores,0).sum(2),n,out=np.full((E,A),-np.inf),where=n>0)
            a=picks(arm,n>0,draws[:,1,t]); sc=scores[ix,a] if policy.endswith('adaptive') else np.zeros((E,C)); c=picks(sc,avail[ix,a],draws[:,2,t])
        else:
            ac=picks(scores.reshape(E,A*C),avail.reshape(E,A*C),draws[:,0,t]);a,c=ac//C,ac%C
        reveal(a,c,t)
    assert bi==len(budgets) and np.all(np.diff(np.sort(paths,axis=1),axis=1)>0)
    assert max(max_posterior_error,max_finite_error,max_gain_error)<1e-10,(max_posterior_error,max_finite_error,max_gain_error)
    print(name,prior,policy,structure,'mean regret',round(float(regrets.mean()),8),flush=True)
    return dict(name=name,prior=prior,policy=policy,structure=structure,regret=regrets,pcs=pcs,paths=paths,recs=recs,audit=[max_posterior_error,max_finite_error,max_gain_error])

def interval(v,C):
    a=v.mean(1).reshape(C,REPS);rng=np.random.default_rng(20261204); ids=rng.integers(REPS,size=(2000,C,REPS)); boot=a[np.arange(C)[None,:,None],ids].mean((1,2));return [float(v.mean()),*map(float,np.quantile(boot,[.025,.975]))]

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--historical',type=Path);ap.add_argument('--fresh',type=Path,default=P/'fresh.csv');ap.add_argument('--cmms',type=Path,default=P/'cmms_reconstructed.csv');ap.add_argument('--out',type=Path,required=True);ap.add_argument('--workers',type=int,default=4);ap.add_argument('--only',choices=['historical','fresh','cmms']);args=ap.parse_args()
    data=[]
    if args.historical and args.only in (None,'historical'):data.append(load('historical',args.historical))
    if args.only in (None,'fresh'):data.append(load('fresh',args.fresh))
    if args.only in (None,'cmms'):data.append(load('cmms',args.cmms,reconstructed=args.cmms.resolve()==(P/'cmms_reconstructed.csv').resolve()))
    assert data; args.out.mkdir(parents=True,exist_ok=False)
    tasks=[(d,p,k,s) for d in data for p in ('baseline','generic') for k,s in CASES]
    with ProcessPoolExecutor(max_workers=args.workers) as ex: results=list(ex.map(replay,tasks))
    budgets={d[0]:d[4] for d in data}; Cs={d[0]:d[2]*d[3] for d in data}
    R={(r['name'],r['prior'],r['policy'],r['structure']):r for r in results}
    def write(name,rows):
        with (args.out/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    aggregate=[]; curve=[]; contrast=[]; audits=[]
    for key,r in R.items():
        n,p,k,s=key; x=dict(reference=n,prior=p,policy=k,structure=s)
        aggregate.append(dict(**x,mean_regret=float(r['regret'].mean()),mean_pcs=float(r['pcs'].mean())))
        for i,b in enumerate(budgets[n]):curve.append(dict(**x,budget=b,mean_regret=float(r['regret'][:,i].mean()),pcs=float(r['pcs'][:,i].mean())))
        audits.append(dict(**x,posterior=r['audit'][0],finite=r['audit'][1],gain=r['audit'][2],trajectories=len(r['paths']),terminal_decisions=r['regret'].size))
        np.savez_compressed(args.out/('_'.join(key)+'.npz'),regret=r['regret'],pcs=r['pcs'],paths=r['paths'],recommendations=r['recs'])
    for n in Cs:
        def add(label,left,right):
            v=R[(n,*left)]['regret']-R[(n,*right)]['regret'];m,lo,hi=interval(v,Cs[n]);contrast.append(dict(reference=n,contrast=label,mean_difference=m,lo95=lo,hi95=hi))
        for k,s in CASES:add('generic-baseline:'+k+':'+s,('generic',k,s),('baseline',k,s))
        for p in ('baseline','generic'):
            for k in ('kg_one_step','kg_two_stage_adaptive'):add(p+':additive-exchangeable:'+k,(p,k,'additive'),(p,k,'exchangeable'))
        for k in ('random','balanced','kg_two_stage_uniform','kg_one_step'):add('generic:adaptive-'+k,('generic','kg_two_stage_adaptive','additive'),('generic',k,'additive'))
    write('aggregate.csv',aggregate);write('curves.csv',curve);write('contrasts.csv',contrast);write('audit.csv',audits)
    m=dict(root=ROOT,repeats=REPS,protocol_sha256=sha(P/'PROTOCOL.md'),script_sha256=sha(Path(__file__)),references=[dict(name=d[0],source_sha256=d[7],reconstructed=d[8],shape=list(d[1].shape),methods=list(d[6]),mean_losses=d[1].mean(1).tolist(),budgets=list(d[4])) for d in data],versions=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__),results_sha256={f.name:sha(f) for f in args.out.iterdir()})
    (args.out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('PASS',args.out,flush=True)
if __name__=='__main__':main()
