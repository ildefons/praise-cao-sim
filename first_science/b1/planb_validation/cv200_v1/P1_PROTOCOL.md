# CV200 P1 execution contract
Status: ready for a single pilot block; results not yet generated on the execution host.
Manuscript baseline v0.314. CV200 is a separate replay campaign, not an update to WP5h.

## Admission

The execution host returned CV200_PREFLIGHT_PASS on 17 December 2026:
- 540 files, 158400 existing trajectories, 2059200 terminal decisions.
- WP5h manifest SHA256 dcf06709b7d49993744edbe3d75602f7bb78e9434f416f96b49c064faa527030.
- WP5h plan SHA256 2479a9d69b01d52c30f184b7a1a99921af021a840369c8d234867c0e3eb43c1d.
- Python 3.10.20, NumPy 2.2.5, SciPy 1.15.3, matching the original environment.

The P1 runner rechecks these hashes, verifies the full P0 archive again, checks
the versions and pins the original WP5f, WP5h, WP5g and WP5b implementation blobs.
It writes only to a separate CV200 directory, normally ~/praise/cv200_p1_v1.

## Six additions

All three primary fixed reference matrices; original application-specific priors;
every charged common initial condition, thirteen nested budgets, unchanged
recommendation/scoring, 10 blocks of 20 repetitions per start. Retain all six
new configurations, independent of the observed results.

| Identifier | Meaning |
|---|---|
| kg_balance | Original WP5b exchangeable KG with condition chosen by coverage balancing (method picked from tied joint maximizers) |
| ttts | Original WP5b finite-target Top-two Thompson Sampling, beta .5, conditional challenger fallback, then finite-target variance-reduction selection |
| factor_W | Joint KG with first factor retained, second factor moment-matched away |
| factor_G | Joint KG with second factor retained, first factor moment-matched away |
| eta05 | Joint KG with centered cross-method sharing eta=.5 |
| eta1 | Joint KG with centered cross-method sharing eta=1 |

KG-Balance and TTTS import the original finite covariance model, KG score and
TTTS action adapter. New independent RNG streams use SeedSequence
[root,start,repeat,policy_id,0], with policy IDs 100 and 101 respectively.
Reserve those IDs for these new policies. The two controls use their original
finite-target tie tolerances and random-choice mechanism; no substitutions for
TTTS's fallback. Regression uses the original seed and exact first archived
path for each control/reference (six checks), with verified archive SHA256.

Factor ablation removes factor covariance b*1[level equality], adds
db=b*(1-1/L)/(1-1/C) to the diagonal and da=b/L-db/C to the intercept covariance.
This is the manuscript Appendix E.3 total covariance. Numerically allocate db to
the diagonal of the latent covariance, retaining the original observation-noise
variance; the finite covariance and its conditional posterior are unchanged
by this decomposition. Because latent row sums and the noise variance are equal
across D,W,G,F, the finite-to-latent target gain multiplier is common across them.
Thus the pinned WP5h KG kernel can be reused without varying its tie scale across
factor structures. Check equal diagonal, equal row sums, positive definiteness.
D and F use the exact pinned exchangeable and additive baselines, respectively.
The matched factor variants use the original WP5h joint-KG stream (ID 3, sid 0).
The old separate 20-repetition ablation is not pooled or relabeled.

Cross-method sharing uses the original WP5g implementation without changing
its covariance construction, finite joint posterior conditioning, envelope
score, or scaling of the KG tie threshold. The only change is the WP5h root for
each block. eta=0 is the F baseline; sharing levels retain the joint-KG streams.

## Pilot and gate

```bash
conda activate praise-cao
cd ~/praise/praise-cao-sim
git pull --ff-only origin praise-identifiability-feasibility
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python first_science/b1/planb_validation/cv200_v1/p1.py --selftest
set -o pipefail
time python first_science/b1/planb_validation/cv200_v1/p1.py --pilot --workers 3 \
    2>&1 | tee "$HOME/praise/cv200_p1_pilot.log"
```

