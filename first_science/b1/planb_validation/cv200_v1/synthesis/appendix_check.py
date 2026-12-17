"""Numerical cross-checks for selected v0.314 appendix examples, no acquisition replay."""
from itertools import combinations
from pathlib import Path
import sys
import numpy as np
from scipy.special import ndtr
from scipy.integrate import quad
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P))
import verify_p2_freeze as v

def cov(H,G,param):
    a,b,g,s,_=param
    w,h=np.divmod(np.arange(H*G),G)
    F=b*b*np.equal.outer(w,w)+g*g*np.equal.outer(h,h)
    T=a*a+F+s*s*np.eye(H*G)
    off=(T.sum()-T.trace())/(H*G*(H*G-1))
    D=off+(T[0,0]-off)*np.eye(H*G)
    return w,h,T,D,F

for H,G,param in [(5,4,v.h.old.BASE_C),(3,4,v.h.old.BASE_P)]:
    w,h,T,D,F=cov(H,G,param)
    a,b,g,s,mu=param
    for use1,use2 in ((0,0),(1,0),(0,1),(1,1)):
        f=b*b*use1*np.equal.outer(w,w)+g*g*use2*np.equal.outer(h,h)
        rem=T-f
        intercept=(rem.sum()-rem.trace())/(len(T)*(len(T)-1))
        print("E.3",H,G,np.round(np.array([intercept,b*b*use1,g*g*use2,rem[0,0]-intercept])*1000,3))

def weights(M,obs):
    x=np.zeros(len(M))
    x[obs]=np.linalg.solve(M[np.ix_(obs,obs)],M[obs].mean(1))
    return x

q=np.ones(12)/12
center=np.eye(12)-1/12
V=T-center@F@center
zeta=quad(lambda x:7*x*ndtr(x)**6*np.exp(-x*x/2)/np.sqrt(2*np.pi),-10,10)[0]
for k in (4,6):
    risks=[]
    balanced=[]
    for cells in combinations(range(12),k):
        obs=list(cells)
        errors=[weights(M,obs)-q for M in (D,T)]
        pair=[1000*e@T@e for e in errors]
        risks.append(pair)
        if np.ptp(np.bincount(w[obs],minlength=3))<=1 and np.ptp(np.bincount(h[obs],minlength=4))<=1:
            balanced.append(obs)
    print("A.1",k,len(risks),len(balanced),np.mean(risks,0),np.min(risks,0))
    if k==6:
        print(np.unique([round(1000*(weights(T,o)-q)@T@(weights(T,o)-q),6) for o in balanced],return_counts=True))
    else:
        for B in (V,T):
            def regret(M,obs):
                t=weights(M,obs)
                return 1000*zeta*(np.sqrt(q@B@q)-t@B@q/np.sqrt(t@B@t))
            print("A.4",[np.mean([regret(M,o) for o in balanced]) for M in (D,T,B)])
A=T[0,0]*np.eye(12)
models=[A,T,.75*T+.25*A,D]
for n,path in (("historical",None),("fresh",v.BASE/"results/b0001_original_policies_v1/01_baseline/seven_method_matrix.csv")):
    y=v.read_reference(n,path)[0][1]
    result=[]
    for k in range(1,12):
        vals=[]
        for cells in combinations(range(12),k):
            o=list(cells)
            u=sorted(set(range(12))-set(o))
            values=[]
            for M in models:
                coeff=np.linalg.solve(M[np.ix_(o,o)],M[np.ix_(o,u)])
                pred=mu+(y[:,o]-mu)@coeff
                est=y[:,o].sum(1)+pred.sum(1)
                if n=="fresh" and k==11:
                    assert est.argmin() in y.mean(1).argsort()[:2]
                values.append([np.mean(abs(pred-y[:,u])),float(est.argmin()==y.mean(1).argmin()),y.mean(1)[est.argmin()]-y.mean(1).min()])
            vals.append(values)
        result.append(np.mean(vals,0))
    r=np.array(result)
    print("E.1",n,r[:,:,0].mean(0),r[-1,:,1],sum(r[:,1,0]<r[:,3,0]))
    print("11 common conditions, columns = MAE, PCS, regret. Rows A, B, C, D",r[-1])
o=[0,1,4]
x=weights(T,o)[o]
print("Three-cell relative weights",x/x.sum())
