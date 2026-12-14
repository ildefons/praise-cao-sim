"""Read-only retrospective analysis of frozen terminal decisions and reference losses."""
from pathlib import Path
import zipfile,io,hashlib
import numpy as np,pandas as pd
D=Path(__file__).resolve().parent.parent; O=Path(__file__).resolve().parent
P=D/'WP5b_application_v1'; A=D/'WP5b_evidence_audit_v1'
read=lambda z,p:pd.read_csv(io.BytesIO(z.read(p)),float_precision='round_trip')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
z=zipfile.ZipFile(D/'planb_b1_.zip'); old=read(z,'planb_b1_nested_budget_2026_11_20_v1/nested_terminal_episodes.csv')
z=zipfile.ZipFile(D/'wp3a_cmms_complete_results_v1.zip'); cp='wp3a_cmms_2026_11_27_v1/'; cm=read(z,cp+'base/terminals.csv');ref=read(z,cp+'reference/primary.csv')
allloo=[];summ=[];budget=[];weightsall=[];bootout=[];bootdiff=[];bootmethods=[];gaprows=[]
for name in ['historical','fresh_reference','CMMS']:
 Y=pd.read_csv(A/f'{name}_matrix.csv',index_col=0,float_precision='round_trip'); methods=list(Y.index); C=Y.shape[1];m=Y.values.mean(1);w=m.argmin();second=np.argsort(m)[1];gap=m[second]-m[w]
 orig=cm if name=='CMMS' else old[old.archive==name]; new=pd.read_csv(P/f'{name}_terminals.csv',float_precision='round_trip'); t=pd.concat([orig,new],ignore_index=True); ix=t.recommended.map({x:i for i,x in enumerate(methods)});assert ix.notna().all();assert np.max(np.abs(m[ix]-m.min()-t.simple_regret))<1e-12
 weights=t.groupby(['policy','recommended']).size().unstack(fill_value=0).reindex(columns=methods,fill_value=0); weights=weights.div(weights.sum(1),axis=0);weightsall.append(weights.assign(archive=name).reset_index().melt(id_vars=['archive','policy'],var_name='method',value_name='fraction'))
 origR=weights.values@(m-m.min()); kg=weights.index.get_loc('kg_one_step');
 for i,c in enumerate(Y.columns):
  mu=np.delete(Y.values,i,axis=1).mean(1);R=weights.values@(mu-mu.min());win=methods[mu.argmin()];
  for j,p in enumerate(weights.index):allloo.append(dict(archive=name,omitted=c,winner=win,original_winner=methods[w],policy=p,regret=R[j],contrast_vs_KG=R[j]-R[kg],original_contrast=origR[j]-origR[kg]))
 for j,p in enumerate(weights.index):
  sub=[r for r in allloo if r['archive']==name and r['policy']==p]; vals=np.array([r['contrast_vs_KG'] for r in sub]);origcontrast=origR[j]-origR[kg]
  summ.append(dict(archive=name,policy=p,original_contrast=origcontrast,min_omission_contrast=vals.min(),max_omission_contrast=vals.max(),sign_reversals=int(np.sum(vals*origcontrast< -1e-20)),winner_changes=sum(r['winner']!=methods[w] for r in sub),conditions=C))
 # descriptive thresholds on archived checkpoints, require all later mean regrets <= target
 for p,g in t.groupby('policy'):
  g=g.groupby('budget').simple_regret.mean().sort_index(); vals=g.values; grid=g.index.to_numpy();
  for tol in [.001,.002,.005]:
   ok=np.flatnonzero(np.maximum.accumulate(vals[::-1])[::-1]<=tol); b=int(grid[ok[0]]) if len(ok) else None
   budget.append(dict(archive=name,policy=p,tolerance=tol,sustained_budget=b,final_mean_regret=vals[-1]))
 gaprows.append(dict(archive=name,best=methods[w],runner_up=methods[second],gap=gap,relative_gap=gap/m[w],winner_changes=sum(np.argmin(np.delete(Y.values,i,axis=1).mean(1))!=w for i in range(C)),conditions=C))
 if name=='CMMS':
  raw=zipfile.ZipFile(D/'cmms-benchmark-7D80(1).zip'); r=read(raw,'paper_data/all_clusters_merged.csv');mp=dict(zip(['NoOp','LL','Heuristic','Myopic','DQN','AIF-Hier'],['noop','least_loaded','heuristic','myopic','dqn','aif_hier_v2']));rng=np.random.default_rng(20261129);N=20000;yboot=np.empty((N,len(methods),C));n=0
  for x in ref.itertuples():
   rr=r[(r.cluster==x.cluster)&(r.controller==mp[x.method])];rr=rr[rr.scenario.str.replace('scenario_','',regex=False).str.replace('_heavy','',regex=False)==x.pattern];vals=1-rr.slo_satisfaction_rate.to_numpy();assert len(vals)==x.n_runs and abs(vals.mean()-x.loss)<1e-12 and abs(x.loss-Y.iloc[x.method_index,x.condition_index])<1e-12;n+=len(vals);yboot[:,x.method_index,x.condition_index]=rng.choice(vals,(N,len(vals)),replace=True).mean(1)
  assert n==376;mb=yboot.mean(2); rr=(mb-mb.min(1,keepdims=True))@weights.values.T; gg=mb[:,second]-mb[:,w];print('CMMS gap',gap,np.quantile(gg,[.025,.975]),'winner fraction',np.mean(mb.argmin(1)==w))
  for j,p in enumerate(weights.index):
   a=rr[:,j];d=a-rr[:,kg];bootout.append(dict(policy=p,original=origR[j],bootstrap_mean=a.mean(),lower=np.quantile(a,.025),upper=np.quantile(a,.975)));bootdiff.append(dict(policy=p,original=origR[j]-origR[kg],bootstrap_mean=d.mean(),lower=np.quantile(d,.025),upper=np.quantile(d,.975),fraction_positive=np.mean(d>0)))
  for j,a in enumerate(methods):bootmethods.append(dict(method=a,original=m[j],bootstrap_se=mb[:,j].std(ddof=1),lower=np.quantile(mb[:,j],.025),upper=np.quantile(mb[:,j],.975),best_fraction=np.mean(mb.argmin(1)==j)))
  pd.DataFrame([dict(best=methods[w],runner_up=methods[second],observed_gap=gap,lower=np.quantile(gg,.025),upper=np.quantile(gg,.975),best_fraction=np.mean(mb.argmin(1)==w),resamples=N)]).to_csv(O/'CMMS_gap_bootstrap.csv',index=False)
