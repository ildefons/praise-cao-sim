# CV200 P2: remaining original comparison policies

**Execution contract, 17 December 2026.** Manuscript v0.314 and the frozen
WP5h and CV200 P1 evidence are unchanged. P2 completes the original nine
application-prior, additive-covariance policy comparison at the same precision.
P3 is a separate scope decision.

## Design

Use exactly the historical (7 x 12), fresh (7 x 12), and primary CMMS
(6 x 20) reference matrices, original application priors, and their original
13-budget grids as specified in README.md. Preflight requires original matrix
hashes, the pinned WP5h archive and P1's exact frozen manifest. All ten WP5h
roots (2026120300--2026120309), 20 repetitions per start per block; a
charged common start, one reveal per method, then distinct method--condition
acquisitions. All scores are conditional on the fixed complete loss table;
the acquisition selector observes only revealed outcomes. Terminal recommendations
use the original latent posterior-mean argmin, with PCS defined by true regret
at most 1e-12, as in WP5h.

New policies (the original names, not new algorithm variants):

- Informed: one budget-independent nested path. Weight each method's latent
  variance reduction by the sum of its pairwise Gaussian gap weights.
- Joint budgeted Top2: the original balanced coverage rule for the first
  ceil((B-A)/2) extra acquisitions, then select greatest gain among the two
  current posterior leaders (stable rank); use the original balanced fallback.
- Two-stage adaptive Top2: the original same coverage schedule; choose an arm
  by minimum count in coverage, or mean available gain among the current
  leaders in focus; choose the best condition under the corresponding
  condition score. If the shortlist is exhausted, use the original fallback
  of least-acquired available arm and equal condition scores.
- Two-stage uniform Top2: identical arm scoring conditional on its history,
  uniform selection among eligible conditions. Histories can diverge.

Top2 must have a separate path per budget, never a prefix extracted from a
larger-budget run. Informed uses a single path whose 13 terminal checkpoints
are dependent. The runner implements original rules using vectorized covariance
updates and uniformly ranked ties within the 1e-12 tolerance, as in WP5h.
It compares against coefficient-space implementations from wp3a_policy_core.py
and, in prediction, also the original B1 Informed/Top2 and controlled Top2
selectors (including the existing near-full-budget Balanced dimension fix).
The direct posterior/gain and finite/latent affine checks at checkpoints
are independent of the incremental covariance implementation.

### RNG and comparison contract

Use deterministic WP5h-style uniform-rank streams indexed by
(root, start, replicate, policy ID, [budget for Top2 only], stream ID).
The stream IDs are 0 (joint), 33 (arm), 44 (condition).
Informed ID=2; joint Top2 ID=6; adaptive Top2 ID=7; uniform Top2 ID=7
for the prediction references, preserving the original matched controlled
Top2 family, and ID=8 for CMMS, preserving the independent originally
specified CMMS streams. These do not collide with WP5h IDs 0,1,3,4,5 or
P1 IDs 100,101. The common seeds across references do not make references
independent systems or create cross-reference inferential contrasts.
The new CV200 uniform-rank draw convention is not a claim of byte-identical
old 20-repeat paths. Selection-rule regression uses the same fixed uniform
rank in both implementations, including original fallback/tie logic.

Reused WP5h original-prior additive configurations: Random, Balanced,
joint KG, adaptive KG, uniform KG. Do not rerun or overwrite their raw evidence.
P1 remains in its separately frozen archive.

| New configuration | Separate paths per start/repetition | Paths across references | Terminals |
|---|---:|---:|---:|
| Informed | 1 | 8,800 | 114,400 |
| Joint Top2 | 13 | 114,400 | 114,400 |
| Adaptive Top2 | 13 | 114,400 | 114,400 |
| Uniform Top2 | 13 | 114,400 | 114,400 |
| Total new | 40 | 352,000 | 457,600 |

Reuse 44,000 nested WP5h paths and 572,000 terminals for the five comparators.
No P1 repetitions are added to these counts. Each new block contains 120
NPZs (3 references x [1 Informed + 39 Top2 combinations]); 1,200 total,
excluding regression record and manifests.

## Pre-specified primary contrasts

Uniform average regret over all budgets and starts, with equally weighted
initial conditions. Difference = left minus right (negative favors left).

- Joint KG minus Informed (family 3, across the three references).
- Adaptive KG minus each of joint, adaptive, uniform Top2 (family 9).
- Uniform minus adaptive Top2 (family 3; paired within each budget for
  prediction, independent in CMMS).

Other pairwise contrasts are not confirmatory P2 tests. All point estimates,
including unfavorable comparisons, are retained. Output nominal and
Bonferroni-adjusted Welch--Satterthwaite intervals. For nested paths, compute
the variance of the within-path mean across all 13 checkpoints. For Top2,
sum the stratified per-budget variances divided by 13 squared. For independent
mixed-design comparisons, sum the two estimators' variance components.
For matched prediction Top2, compute the per-budget paired difference first.
Report block-level SE as a diagnostic alongside the primary SE. Do not claim
pairing between policies merely because their start/repetition labels agree,
or treat independent Top2 budget histories as nested.

## Execution

On the original host, with original archives intact:

```bash
conda activate praise-cao
cd ~/praise/praise-cao-sim
git pull --ff-only origin praise-identifiability-feasibility
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python first_science/b1/planb_validation/cv200_v1/p2.py --selftest
time python first_science/b1/planb_validation/cv200_v1/p2.py --pilot --workers 3
```

Pilot runs original-selector regression for one representative trajectory
per start at each reference/policy/budget combination (120 combinations),
then runs the first complete 20-repeat seed block. Verify the raw files,
counts, hash manifest, numerical checks, charged starts, duplicate actions,
recommendation validity and truth scoring before promotion. It prints
CV200_P2_PILOT_PASS and no scientific production summary. Share the log
before completing. Do not select or reject pilot runs based on regret.

After acceptance:
```bash
time python first_science/b1/planb_validation/cv200_v1/p2.py --complete --workers 3
cat ~/praise/cv200_p2_v1/aggregate.csv
cat ~/praise/cv200_p2_v1/contrasts.csv
tar -czf ~/praise/CV200_P2_evidence.tar.gz -C ~/praise/cv200_p2_v1 .
```

The separate output root is ~/praise/cv200_p2_v1 by default; --help lists
original path overrides. Resume only if the immutable plan and completed
block hashes match. A partially written temporary directory is not an
accepted block. No old archive is modified; no new physical simulations
or prediction fitting are done. Full output: plan, block hashes, 27 aggregate
rows, 351 budget curve rows, 15 contrast rows, 270 block-mean rows, 27 audit
rows, manifest. Independent verification is required before freezing P2.

## Local engineering checks before execution

The synthetic self-test in both catalogue geometries checks all four
policies including near-exhaustion budgets, original action-rule agreement,
posterior/gain checks, Informed prefix invariance, distinct budget seeds,
matched versus independent Top2 streams, raw validation and dependence-aware
variance calculations. In a separate local diagnostic, a full pilot block
using the exact fresh matrix and recovered historical and CMMS matrix exports
passed all 120 combinations of original-selector checks and raw validations,
35,200 histories and 45,760 terminals. The recovered exports are testing
inputs only, not eligible production input files. This is not the host
P0 or production pilot. Do not inspect or use those diagnostic outcomes
as scientific results.
