"""Recompute descriptive CV200 sustained checkpoints and prediction workload."""
import argparse
import csv
import contextlib
import sys
from pathlib import Path
import numpy as np

P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P))
import verify_p2_freeze as v

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("p2",type=Path,help="Unpacked P2 evidence")
ap.add_argument("--wp5h",type=Path,help="Use original WP5h archive in place of replay")
ap.add_argument("--historical",type=Path,help="Optional original prediction input")
args=ap.parse_args()
assert v.sha(args.p2/"manifest.json")=="41b6eeab48f5d6874778d7c1d4e382eda7540277276c39151be77410195381b3"
parent=v.readj(args.p2/"manifest.json")
if args.wp5h:
    assert v.sha(args.wp5h/"manifest.json")==v.H_HASH
    wp=v.readj(args.wp5h/"manifest.json")
f=P/"p2_frozen/curves.csv"
assert v.sha(f)==parent["summary_hashes"][f.name]
curves=v.csvrows(f,["reference","policy","budget"])
assert len(curves)==351

def sustained(rows,key,target):
    answer=">"+rows[-1]["budget"]
    for row in reversed(rows):
        if (float(row[key])>target if key=="mean_regret" else float(row[key])<target): break
        answer=int(row["budget"])
    return answer

def work(d,k,b):
    name,Y=d[:2]
    assert tuple(d[6])==v.h.old.PRED_METHODS and Y.shape==(7,12)
    cost=np.array([100,2700]+[1400]*5)
    loads=[]
    scores=[]
    for i,root in enumerate(v.ROOTS):
        block=f"block{i:02}"
        if k in v.REUSED and not args.wp5h:
            with contextlib.redirect_stdout(sys.stderr):
                _,z=v.h.execute((d,root,"baseline",k,"additive"))
        else:
            if k in v.REUSED:
                path=args.wp5h/block/f"{name}_baseline_{k}_additive.npz"
                manifest=wp
            else:
                path=args.p2/block/v.file_name(name,k,b if k in v.TOP else None)
                manifest=parent
            assert v.sha(path)==manifest["block_hashes"][block][path.name]
            with np.load(path) as a: z=dict(a)
        paths=z["paths"][:,:b]
        assert paths.shape==(240,b) and paths.min()>=0 and paths.max()<84
        assert np.all(np.diff(np.sort(paths,axis=1))>0)
        assert np.array_equal(paths[:,:7],np.repeat(np.arange(12),20)[:,None]+12*np.arange(7))
        loads.append(cost[paths//12].sum(1))
        block_regret=z["regret"][:,0 if k in v.TOP else d[4].index(b)]
        scores.extend(block_regret)
    assert abs(np.mean(scores)-float(curves[name,k,str(b)]["mean_regret"]))<1e-12
    return f"{np.mean(loads):.6f}"

writer=csv.writer(sys.stdout,lineterminator="\n")
writer.writerow(["reference","policy","regret_001","regret_002","regret_004","pcs_80","pcs_90","pcs_95","mean_nominal_graph_trajectories_at_002"])
for name,path in (("historical",args.historical),("fresh",v.BASE/"results/b0001_original_policies_v1/01_baseline/seven_method_matrix.csv"),("cmms",None)):
    pred=name!="cmms"
    if pred: d=v.read_reference(name,path)[0]
    for k in v.ALL:
        rows=sorted([r for (n,p,b),r in curves.items() if (n,p)==(name,k)],key=lambda r:int(r["budget"]))
        assert len(rows)==13
        b=sustained(rows,"mean_regret",.002)
        assert isinstance(b,int)
        targets=[sustained(rows,"mean_regret",x) for x in (.001,.002,.004)]+[sustained(rows,"pcs",x) for x in (.8,.9,.95)]
        writer.writerow([name,k,*(targets if pred else ["",b,"","","",""]),work(d,k,b) if pred else ""])
