#!/usr/bin/env python3
"""Independent endpoint and sampled action checks on the archived WP5f paths.
Recompute from observed subset only via direct Gaussian solve, not sequential updates.
"""
import argparse,json,math
from functools import lru_cache
from pathlib import Path
import numpy as np
from scipy.special import ndtr
from replay import load,covariance,GENERIC,SHA,TOL,REPS,P,ROOT,IDS,sha

def main():
    p=argparse.ArgumentParser();p.add_argument('results',type=Path);p.add_argument('--historical',type=Path);p.add_argument('--fresh',type=Path,default=P/'fresh.csv');p.add_argument('--cmms',type=Path,default=P/'cmms_reconstructed.csv');args=p.parse_args()
    root=args.results;m=json.loads((root/'manifest.json').read_text()); assert all(sha(root/f)==s for f,s in m['results_sha256'].items()); checks=[]
    for r in m['references']:
        name=r['name']; data=load(name,getattr(args,name),reconstructed=r['reconstructed']); assert data[7]==r['source_sha256']; _,Y,H,G,B,base,methods,_,_=data; A,C=Y.shape; E=C*REPS; truth=Y.mean(1)
        starts=np.repeat(np.arange(C),REPS)
        for prior in ('baseline','generic'):
            params=base if prior=='baseline' else GENERIC
            for structure in ('additive','exchangeable'):
                K,s2,m0,h,g=covariance(H,G,params,structure)
                @lru_cache(maxsize=131072)
                def direct(mask):
                    o=np.array([i for i in range(C) if mask&(1<<i)],int);u=np.array([i for i in range(C) if not mask&(1<<i)],int)
                    D=K[np.ix_(o,o)]+s2*np.eye(len(o));cross=K[:,o]
                    W=np.linalg.solve(D,cross.T).T;Q=K-W@cross.T;return o,W.mean(0),(1+W[u].sum(0))/C,Q.mean(0)**2/(s2+np.diag(Q))
                for f in sorted(root.glob(f'{name}_{prior}_*_{structure}.npz')):
                    policy=f.name[len(f'{name}_{prior}_'):-len(f'_{structure}.npz')];z=np.load(f);paths=z['paths'];regs=z['regret'];recs=z['recommendations'];pcs=z['pcs']; assert paths.shape==(E,B[-1]);assert np.array_equal(paths[:,:A],np.arange(A)[None,:]*C+starts[:,None]);assert np.all(np.diff(np.sort(paths,axis=1),axis=1)>0)
                    if policy in ('random','balanced') and prior=='generic':assert np.array_equal(paths,np.load(root/f'{name}_baseline_{policy}_{structure}.npz')['paths'])
                    err=0.;rank_ties=0;bad=0;actionchecks=0
                    for e in range(E):
                        masks=[0]*A; bi=0;mu=np.full(A,m0);finite=mu.copy();gains=np.zeros((A,C));avail=np.ones((A,C),bool)
                        # Recompute direct posterior only when an arm changes; all paths checked at every checkpoint.
                        for t,ac in enumerate(paths[e],1):
                            a,c=divmod(int(ac),C)
                            if t>A and e%REPS==0:
                                # One complete independent feasibility/score audit per start (not all episodes).
                                if policy=='random':assert avail[a,c]
                                elif policy=='balanced':
                                    n=(~avail).sum(1);nh=np.array([[(~avail[j,h==k]).sum() for k in range(H)] for j in range(A)]);ng=np.array([[(~avail[j,g==k]).sum() for k in range(G)] for j in range(A)]);s=-100*n[:,None]-10*nh[:,h]-2*ng[:,g];assert s[a,c]>=np.where(avail,s,-np.inf).max()-TOL
                                else:
                                    other=np.array([np.delete(mu,j).min() for j in range(A)]);d=abs(mu-other)[:,None];sd=np.sqrt(np.maximum(gains,0));zz=np.divide(d,sd,out=np.zeros_like(sd),where=sd>0);s=np.where(sd>0,np.maximum(0,sd*np.exp(-zz**2/2)/np.sqrt(2*np.pi)-d*ndtr(-zz)),0)
                                    if policy=='kg_one_step':assert s[a,c]>=np.where(avail,s,-np.inf).max()-TOL-1e-14
                                    else:
                                        nn=avail.sum(1);arm=np.divide(np.where(avail,s,0).sum(1),nn,out=np.full(A,-np.inf),where=nn>0);assert arm[a]>=arm.max()-TOL-1e-14
                                        if policy.endswith('adaptive'):assert s[a,c]>=np.where(avail[a],s[a],-np.inf).max()-TOL-1e-14
                                actionchecks+=1
                            assert avail[a,c];avail[a,c]=False;masks[a]|=1<<c;o,w,wf,gg=direct(masks[a]);v=Y[a,o]-m0;mu[a]=m0+w@v;finite[a]=m0+wf@v;gains[a]=gg
                            if t in B:
                                chosen=int(recs[e,bi]);assert mu[chosen]<=mu.min()+1e-12 and finite[chosen]<=finite.min()+1e-12
                                if chosen!=mu.argmin():rank_ties+=1
                                gap=max(0.,truth[chosen]-truth.min());err=max(err,abs(gap-regs[e,bi]));assert pcs[e,bi]==int(gap<=TOL);bi+=1
                        assert bi==len(B)
                    assert err<1e-14
                    checks.append(dict(reference=name,prior=prior,policy=policy,structure=structure,terminal_checks=int(regs.size),sampled_acquisition_score_checks=actionchecks,max_regret_error=err,near_tie_argmin_differences=rank_ties))
                    print(name,prior,policy,structure,'PASS',regs.size,actionchecks,flush=True)
    result=dict(status='PASS',checks=checks,total_terminal_checks=sum(x['terminal_checks'] for x in checks),sampled_acquisition_score_checks=sum(x['sampled_acquisition_score_checks'] for x in checks),max_regret_error=max(x['max_regret_error'] for x in checks),near_tie_argmin_differences=sum(x['near_tie_argmin_differences'] for x in checks),scope='All terminal decisions; acquisition argmax/feasibility checks for first repetition in each starting condition; exact stream choices not independently reproduced.')
    out=root/'independent_audit.json';out.write_text(json.dumps(result,indent=2)+'\n');print(result['total_terminal_checks'],result['sampled_acquisition_score_checks'],result['max_regret_error'],result['near_tie_argmin_differences'],flush=True)
if __name__=='__main__':main()
