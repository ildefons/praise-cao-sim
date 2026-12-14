import hashlib,json,zipfile,io
from pathlib import Path
import pandas as pd,numpy as np
from scipy.special import ndtr
from functools import lru_cache
O=Path(__file__).parent; D=O.parent
sha=lambda x:hashlib.sha256(x).hexdigest()
def read(z,p):return pd.read_csv(io.BytesIO(z.read(p)),float_precision='round_trip')
def check(z,p,manifest):
 for f,h in manifest['outputs_sha256'].items():assert sha(z.read(p+f))==h,(p,f)

def inputs():
 data={};z=zipfile.ZipFile(D/'planb_b1_.zip');p='planb_b1_nested_budget_2026_11_20_v1/';m=json.loads(z.read(p+'nested_manifest.json'));check(z,p,m)
 h=read(z,p+'nested_action_history.csv');t=read(z,p+'nested_terminal_episodes.csv');assert len(h)==230400 and len(t)==37440
 methods=['M1','M2','M3_FULL343','ORIGINAL_TOP14_B1400','ORIGINAL_TOP1_B1400','FIXED_CV_TOP14','FIXED_CV_TOP1'];cells=[w+'__'+g for w in ['P1','P3','P4'] for g in ['G_PAR','G_PARSEQ','G_SEQ','G_SEQPAR']]
 h['a']=h.method.map({v:i for i,v in enumerate(methods)});h['c']=(h.world+'__'+h.graph).map({v:i for i,v in enumerate(cells)});assert h[['a','c']].notna().all().all();assert (h.groupby(['archive','a','c']).mae.nunique()==1).all();assert not h.duplicated(['archive','policy','start_index','replicate','a','c']).any()
 for name in ['historical','fresh_reference']:
  sub=h[h.archive==name];Y=sub.drop_duplicates(['a','c']).pivot(index='a',columns='c',values='mae').reindex(index=range(7),columns=range(12)).to_numpy();wp2=pd.read_csv(D/'wp2_results'/f'{name}_reconstructed_matrix.csv',index_col=0,float_precision='round_trip');assert list(wp2.index)==methods and list(wp2.columns)==cells and np.allclose(Y,wp2,rtol=0,atol=1e-15)
  paths={(int(st),int(r)):(g.sort_values('step').a.to_numpy()*12+g.sort_values('step').c.to_numpy()) for (st,r),g in sub[sub.policy=='kg_one_step'].groupby(['start_index','replicate'])};data[name]=(Y,methods,cells,3,4,(.12,.07,.045,.055),.17,m['budgets'],paths,t[t.archive==name].copy())
 z=zipfile.ZipFile(D/'wp3a_cmms_complete_results_v1.zip');p='wp3a_cmms_2026_11_27_v1/';rm=json.loads(z.read(p+'reference/manifest.json'));bm=json.loads(z.read(p+'base/manifest.json'));check(z,p+'reference/',rm);check(z,p+'base/',bm);assert bm['reference_sha256']==rm['outputs_sha256']['primary.csv']
 r=read(z,p+'reference/primary.csv');methods=r.sort_values('method_index').method.drop_duplicates().tolist();first=r[r.method_index==0].sort_values('condition_index');cells=(first.cluster+'__'+first.pattern).tolist();Y=r.pivot(index='method_index',columns='condition_index',values='loss').to_numpy();assert Y.shape==(6,20);pz=np.load(io.BytesIO(z.read(p+'base/paths.npz')));paths={(int(m[1]),int(m[2])):a[:m[3]].astype(int) for m,a in zip(pz['meta'],pz['actions']) if m[0]==3};data['CMMS']=(Y,methods,cells,5,4,(.2,.12,.08,.09),.5,bm['budgets'],paths,read(z,p+'base/terminals.csv'))
 return data
class Model:
 def __init__(self,K): self.K=K;self.C=len(K);self.q=np.ones(self.C)/self.C
 @lru_cache(maxsize=None)
 def get(self,mask):
  s=np.flatnonzero([(mask>>i)&1 for i in range(self.C)]);h=np.zeros(self.C)
  if len(s)==self.C:return self.q.copy(),0.,np.zeros(self.C)
  if len(s):
   X=self.K[s,:]; coeff=np.linalg.solve(self.K[np.ix_(s,s)],X); h[s]=coeff@self.q;Q=self.K-X.T@coeff
  else:Q=self.K
  v=max(0.,self.q@Q@self.q);sd=np.zeros(self.C);c=np.setdiff1d(np.arange(self.C),s);sd[c]=np.abs(Q[c]@self.q)/np.sqrt(np.diag(Q)[c]);return h,v,sd
 def moments(self,m,seen,m0):
  r=[self.get(int(x)) for x in m];h=np.array([x[0] for x in r]);v=np.array([x[1] for x in r]);sd=np.array([x[2] for x in r]);return m0+np.sum(h*seen,axis=1),v,sd

