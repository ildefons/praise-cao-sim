# CV200 P3: full original 14-setting prior-sensitivity campaign

**Execution contract, 17 December 2026.** The agreed P3 scope is the complete
nine-policy, 14-setting application-prior sensitivity investigation on the
three primary fixed reference matrices. P0, P1, P2, WP5h and manuscript v0.314
are immutable. Retain every original setting and all nine policies; do not
select the grid or policies after inspecting new outcomes. Alternative
initializations and secondary balanced-run CMMS are separate optional scopes;
this production campaign does not run them.

## Frozen original prior grids

The runner verifies the original prediction and CMMS source Git blob hashes
and extracts their literal BASE and SCENARIOS definitions. Each entry is
(intercept SD, first-factor SD, second-factor SD, residual SD, intercept mean).
The prediction settings are used as canonical cross-reference row labels;
CMMS retains its original setting names and hyperparameter values in the
plan and CSVs. The alignment is semantic only, not a shared numerical prior.

| Canonical setting | Prediction parameters | CMMS original setting | CMMS parameters |
|---|---|---|---|
| base | (.12,.07,.045,.055,.17) | base | (.20,.12,.08,.09,.50) |
| intercept_half | (.06,.07,.045,.055,.17) | intercept_half | (.10,.12,.08,.09,.50) |
| intercept_double | (.24,.07,.045,.055,.17) | intercept_double | (.40,.12,.08,.09,.50) |
| world_half | (.12,.035,.045,.055,.17) | configuration_half | (.20,.06,.08,.09,.50) |
| world_double | (.12,.14,.045,.055,.17) | configuration_double | (.20,.24,.08,.09,.50) |
| graph_half | (.12,.07,.0225,.055,.17) | pattern_half | (.20,.12,.04,.09,.50) |
| graph_double | (.12,.07,.09,.055,.17) | pattern_double | (.20,.12,.16,.09,.50) |
| noise_half | (.12,.07,.045,.0275,.17) | noise_half | (.20,.12,.08,.045,.50) |
| noise_double | (.12,.07,.045,.11,.17) | noise_double | (.20,.12,.08,.18,.50) |
| world_graph_swap | (.12,.045,.07,.055,.17) | factor_swap | (.20,.08,.12,.09,.50) |
| all_prior_half | (.06,.035,.0225,.055,.17) | all_prior_half | (.10,.06,.04,.09,.50) |
| all_prior_double | (.24,.14,.09,.055,.17) | all_prior_double | (.40,.24,.16,.09,.50) |
| mean_low | (.12,.07,.045,.055,.10) | mean_low | (.20,.12,.08,.09,.30) |
| mean_high | (.12,.07,.045,.055,.24) | mean_high | (.20,.12,.08,.09,.70) |

Prior and covariance perturbations in other work packages are not additional
settings of this grid. Use the original additive covariance and residual
model throughout. This is retrospective sensitivity analysis of prior
specification, not a prospectively chosen prior or an external validation.

## Acquisition and replay design

Use the exact original CV200 matrices, 13 budget checkpoints, all initial
conditions and ten original 20-repeat seed blocks per start. Apply exactly
the WP5h runner to its five nested policies and P2 runner to Informed and
the three Top2 policies, substituting only the original sensitivity prior.
No new physical simulation, predictions, calibration or loss-table fitting.
Random and Balanced acquisition paths are prior-independent; validate their
paths against matched WP5h base paths on every block and setting, but
recompute recommendations under the changed posterior. All other policy
acquisitions are rerun.

The six nested policies have one acquisition path per start and repetition;
the three Top2 variants have independent histories at each of the 13 budgets.
Use precisely the CV200 parent policy IDs, stream IDs and budget dependence
with no scenario ID: within each policy, the new setting and base share
uniform rank streams. The two controlled prediction Top2 variants retain
their matched streams, while the CMMS variants retain separate streams.
All different-policy adaptive-KG comparisons in this grid are independent
(as adaptive KG does not share an RNG policy ID with any comparator).
Use the same charged common start and terminal scoring as P0-P2.

Reuse all nine base-prior configurations from WP5h (five) and P2 (four).
P3 must exactly reproduce the full 135-file base block00 (path, terminal
recommendation, regret and PCS) before admission; this is a regression test,
not additional statistical repetitions. Report all base aggregate/curve
values and verify them against P2. Retain earlier P1 controls separately;
P1 is a provenance parent, not a contributor to this nine-policy table.

## Workload

Per setting, 6 x 8,800 nested histories plus 3 x 13 x 8,800 separate
Top2 budget histories = 396,000 histories/runs. Each of the nine policies
has 13 x 8,800 terminal decisions.

| Scope | Histories/runs | Terminal decisions |
|---|---:|---:|
| Base reused | 396,000 | 1,029,600 |
| 13 nonbase settings | 5,148,000 | 13,384,800 |
| Total consolidated grid | 5,544,000 | 14,414,400 |
| Pilot (one block of all 13 nonbase settings) | 514,800 | 1,338,480 |

