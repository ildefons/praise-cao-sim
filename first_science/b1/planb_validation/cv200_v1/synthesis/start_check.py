"""Check the common-start ranking implication of Appendix A.3 on P4 inputs."""
import argparse
import sys
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P))
import verify_p2_freeze as v

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("archive",type=Path)
ap.add_argument("cmms",type=Path)
ap.add_argument("--historical",type=Path)
args=ap.parse_args()
p=args.archive
assert v.sha(p/"manifest.json")=="060debafd935e53b973ea1653da82b1d9133bd949450c3b477f00bf279bb0a06"
M=v.readj(p/"manifest.json")
for n,path in (("historical",args.historical),("fresh",v.BASE/"results/b0001_original_policies_v1/01_baseline/seven_method_matrix.csv"),("cmms",args.cmms)):
    d,source=v.read_reference(n,path)
    y=d[1]
    m,c=y.shape
    a,b,g,s,mu=d[5]
    w,h=np.divmod(np.arange(c),d[3])
    T=a*a+b*b*np.equal.outer(w,w)+g*g*np.equal.outer(h,h)+s*s*np.eye(c)
    off=(T.sum()-T.trace())/(c*(c-1))
    D=off+(T[0,0]-off)*np.eye(c)
    for k in ("I1","I2R","I2C"):
        rows=[]
        for i in range(10):
            block=f"block{i:02}"
            f=p/"p4"/block/f"{n}_{k}.npz"
            assert v.sha(f)==M["block_hashes"]["p4"][block][f.name]
            with np.load(f) as z:
                cells=z["initial_cells"]
                expected=(cells[:,:,None]+c*np.arange(m)).reshape(c*20,-1)
                assert np.array_equal(expected,z["paths"][:,:expected.shape[1]])
                rows.extend(cells)
        subsets=np.unique(np.sort(rows,axis=1),axis=0)
        expected=c if k=="I1" else c*(c-1)//2 if k=="I2R" else c*(d[2]-1)*(d[3]-1)//2
        assert len(subsets)==expected
        for obs in subsets:
            diff=y[:,obs].mean(1)
            for V in (T,D):
                weights=np.linalg.solve(V[np.ix_(obs,obs)],V[obs].mean(1))
                assert np.ptp(weights)<1e-12 and weights.min()>0
                post=mu+(y[:,obs]-mu)@weights
                assert np.max(abs(post-(mu+weights.sum()*(diff-mu))))<1e-12
                assert np.array_equal(np.sign(np.subtract.outer(post,post).round(12)),
                                      np.sign(np.subtract.outer(diff,diff).round(12)))
        print(n,source,k,len(rows),"starts",len(subsets),"distinct masks PASS")