for name,rows in [('condition_omissions',allloo),('omission_summary',summ),('budget_thresholds',budget),('method_gaps',gaprows),('CMMS_reference_rescore',bootout),('CMMS_reference_contrasts',bootdiff),('CMMS_reference_methods',bootmethods)]:pd.DataFrame(rows).to_csv(O/(name+'.csv'),index=False)
pd.concat(weightsall).to_csv(O/'recommendation_weights.csv',index=False)
files=[D/'planb_b1_.zip',D/'wp3a_cmms_complete_results_v1.zip',D/'cmms-benchmark-7D80(1).zip']+list(A.glob('*_matrix.csv'))+list(P.glob('*_terminals.csv'));(O/'input_hashes.txt').write_text('\n'.join(f'{sha(p)}  {p.relative_to(D)}' for p in files)+'\n')
print('PASS: all original regret rows verified; fixed-decision diagnostics complete')
# Conditional policy-randomization sensitivity of descriptive budget crossings.
# Retain fixed start strata and resample entire nested trajectories, not checkpoints.
rng=np.random.default_rng(20261130);N=5000;bt=[];bc=[]
for name in ['historical','fresh_reference','CMMS']:
 orig=cm if name=='CMMS' else old[old.archive==name];new=pd.read_csv(P/f'{name}_terminals.csv');t=pd.concat([orig,new],ignore_index=True);results={}
 for p in ['random','balanced','informed','kg_one_step','kg_balance','ttts']:
  g=t[t.policy==p].pivot(index=['start_index','replicate'],columns='budget',values='simple_regret').sort_index();grid=g.columns.to_numpy();arr=g.to_numpy().reshape(-1,20,len(grid));assert np.isfinite(arr).all();assert len(g)==arr.shape[0]*20
  b=[]
  for start in range(0,N,250):
   idx=rng.integers(0,20,size=(min(250,N-start),arr.shape[0],20));curve=arr[np.arange(arr.shape[0])[None,:,None],idx,:].mean((1,2));ok=np.maximum.accumulate(curve[:,::-1],axis=1)[:,::-1]<=.002;cross=np.where(ok.any(1),grid[ok.argmax(1)],np.inf);b.extend(cross)
  b=np.array(b);results[p]=b;lo,hi=np.quantile(b,[.025,.975],method='inverted_cdf');bt.append(dict(archive=name,policy=p,threshold=.002,bootstrap_reps=N,lower=lo,upper=hi,nonattainment_fraction=np.mean(~np.isfinite(b))))
 for p in ['kg_balance','ttts','balanced']:
  a,b=results[p],results['kg_one_step'];good=np.isfinite(a)&np.isfinite(b);v=a[good]-b[good];lo,hi=np.quantile(v,[.025,.975],method='inverted_cdf');bc.append(dict(archive=name,contrast=p+' minus kg_one_step',lower=lo,upper=hi,both_attained_fraction=good.mean()))
pd.DataFrame(bt).to_csv(O/'budget_crossing_bootstrap.csv',index=False);pd.DataFrame(bc).to_csv(O/'budget_crossing_contrasts.csv',index=False)