The archive retains new raw NPZ files (17,550 = 13 settings x 10 blocks
x 135 reference-policy-budget combinations), per-block completion hashes,
and a separate baseline regression record. The original acquisition paths
of the base are in their existing WP5h/P2 archives, not duplicated in the
P3 output. At pilot, verify one deterministic sampled trajectory per each
of 1,755 new NPZ files against the coefficient-space original rules using
the appropriate parameter setting and fixed uniform ranks. Charged starts,
path uniqueness, terminal scoring and numerical audits are checked for all
raw histories. No scientific summary is output at pilot.

## Pre-specified statistical report

Regret is the inferential endpoint. PCS is a separate descriptive endpoint.
All starts and all 13 budgets are equally weighted. Apply the same
start-stratified variance components as P2: nested paths are averaged
within histories before variance estimation; independent Top2 budget
histories are averaged via per-budget variance components. Preserve
within-policy pairing across sensitivity and base settings, and do not
pair adaptive KG with independent competitors.

1. Within each of the 14 prior settings, compare adaptive KG against each
   of eight other policies, as in the original sensitivity design.
   336 comparisons = 14 x 3 references x 8 competitors. Report nominal
   95% confidence intervals, Bonferroni-adjusted intervals within each
   comparator's family of 42 (14 settings x 3 references), and additionally
   the globally adjusted 336-comparison intervals.
2. Within each policy, compare each of 13 nonbase settings against its
   own base via the matched streams: 351 paired comparisons = 13 x 3 x 9.
   Report nominal 95%, Bonferroni-adjusted intervals per policy's family
   of 39 (13 settings x 3 references), and globally adjusted intervals
   over 351 comparisons. These are sensitivity effects, not a statistical
   justification to select a best prior after viewing outcomes.
3. For each of 42 setting-reference pairs, report descriptive ranks of
   all-policy adaptive KG, best Top2 and best overall policy, along with
   their point estimates. Data-selected best policies are not a new
   confirmatory contrast. No aggregation over settings is a population
   generalization; the grid is fixed and its settings are related.

Report per-budget regret/PCS, means and intervals for every configuration,
block means, numerical audit information, both contrast families and
descriptive robustness summary. All unfavorable or inconclusive outcomes
remain visible. Family-specific adjustment is not global multiplicity
control across experiments P0-P3; global columns are provided for each
of the two distinct P3 contrast families.

## Host commands and admission gate

```bash
conda activate praise-cao
cd ~/praise/praise-cao-sim
git pull --ff-only origin praise-identifiability-feasibility
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python first_science/b1/planb_validation/cv200_v1/p3.py --selftest
time python first_science/b1/planb_validation/cv200_v1/p3.py --pilot --workers 3
```

The self-test exercises all 14 original settings in both catalogue
geometries, all nine rules including near-exhaustion budgets, original
selector and terminal recommendation agreement on deterministic samples,
prior-invariant Random/Balanced acquisitions, and paired uncertainty
calculations. Production preflight validates all original matrix/source
hashes, the full existing WP5h archive, P1 manifest, all 1,200 P2 raw NPZs
and summary hashes. Base exact regression then checks all 135 prior-base
block00 paths. Pilot accepts exactly block00 of every nonbase setting,
with all starts and 20 replicates. Report the full log and elapsed time.
Do not inspect outcome-based criteria or run --complete until admission.

After acceptance:
```bash
time python first_science/b1/planb_validation/cv200_v1/p3.py --complete --workers 3
cat ~/praise/cv200_p3_v1/robustness.csv
tar -czf ~/praise/CV200_P3_evidence.tar.gz -C ~/praise/cv200_p3_v1 .
```

Default output root ~/praise/cv200_p3_v1. Resume only if the immutable
plan and completed block hashes match. Ten summary/manifest files
include 378 aggregate rows, 4,914 budget curves, 3,780 block means,
378 audit rows, 336 within-prior contrasts, 351 prior-vs-base contrasts,
and 42 robustness rows. The raw archive will be considerably larger
than P2 (roughly hundreds of MB compressed); if a single upload is
impractical, share summaries/plan/manifest first and then one raw
scenario archive at a time for independent verification. Do not delete
the production directory or substitute recovered reference exports
on the production host. No manuscript changes or freeze until the
independent evidence audit passes.

## Local engineering admission checks (not production evidence)

All-grid synthetic selector/stream self-test passed. A separate local fixture
using the exact fresh matrix and recovered historical and CMMS exports
passed all 135 base-fixture regressions and two complete nonbase pilot
blocks (noise_half and all_prior_double), 39,600 paths and 102,960 terminals
per block. A structural-only artificial report fixture also exercised all
seven CSV outputs, base reconciliation, workload counts and contrast-family
dimensions; none of these diagnostic outcomes are scientific results.
The original host must still pass the complete production pilot.
