# CV200 P1 evidence freeze (17 December 2026)

**Status: frozen, full independent summary audit passed.** Retain all six tested
new configurations without additional P1 runs or selection of favorable outcomes.
Based on manuscript v0.314; the manuscript is not modified here.

## Provenance and archive boundary

- Production executable: commit 308ab9668d566f468c2a05ea76c7308b79304e7c
  (branch head at execution: 5e47232061250aab85a69c2e57797bdd6c15f606).
- Protocol: commit c7590641ff789fa417af75a5d64126524cb965ed.
- Production command: p1.py --pilot --workers 3, then --complete --workers 3.
- P0 and pilot passed on original execution host; all ten blocks complete.
  Pilot real time 48.262 s; nine remaining blocks real time 5m54.382s.
- Uploaded raw archive CV200_P1_evidence.tar.gz SHA-256:
  bb731a2b96ee0d7e00eb7401ff8052f8ec8d6b12409f64f6691a854039acd50b.
  Original host directory: ~/praise/cv200_p1_v1.
- P1 manifest SHA-256:
  3f1902bed4d49e5762037126ccdb7648dc0e834343de155965864e0175cc04f7.
- Parent WP5h manifest and plan SHA-256 values are in plan.json; P0 verified
  all 540 archived raw NPZ files and reference CSV hashes on the execution host.
- This GitHub directory contains the byte-identical five production CSVs,
  plan, manifest, and block00 regression record (renamed pilot_regression.json),
  plus the independent audit report. The compressed raw archive itself is
  retained separately by the author and in the conversation upload/Library.
  It is not embedded in this GitHub directory. The manifest contains hashes
  of every raw NPZ file and the original block00 regression record.

## Verification

The separate audit script verify_p1_freeze.py checks plan/code/protocol,
parent archive lineage, every block's expected file set and SHA-256, path
uniqueness/range, charged common starts, valid recommendation indices and
terminal regret/PCS, as well as recorded numerical audit magnitudes/check
counts. All 180 new files, 52,800 paths, 686,400 terminal decisions pass.
It independently regenerates 60 reused WP5h F/D configurations (3 references
x 2 baseline cases x 10 seed blocks) and recomputes all 24 aggregate rows,
312 curve rows, 240 block means, 24 audit rows and 27 contrast rows.
It reproduces the summary values to max absolute discrepancy 3.47e-18
(excluding Welch-Satterthwaite degrees of freedom, checked to 1e-7 absolute).
All PCS values and regret scores match to the stated tolerance. All 15
production pilot regression record entries are present and validated as
records; the original host already compared the corresponding paths exactly.

The uploaded P1 archive does not contain original WP5h baseline paths or
the original historical and CMMS source-format CSVs. The independent audit
therefore uses the committed recovered matrix exports for those two inputs,
with per-terminal reconstruction discrepancy at most 5.56e-17 and 2.78e-17
respectively. The fresh CSV matches its original SHA-256 and has zero
reconstruction error. Reproduced summary statistics agree to machine
precision; this is not a claim of byte-identical regeneration of baseline
NPZs or exhaustive independent re-execution of each P1 acquisition policy.
The original host P0 did verify exact hashes of the original matrices and
all raw WP5h data. These distinctions are preserved in independent_audit.json.

Audit reproduction from the repository after extracting the raw tarball
to an otherwise empty directory:

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python first_science/b1/planb_validation/cv200_v1/verify_p1_freeze.py /path/to/extracted/CV200_P1 --workers 3
```

On the execution host, optional --historical and --cmms arguments can point
to the original files to require their frozen hashes, rather than the
recovered matrix exports; --fresh can override the default exact repository
CSV. The local verification uses different Python/NumPy/SciPy versions
than production, noted in independent_audit.json.

## Scientific status (conditional on the fixed reference matrices)

Mean regret (x 1e-3), uniformly averaged over 13 budgets and all starts:

| Configuration | Historical | Fresh | CMMS |
|---|---:|---:|---:|
| D (exchangeable joint KG) | 4.450 | 2.169 | 4.901 |
| F (structured joint KG) | 2.633 | 1.980 | 2.281 |
| KG-Balance | 2.811 | 1.938 | 2.465 |
| TTTS | 3.844 | 2.609 | 2.867 |
| W only | 2.817 | 2.063 | 2.312 |
| G only | 4.680 | 2.330 | 5.536 |
| eta=.5 | 1.996 | .887 | 1.904 |
| eta=1 | 3.392 | 2.192 | 7.879 |

The 27 pre-defined contrasts have three Bonferroni-adjusted families (9, 12,
6), with 19 adjusted intervals excluding zero (7 controls, 6 factor, 6
sharing). Preserve all intervals in contrasts.csv.

- KG-Balance improves on exchangeable KG on all three. Structured KG is
  superior to KG-Balance on CMMS only after adjustment; historical/fresh
  contrasts are inconclusive, not demonstrations of equivalence.
- Joint structured KG has lower mean regret than the studied TTTS adaptation
  on all three. Do not generalize to all TTTS variants.
- First factor compared with D improves historical and CMMS; fresh
  inconclusive. The G-only model is worse than D on CMMS, with the other
  two adjusted G-D contrasts inconclusive. F improves G on all three; no
  F-W adjusted interval excludes zero.
- Partial sharing reduces mean regret by 24.2%, 55.2%, and 16.5% relative
  to F on historical, fresh, and CMMS. Full sharing increases regret on
  all three, markedly on CMMS. All six sharing intervals exclude zero
  after adjustment. This is not a claim of universal optimality at eta=.5,
  nor an adjusted contrast against all other acquisition policies.
- Prospective independent validation, uncertainty in reference construction,
  population generalization and multiple-testing coverage across separate
  experiment families are distinct from acquisition-randomness precision.

Evidence frozen. Continue to P2, then explicitly decide remaining P3 scope.
Do not rewrite paper before the retained consolidated investigation is complete.