def kgscore(mu,sd,obs):
 b=mu.argmin();other=np.full(len(mu),mu[b]);other[b]=np.min(np.delete(mu,b));gap=np.abs(mu-other)[:,None];z=np.divide(gap,sd,out=np.full_like(sd,1000.),where=sd>1e-15);sc=np.maximum(sd*np.exp(-z*z/2)/np.sqrt(2*np.pi)-gap*ndtr(-z),0.);sc[obs]=-np.inf;return sc

def setup(W,G,scales):
 C=W*G;w=np.repeat(np.arange(W),G);g=np.tile(np.arange(G),W);a,b,c,s=np.square(scales);K=a+b*(w[:,None]==w)+c*(g[:,None]==g)+s*np.eye(C);d=K[0,0];rho=(K.sum()/C-d)/(C-1);D=(d-rho)*np.eye(C)+rho*np.ones((C,C));assert np.allclose(K.sum(0),D.sum(0));return Model(K),Model(D),w,g

def audit(data):
 rows=[];stats=[];endpoints=[];models={}
 for name,(Y,methods,cells,W,G,scales,m0,budgets,paths,old) in data.items():
  K,Dm,w,g=setup(W,G,scales);models[name]=(K,Dm,w,g);A,C=Y.shape;truth=Y.mean(1);oldkg=old[old.policy=='kg_one_step'].set_index(['start_index','replicate','budget']);err=0.;sg=0.;n=0;na=0
  assert len(paths)==C*20
  for (start,rep),path in paths.items():
   assert len(path)==max(budgets) and len(set(path))==len(path) and np.array_equal(path[:A],np.arange(A)*C+start)
   masks=np.zeros(A,int);obs=np.zeros_like(Y,bool);seen=np.zeros_like(Y)
   for i,ac in enumerate(path):
    a,c=divmod(ac,C)
    if i>=A:
     mu,_,sd=K.moments(masks,seen,m0);sc=kgscore(mu,sd,obs);gap=sc.max()-sc[a,c];sg=max(sg,gap);assert gap<2e-12,(name,start,rep,i,gap);na+=1
    obs[a,c]=True;seen[a,c]=Y[a,c]-m0;masks[a]|=1<<c
    if i+1 in budgets:
     mu,_,_=K.moments(masks,seen,m0);r=mu.argmin();row=oldkg.loc[start,rep,i+1];assert methods[r]==row.recommended,(name,start,rep,i,methods[r],row.recommended);e=abs(truth[r]-truth.min()-row.simple_regret);err=max(err,e);assert e<1e-12;n+=1
  rows.append(dict(archive=name,methods=A,conditions=C,trajectories=len(paths),terminal_checks=n,acquisition_checks=na,max_regret_error=err,max_kg_score_gap=sg));print('AUDIT PASS',rows[-1],flush=True)
  pd.DataFrame(Y,index=methods,columns=cells).to_csv(O/f'{name}_matrix.csv')
  # Orthogonal two-factor decomposition of within-method deviations, both absolute and contrast space.
  Z=Y-Y.mean(1,keepdims=True);shared=Z.mean(0);diff=Z-shared;tot=np.sum(Z**2);ds=np.sum(diff**2)
  def parts(X):
   X=X.reshape(-1,W,G);return (G*np.sum(X.mean(2)**2),W*np.sum(X.mean(1)**2))
  aw,ag=parts(Z);dw,dg=parts(diff);sw,sg2=parts(shared[None,:]);rank=np.argsort(truth);i,j=rank[:2];pair=Z[i]-Z[j];pw,pg=parts(pair[None,:]);ps=np.sum(pair**2)
  stats.append(dict(archive=name,absolute_additive=(aw+ag)/tot,shared_share=A*np.sum(shared**2)/tot,differential_additive=(dw+dg)/ds,differential_world=dw/ds,differential_graph=dg/ds,best_method=methods[i],second_method=methods[j],gap=truth[j]-truth[i],best_pair_additive=(pw+pg)/ps,best_pair_world=pw/ps,best_pair_graph=pg/ps,best_pair_centered_sd=np.sqrt(ps/C),gap_over_pair_sd=(truth[j]-truth[i])/np.sqrt(ps/C)))
  endpoints.append(old.assign(archive=name).groupby(['archive','policy'])[['simple_regret','correct']].mean().reset_index())
 pd.DataFrame(rows).to_csv(O/'audit.csv',index=False);pd.DataFrame(stats).to_csv(O/'mechanisms.csv',index=False);pd.concat(endpoints).to_csv(O/'archived_aggregate.csv',index=False);return models
if __name__=='__main__':audit(inputs())
