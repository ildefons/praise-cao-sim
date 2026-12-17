"""Combine frozen contrasts with their original multiplicity scopes. No new tests."""
import csv
from pathlib import Path
import sys
from collections import Counter

P=Path(__file__).resolve().parents[1]
files=[
    ("WP5h",P.parent/"wp5h_precision_v1/frozen_contrasts.csv",87),
    ("P1",P/"p1_frozen/contrasts.csv",27),
    ("P2",P/"p2_frozen/contrasts.csv",15),
    ("P3_within",P/"p3_frozen/within_prior_contrasts.csv",336),
    ("P3_change",P/"p3_frozen/prior_vs_base_contrasts.csv",351),
    ("P45",P/"p45_frozen/contrasts.csv",33)]
def verdict(row,key):
    lo,hi=float(row["lo_"+key]),float(row["hi_"+key])
    assert lo<=float(row["mean_difference"])<=hi
    return "lower" if hi<0 else "higher" if lo>0 else "unresolved"

records=[]
for source,file,count in files:
    with file.open(newline="") as stream: rows=list(csv.DictReader(stream))
    assert len(rows)==count
    for line,r in enumerate(rows,2):
        stage=r["family"][:2] if source=="P45" else source
        family=r["right"] if stage=="P3_within" else r["policy"] if stage=="P3_change" else r["family"]
        label=r.get("contrast") or (r["left"]+" minus "+r["right"])
        out=dict(stage=stage,reference=r["reference"],scenario=r.get("scenario",""),
                 policy=r.get("policy",""),contrast=label,paired=r["paired"],family=family)
        for k in ("mean_difference","se","df","lo95","hi95","block_se","family_size","lo_adjusted","hi_adjusted"):
            out[k]=r[k]
        out["family_result"]=verdict(r,"adjusted")
        for k in ("global_family_size","lo_global","hi_global"): out[k]=r.get(k,"")
        out["global_result"]=verdict(r,"global") if out["global_family_size"] else ""
        out["source"]=str(file.relative_to(P.parent))
        out["csv_line"]=line
        records.append(out)
counts=Counter((r["stage"],r["family"]) for r in records)
assert all(counts[r["stage"],r["family"]]==int(r["family_size"]) for r in records)
assert len(records)==849
writer=csv.DictWriter(sys.stdout,fieldnames=list(records[0]),lineterminator="\n")
writer.writeheader()
writer.writerows(records)
