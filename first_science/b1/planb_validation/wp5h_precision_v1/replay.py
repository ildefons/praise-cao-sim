#!/usr/bin/env python3
"""WP5h: fixed 200-repeat precision replay. See PROTOCOL.md."""
import argparse,csv,hashlib,importlib.util,json,math,os,platform,tempfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import scipy
from scipy.stats import t as student
P=Path(__file__).resolve().parent
OLD=P.parent/'wp5f_range_prior_v1'
spec=importlib.util.spec_from_file_location('wp5f_precision_engine',OLD/'replay.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
EXPECTED_BLOB='29aceae5e1949ae0b8029d1a166e0a4db5286034'
ROOTS=tuple(range(2026120300,2026120310)); R=20; N=len(ROOTS)*R
J='kg_one_step'; A='kg_two_stage_adaptive'; U='kg_two_stage_uniform'
B='additive';D='exchangeable';I='independent';C='cell_specific'
CASES=tuple((p,k,s) for p in ('baseline','generic') for k,s in old.CASES)+tuple(('baseline',k,s) for k in (J,A) for s in (I,C))
ORIGINAL_COV=old.covariance
ORIGINAL_ROOT=old.ROOT

def verify_engine():
    raw=(OLD/'replay.py').read_bytes();blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    assert blob==EXPECTED_BLOB,('WP5f engine changed',blob)
    assert old.REPS==R and len(CASES)==18 and len(set(CASES))==18

def covariance(H,G,params,structure):
    if structure not in (I,C):return ORIGINAL_COV(H,G,params,structure)
    K,s2,m,h,g=ORIGINAL_COV(H,G,params,B); diag=np.diag(np.diag(K))
    Q=diag if structure==I else .75*K+.25*diag
    assert np.allclose(np.diag(Q),np.diag(K)) and np.allclose(Q.sum(1),Q.sum(1)[0])
    assert np.linalg.eigvalsh(Q+s2*np.eye(H*G)).min()>0
    return Q,s2,m,h,g

def execute(task):
    data,root,p,k,s=task
    old.ROOT=root;old.REPS=R;old.covariance=covariance
    result=old.replay((data,p,k,s));Y=data[1];budgets=data[4];truth=Y.mean(1);m,c=Y.shape;E=c*R
    paths=result['paths'];rec=result['recs'];reg=result['regret'];pcs=result['pcs']
    assert paths.shape==(E,budgets[-1]) and rec.shape==(E,len(budgets))
    assert (paths>=0).all() and (paths<m*c).all() and (rec>=0).all() and (rec<m).all()
    assert np.array_equal(paths[:,:m],np.repeat(np.arange(c),R)[:,None]+c*np.arange(m))
    assert (np.diff(np.sort(paths,axis=1),axis=1)>0).all()
    assert np.array_equal(reg,np.maximum(0,truth[rec]-truth.min())) and np.array_equal(pcs,reg<=old.TOL)
    return (data[0],p,k,s),result

def filekey(key):return '_'.join(key)+'.npz'
def save(path,r):
    np.savez_compressed(path,regret=r['regret'],pcs=r['pcs'],paths=r['paths'],recommendations=r['recs'],audit=np.asarray(r['audit']))
def write(path,rows):
    with path.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def hashes(directory):return {f.name:old.sha(f) for f in sorted(directory.glob('*.npz'))}
def read_verified(directory,keys):
    expected=json.loads((directory/'complete.json').read_text());assert set(expected)=={filekey(k) for k in keys};assert hashes(directory)==expected
    return expected

def contrasts():
    items=[]
    def add(family,label,left,right):items.append((family,label,left,right))
    for p in ('baseline','generic'):
        f='primary' if p=='baseline' else 'range_structure'
        for k in (J,A):add(f,p+':B-D:'+k,(p,k,B),(p,k,D))
        add(f,p+':adaptive-joint',(p,A,B),(p,J,B))
        for k in (J,A):
            for q in ('random','balanced',U):add('allocation',p+':'+k+'-'+q,(p,k,B),(p,q,B))
    for k,s in old.CASES:add('prior','generic-baseline:'+k+':'+s,('generic',k,s),('baseline',k,s))
    for k in (J,A):
        add('covariance_extra','baseline:B-A:'+k,('baseline',k,B),('baseline',k,I))
        add('covariance_extra','baseline:C-B:'+k,('baseline',k,C),('baseline',k,B))
    return items

def summarize_difference(x,y,paired,alpha):
    # x,y: [start, block, repeat], already averaged across nested budgets.
    c=x.shape[0]; n=x.shape[1]*x.shape[2]; x=x.reshape(c,n);y=y.reshape(c,n)
    v=(x-y).var(1,ddof=1)/(c*c*n) if paired else np.r_[x.var(1,ddof=1),y.var(1,ddof=1)]/(c*c*n)
    se=math.sqrt(float(v.sum()));delta=float((x-y).mean());df=float(v.sum()**2/(v@v/(n-1))) if se else float('inf')
    h=float(student.ppf(1-alpha/2,df))*se
    return delta,se,df,delta-h,delta+h

def selftest():
    verify_engine();rng=np.random.default_rng(42)
    for H,G,params,m in ((3,4,old.BASE_P,7),(5,4,old.BASE_C,6)):
        data=('synthetic',rng.uniform(0,1,(m,H*G)),H,G,(m+1,m+4),params,tuple(range(m)),'synthetic',False)
        for s in (B,D,I,C):
            for k in (J,A):execute((data,ROOTS[0],'baseline',k,s))
    x=rng.normal(size=(12,10,20));y=x+.2
    d,se,_,l,u=summarize_difference(x,y,True,.05);assert abs(d+.2)<1e-14 and se<1e-14
    d,se,_,l,u=summarize_difference(x,y,False,.05);assert se>0 and l<d<u
    assert len(contrasts())==29
    print('SELFTEST PASS',flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--selftest',action='store_true');ap.add_argument('--historical',type=Path);ap.add_argument('--fresh',type=Path,default=OLD/'fresh.csv');ap.add_argument('--cmms',type=Path);ap.add_argument('--wp5f',type=Path);ap.add_argument('--out',type=Path);ap.add_argument('--workers',type=int,default=4);args=ap.parse_args()
    verify_engine()
    if args.selftest:selftest();return
    assert all((args.historical,args.cmms,args.wp5f,args.out)) and args.workers>0
    data=[old.load('historical',args.historical),old.load('fresh',args.fresh),old.load('cmms',args.cmms)]
    keys=[(d[0],*case) for d in data for case in CASES]; m5=json.loads((args.wp5f/'manifest.json').read_text())
    assert m5['script_sha256']==old.sha(OLD/'replay.py') and m5['root']==ORIGINAL_ROOT and m5['repeats']==R
    refs={r['name']:r for r in m5['references']}
    for d in data:
        assert refs[d[0]]['source_sha256']==d[7] and not refs[d[0]]['reconstructed'] and refs[d[0]]['budgets']==list(d[4])
    plan=dict(script_sha256=old.sha(__file__),protocol_sha256=old.sha(P/'PROTOCOL.md'),engine_sha256=old.sha(OLD/'replay.py'),wp5f_manifest_sha256=old.sha(args.wp5f/'manifest.json'),roots=list(ROOTS),reps_per_block=R,refs=[refs[d[0]] for d in data],cases=[list(c) for c in CASES],versions=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__))
    out=args.out;out.mkdir(parents=True,exist_ok=True);pfile=out/'plan.json'
    if pfile.exists():assert json.loads(pfile.read_text())==plan,'Resume plan differs; choose a fresh output directory'
    else:
        assert not any(out.iterdir()),'Output must be empty or a matching WP5h run';pfile.write_text(json.dumps(plan,indent=2)+'\n')
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        # Check all overlapping original-prior joint/adaptive B,D trajectories against WP5f.
        regression=[(d,ORIGINAL_ROOT,'baseline',k,s) for d in data for k in (J,A) for s in (B,D)]
        for key,r in ex.map(execute,regression):
            f=args.wp5f/filekey(key);assert old.sha(f)==m5['results_sha256'][f.name]
            with np.load(f) as z:
                for a,b in [('paths','paths'),('recommendations','recs'),('regret','regret'),('pcs','pcs')]:assert np.array_equal(z[a],r[b]),('WP5f regression failed',key,a)
        print('WP5f exact regression PASS: 12 configurations',flush=True)
        for i,root in enumerate(ROOTS):
            final=out/f'block{i:02d}'
            if final.exists():read_verified(final,keys);print('Verified existing',final.name,flush=True);continue
            tmp=Path(tempfile.mkdtemp(prefix=f'.block{i:02d}-',dir=out));tasks=[(d,root,*case) for d in data for case in CASES]
            for key,r in ex.map(execute,tasks):save(tmp/filekey(key),r)
            for d in data:
                for k in ('random','balanced'):
                    with np.load(tmp/filekey((d[0],'baseline',k,B))) as b,np.load(tmp/filekey((d[0],'generic',k,B))) as g:assert np.array_equal(b['paths'],g['paths'])
            (tmp/'complete.json').write_text(json.dumps(hashes(tmp),indent=2)+'\n');read_verified(tmp,keys);tmp.rename(final);print('COMPLETE',final.name,flush=True)
    agg=[];curve=[];blocks=[];audit=[];diff=[];blockdiff=[];allcontrasts=contrasts();families={f:3*sum(x[0]==f for x in allcontrasts) for f,_,_,_ in allcontrasts}
    for d in data:
        n,Y,H,G,budgets,*_=d;c=H*G;Rdata={}
        for case in CASES:
            p,k,s=case;key=(n,*case);rr=[];pp=[];aa=[]
            for i,root in enumerate(ROOTS):
                with np.load(out/f'block{i:02d}'/filekey(key)) as z:
                    rr.append(z['regret'].reshape(c,R,-1));pp.append(z['pcs'].reshape(c,R,-1));aa.append(z['audit'])
                blocks.append(dict(reference=n,prior=p,policy=k,structure=s,block=i,root=root,mean_regret=float(rr[-1].mean()),mean_pcs=float(pp[-1].mean())))
            r=np.stack(rr,axis=1);pcs=np.stack(pp,axis=1);x=r.mean(-1);Rdata[case]=x
            delta,se,df,lo,hi=summarize_difference(x,np.zeros_like(x),True,.05)
            agg.append(dict(reference=n,prior=p,policy=k,structure=s,mean_regret=delta,se=se,lo95=lo,hi95=hi,mean_pcs=float(pcs.mean()),block_se=float(x.mean((0,2)).std(ddof=1)/math.sqrt(len(ROOTS)))))
            for j,b in enumerate(budgets):curve.append(dict(reference=n,prior=p,policy=k,structure=s,budget=b,mean_regret=float(r[:,:,:,j].mean()),pcs=float(pcs[:,:,:,j].mean())))
            a=np.max(aa,axis=0);audit.append(dict(reference=n,prior=p,policy=k,structure=s,trajectories=c*N,terminals=c*N*len(budgets),max_posterior_error=a[0],max_finite_error=a[1],max_gain_error=a[2]))
        for family,label,left,right in allcontrasts:
            x,y=Rdata[left],Rdata[right];paired=left[1]==right[1];delta,se,df,lo,hi=summarize_difference(x,y,paired,.05);_,_,_,la,ha=summarize_difference(x,y,paired,.05/families[family]);bd=(x-y).mean((0,2));bs=float(bd.std(ddof=1)/math.sqrt(len(ROOTS)))
            diff.append(dict(reference=n,family=family,contrast=label,paired=paired,mean_difference=delta,se=se,df=df,lo95=lo,hi95=hi,lo_adjusted=la,hi_adjusted=ha,family_size=families[family],block_se=bs,block_se_ratio=bs/se if se else '',relative_difference=delta/float(y.mean()) if y.mean() else ''))
            for i,v in enumerate(bd):blockdiff.append(dict(reference=n,family=family,contrast=label,block=i,root=ROOTS[i],mean_difference=float(v)))
    for name,rows in [('aggregate',agg),('curves',curve),('block_means',blocks),('contrasts',diff),('block_contrasts',blockdiff),('audit',audit)]:write(out/(name+'.csv'),rows)
    manifest=dict(plan=plan,block_hashes={f'block{i:02d}':read_verified(out/f'block{i:02d}',keys) for i in range(len(ROOTS))},summary_hashes={f.name:old.sha(f) for f in out.glob('*.csv')},regression='12 original-prior WP5f configurations exact',trajectories=sum(a['trajectories'] for a in audit),terminals=sum(a['terminals'] for a in audit))
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('PASS',manifest['trajectories'],manifest['terminals'],flush=True)
    for row in diff:
        if row['family']=='primary':print(row,flush=True)
if __name__=='__main__':main()