The pilot executes ROOTS[0]=2026120300, all starts, 20 repetitions. It requires
all three independently reproduced D, F and eta=0 block00 histories,
recommendations, regrets and PCS to exactly match the original WP5h archives
(nine reference/configuration regressions, 2640 regression histories separate
from the 5280 newly retained paths). Legacy control regression adds six
first-path checks. The original freeze is untouched. No pilot-only aggregate
table or significance-based selection is generated. The pinned nested KG
engine audits its sampled conditional posteriors, target equivalence and
gains; the WP5g engine performs its original conditional and scalar-envelope
checks. For controls check direct finite-conditional means, variances and
variance reductions for the first repeat of every start at each checkpoint.
For every path, independently check exact shape, charged start, no duplicate
acquisitions, valid indices and scored terminal regret/PCS. Numerical audit
errors must be less than 1e-10. This is not an independent exhaustive audit of
every acquisition argmax or TTTS draw. The pilot also times the actual hardware.

A completed block contains 18 new NPZ files (one per configuration/reference),
a hash manifest and (block00 only) regression evidence. A block is accepted
only after validation, and committed by atomic directory rename. Resume only
with an identical plan and verified existing blocks. Interrupted temporary
directories are not treated as completed work. With a changed code/protocol/
version or missing plan, stop instead of overwriting.

Required gate: CV200_P1_PILOT_PASS. Share the output before proceeding.
The pilot retains 5280 new paths and 68640 new decisions; it is the first of
ten predetermined blocks, not an additional exploratory sample.

After the pilot is accepted, the same committed runner can execute the
remaining nine blocks with --complete (same --out, paths and environment).
Do not execute that stage yet. Exact regression of D/F/eta0 is full block00;
later blocks reuse the P0-verified WP5h data and apply the same checked code.
Nothing is pooled with historical 20-repeat experiments.

## Final comparison families

For each of three references, compute aggregate regret and PCS (uniform over
starts and the thirteen budgets), 13 budget curves, block means and a
conditional start-stratified t interval for mean regret. Compute Welch-
Satterthwaite intervals using the original WP5h summary function (history-
averaged endpoints, not treating correlated nested checkpoints as independent).
Families fixed before pilot results:
- Controls: KG-Balance minus D, KG-Balance minus F, TTTS minus F (9 independent-policy contrasts adjusted together).
- Factor: W-D, G-D, F-W, F-G (12 paired contrasts adjusted together).
- Sharing: eta=.5 minus eta=0, eta=1 minus eta=0 (6 paired contrasts adjusted together).
Bonferroni-adjusted intervals within each family, nominal 95% intervals,
and block-level SE diagnostic. Conditional on the original fixed matrices.
All eight configurations (two existing WP5h references and six additions)
are included for each catalogue. The old WP5g 20-repeat bootstrap intervals
are not reused; CV200 harmonizes the inference method with WP5h.

Full campaign adds 52800 paths, 686400 terminal decisions; 17600 reused
D/F paths, 228800 reused terminal decisions are also included in P1 tables.
The 27 contrasts are all reported. Archive every result, including unfavorable
findings; do not make uniform-dominance or population-generalization claims.

## Preparation tests

Local Python/NumPy/SciPy versions differ from the execution host; local tests
are not production evidence. Tests passed on synthetic crossed catalogues:
moment-matched ablations, D/F legacy kernel exact regression, the six new
configurations, eta=0 path and endpoint agreement, WP5g scalar envelope
and original selftest. Reproduced all six original control first paths against
the committed recovered matrix exports; the exact original fresh CSV (verified
SHA256) also passed the two control regressions and full first-block eta=0
paths, recommendations, regret and PCS against the pinned independent joint
KG kernel locally. Actual host pilot comparisons to raw WP5h archives remain
mandatory. No CV200 scientific results have been generated or approved.
