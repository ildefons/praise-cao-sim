import sys,numpy as np,pandas as pd
from scipy.stats import t
from audit import inputs,setup,kgscore,O
from ttts import choose_action
names=['historical','fresh_reference','CMMS']
def run(name):
 Y,methods,cells,W,G,scales,m0,budgets,_,old=inputs()[name];K,D,w,g=setup(W,G,scales);A,C=Y.shape;truth=Y.mean(1);coverage={};rows=[];paths={}
 def cs(mask):
  if mask not in coverage:
   s=np.array([(mask>>i)&1 for i in range(C)],bool);n=s.sum();coverage[mask]=np.sum((np.bincount(w[s],minlength=W)/n-1/W)**2)+np.sum((np.bincount(g[s],minlength=G)/n-1/G)**2)
  return coverage[mask]
 for pi,p in enumerate(['ttts','kg_balance']):
  allpaths=[]
  for start in range(C):
   for rep in range(20):
    rng=np.random.default_rng(np.random.SeedSequence([2026112705,names.index(name),start,rep,pi]));model=K if pi==0 else D;obs=np.zeros_like(Y,bool);obs[:,start]=True;seen=np.zeros_like(Y);seen[:,start]=Y[:,start]-m0;masks=np.full(A,1<<start,dtype=int);path=list(np.arange(A)*C+start)
    for B in range(A,max(budgets)+1):
     mu,v,sd=model.moments(masks,seen,m0)
     if B in budgets:
      r=mu.argmin();rows.append(dict(archive=name,policy=p,start_index=start,replicate=rep,budget=B,recommended=methods[r],simple_regret=truth[r]-truth.min(),correct=int(r==truth.argmin()),mse=np.mean((mu-truth)**2)))
     if B==max(budgets):break
     if pi==0:a,c=choose_action(mu,v,sd**2,obs,rng)
     else:
      sc=kgscore(mu,sd,obs);a,_=divmod(int(rng.choice(np.flatnonzero(sc.ravel()>=sc.max()-1e-12))),C);cc=np.flatnonzero(~obs[a]);ss=np.array([cs(int(masks[a])|(1<<int(c))) for c in cc]);c=int(rng.choice(cc[ss<=ss.min()+1e-12]))
     assert not obs[a,c];obs[a,c]=True;seen[a,c]=Y[a,c]-m0;masks[a]|=1<<c;path.append(a*C+c)
    assert len(path)==len(set(path))==max(budgets);allpaths.append(path)
  paths[p]=np.array(allpaths,dtype=np.int16);print('REPLAY PASS',name,p,len(allpaths),flush=True)
 new=pd.DataFrame(rows);new.to_csv(O/f'{name}_terminals.csv',index=False);np.savez_compressed(O/f'{name}_paths.npz',**paths)
 # independent direct conditional-mean reconstruction from each prefix; no policy reruns
 checks=0;err=0
 for p,pp in paths.items():
  model=K if p=='ttts' else D;ref=new[new.policy==p].set_index(['start_index','replicate','budget'])
  for n,path in enumerate(pp):
   start,rep=divmod(n,20)
   for B in budgets:
    a,c=np.divmod(path[:B],C);mu=[]
    for k in range(A):
     s=c[a==k]; weights=np.linalg.solve(model.K[np.ix_(s,s)],(model.K@model.q)[s]);mu.append(m0+weights@(Y[k,s]-m0))
    r=np.argmin(mu);row=ref.loc[start,rep,B];assert methods[r]==row.recommended;err=max(err,abs(truth[r]-truth.min()-row.simple_regret));checks+=1
 assert err<1e-12;print('ENDPOINT AUDIT PASS',name,checks,err,flush=True)
 z=pd.concat([old.assign(archive=name)[['archive','policy','start_index','replicate','budget','simple_regret','correct']],new],ignore_index=True);z.groupby(['archive','policy','budget'])[['simple_regret','correct']].mean().reset_index().to_csv(O/f'{name}_budgets.csv',index=False);z.groupby(['archive','policy'])[['simple_regret','correct']].mean().reset_index().to_csv(O/f'{name}_aggregate.csv',index=False)
 out=[]
 for p in paths:
  x=z[z.policy==p].groupby(['start_index','replicate']).simple_regret.mean().unstack().to_numpy();y=z[z.policy=='kg_one_step'].groupby(['start_index','replicate']).simple_regret.mean().unstack().to_numpy();assert x.shape==y.shape==(C,20);R=20;v=np.r_[x.var(1,ddof=1),y.var(1,ddof=1)]/(R*C*C);se=np.sqrt(v.sum());df=v.sum()**2/np.sum(v*v/(R-1));m=x.mean()-y.mean();h=t.ppf(1-.05/12,df)*se;h0=t.ppf(.975,df)*se;out.append(dict(archive=name,policy=p,difference=m,lower=m-h,upper=m+h,nominal_lower=m-h0,nominal_upper=m+h0,df=df))
 pd.DataFrame(out).to_csv(O/f'{name}_contrasts.csv',index=False);print('PASS',name,flush=True)
if __name__=='__main__':run(sys.argv[1])
