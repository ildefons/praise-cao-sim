# PRAISE CV200: consolidated validation campaign
**Draft for execution planning | 17 December 2026 | Manuscript baseline v0.314**

## Objective and freeze boundary

Present one final, coherent sequential-validation investigation with 200 repetitions per initial operating condition in every retained replay experiment. Keep the two prediction matrices (historical and fresh reference) and the primary CMMS scheduling matrix: these are scientifically distinct references, not competing repetition counts. Preserve prior experiments, provenance and limitations in the archive; do not pool their 20- or 5-repetition results with the 200-repetition results. Do not select settings or omit results based on the new outcomes.

Do not change the manuscript yet. Do not overwrite any frozen WP5h archive or change its seeds, reference matrices, budgets, or algorithms. CV200 will be a separate work package; reuse matching WP5h evidence rather than rerunning it unnecessarily.

Repository: ildefons/praise-cao-sim, branch praise-identifiability-feasibility.
Inspected branch head: b46d8305838a7dc837335b91de1451eb9bad0831.
WP5h frozen evidence commit: 74b8fe61b4f31d0d62a2f4b605687839750a3eb0.

## Single common design

| Reference | Methods | Initial conditions | Repetitions per condition | Budget grid |
|---|---:|---:|---:|---|
| Historical prediction | 7 | 12 | 200 | 10,15,20,25,30,35,40,45,55,65,70,75,80 |
| Fresh prediction | 7 | 12 | 200 | same prediction budgets |
| Primary CMMS | 6 | 20 | 200 | 14,21,29,36,43,50,57,64,79,93,100,107,114 |

Use the ten original WP5h seed blocks (roots 2026120300 to 2026120309, inclusive), 20 repetitions per start in each block. Maintain the charged common start: reveal each method once at the same condition, then acquire distinct remaining method–condition pairs without revealing any other losses. Score terminal recommendations against the complete fixed reference matrix. Preserve original tie-breaking and all policy-specific rules.

Use one nested acquisition path per start/repetition for budget-independent policies, and a separate history for each budget for budget-aware Top2 policies. Within a policy, match streams across prior and covariance settings. Preserve independent streams between different policies except for the original matched Top2 variants where applicable. A common root does not imply paired inference between different policies. Preserve the full audited histories, terminal recommendations, per-budget regret and PCS, and configuration/seed provenance.

Evidence already available (subject to preflight): WP5h provides 18 configurations in each reference, 54 reference–configuration combinations, 158,400 nested histories and 2,059,200 terminal decisions. All are already at 200 repetitions per start: the five nested additive policies (Random, Balanced, joint KG, adaptive KG, uniform KG), joint/adaptive exchangeable KG under both the original and range-based priors, and joint/adaptive KG under independent and cell-specific covariance variants with original priors (use the exact existing covariance definitions, not these descriptive names as a new parameterization).

## Stage P0: read-only admission check (passed on execution host)

Pull the repository and run this committed preflight on the machine with the original replay archives:

```bash
conda activate praise-cao
cd ~/praise/praise-cao-sim
git pull --ff-only origin praise-identifiability-feasibility
git rev-parse HEAD
git status --short
set -o pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python first_science/b1/planb_validation/cv200_v1/preflight.py --repo "$PWD" 2>&1 | tee "$HOME/praise/cv200_preflight.log"
```

The script accepts overrides for the WP5h and WP5f archives and all three matrices (see --help). The default paths are:

- ~/praise/wp5h_precision_v1
- ~/praise/wp5f_range_prior_v1
- ~/praise/planb_b1_fixed_budget_v1/seven_method_matrix.csv
- ~/praise/praise-cao-sim/first_science/b1/planb_validation/results/b0001_original_policies_v1/01_baseline/seven_method_matrix.csv
- ~/praise/wp3a_cmms_2026_11_27_v1/reference/primary.csv

The script checks the exact pinned WP5f and WP5h source blobs; all three original input SHA-256 hashes and catalogue geometries; frozen plan, seed roots, repetitions and manifests; 12 WP5f regression source archives; all 540 WP5h raw block files and their SHA-256 hashes; path shape, charged starts, duplicate acquisitions, index validity, recommended methods, regret and PCS; archived numerical-audit values; recomputed aggregate and budget-wise means; and agreement with committed frozen aggregate, contrast and audit tables. It reports runtime versions for comparison. It does not rerun the previous regressions or simulate new acquisition paths. The old WP5h engine passed its synthetic self-test; the new archive validator passed pinned-source and synthetic valid/corrupted path tests. Full validation on the execution host passed on 17 December 2026: 540 raw files, all 702 curve rows, exact Python/NumPy/SciPy version match.

Admission criterion: CV200_PREFLIGHT_PASS. Share the output; if it fails, stop and diagnose the specific missing or mismatched item. If the original fresh CSV lives elsewhere, pass --fresh with its path; the pinned hash must still match. No substitution by a reconstructed matrix. No automatic changes to the archive, branch or source files.

## Stage P1: core controls and structural robustness (first new production batch)

The pilot runner is implemented in [p1.py](p1.py), with a frozen execution contract in [P1_PROTOCOL.md](P1_PROTOCOL.md). Use that protocol's --selftest and --pilot commands first, with three workers and one BLAS thread per worker. Do not execute --complete until the pilot gate passes. Use the original application-specific priors and original definitions of the policies/ablation variants.

| New configuration | Primary comparison |
|---|---|
| KG-Balance | Exchangeable joint KG and structured joint KG |
| TTTS | Structured joint KG |
| Joint KG, first-factor-only covariance | Exchangeable / full additive (and the correctly defined ablation baseline) |
| Joint KG, second-factor-only covariance | Exchangeable / full additive (and the correctly defined ablation baseline) |
| Joint KG, centered cross-method sharing eta=0.5 | Joint KG, eta=0 |
| Joint KG, centered cross-method sharing eta=1 | Joint KG, eta=0 |

Factor models must reproduce the exact original ablation protocol, including the original exchangeable/intercept-only baseline if that is the comparison in the archived ablation; verify its mathematical compatibility with the WP5h covariance before reusing a baseline. If incompatible, run the additional matched baseline, rather than relabel an unrelated covariance. Cross-method sharing must preserve the marginal covariance and covariance of catalogue-wide means; require exact regression of eta=0 and matching acquisition streams with WP5h joint KG. This is a separate admission check for the new runner, not performed by P0.

Six new nested configurations per reference give 6 x (12+12+20) x 200 = **52,800 paths** and **686,400 terminal decisions**. These are planned additional counts; any incompatible baseline requiring rerun must be counted separately.

Before production, freeze case definitions and contrasts, confirm new IDs do not collide with previous RNG streams, test posterior and finite versus latent acquisition implementations against the original implementations and check priorities/tie behavior. Run one timed seed block with the full grid of starts, inspect correctness and resource estimates, then complete the other nine blocks only if the admission checks pass. Use the accepted pilot block as the first 20 repetitions, avoiding outcome-based selection of successful blocks. Each completed block receives a manifest and hashes; resume only from verified blocks.

## Stage P2: remaining original comparison policies

P2 is complete and frozen, with all 200 repetitions per start accepted. See [freeze record](p2_frozen/FREEZE.md), [independent audit](p2_frozen/independent_audit.json), and [execution contract](P2_PROTOCOL.md).

- Informed (one nested path).
- Joint, adaptive and uniform Top2 (each budget-specific, 13 independent budget histories per start/repetition, preserving original matched streams within the specified Top2 family).

4 new policy configurations per reference. Informed: 8,800 paths, 114,400 terminal decisions. Three Top2: 343,200 budget-specific paths and terminal decisions. P2 subtotal **352,000 paths/runs**, **457,600 terminal decisions**. Combined P1 and P2: **404,800 histories/runs and 1,144,000 additional terminal decisions**, before any additional incompatible-baseline reruns. These are workload counts, not equal-runtime units.

## Stage P3: freeze the scope of remaining sensitivity analyses before running

All retained quantitative replay sensitivity results must use 200 repetitions per initial condition. Confirm scope before production, not after reading the results.

- Quantitative prior sensitivity: the existing 14-setting grid includes the original prior. A focused, balanced extension over the 13 other settings and five nested additive policies (Random, Balanced, joint KG, adaptive KG, uniform KG) would require 572,000 histories and 7,436,000 terminal decisions. This retains tests of the core allocation comparison but no longer supports sensitivity claims involving Informed or budget-aware Top2. A full nine-policy grid instead requires 5,148,000 histories/runs and 13,384,800 terminal decisions. Benchmark actual runtime before making that decision. Keep the 14 settings fixed.
- Range-based initialization: seven original configurations per reference already have 200 repetitions; use these as the designated prior-initialization comparison without implying untested variants.
- Alternative initialization: if retained, two additional original initiation variants across all three references would add at least 17,600 nested paths for a single policy per variant, with only the eligible budgets and the precisely matched common-start baseline. Freeze the exact original configuration set first; omit from claims if not retained.
- Secondary CMMS reference: if retaining the nine-policy replay with exactly three hardware episodes per cell, rerun it under the same 200-repetition design (180,000 histories/runs, 468,000 terminal decisions). It uses the original matched secondary reference, not a new hardware experiment.
- Exploratory model-selection experiments with different designs: archive transparently; do not include low-repetition exploratory findings as primary comparative evidence.
- Fixed-mask deterministic structural results and reference-loss construction/bootstrap evidence have different estimands, not the 200 acquisition-repetition protocol. Keep their necessary scientific context and state the distinctions clearly.

Recommendation: first P1 and P2, then explicitly decide the minimal P3 with the strongest connection to the research questions. The narrower P3 is not a license to discard unfavorable findings. No stage is to be expanded merely to reproduce the history of the project.

## Production acceptance and manuscript consolidation

Use per-initial-condition stratification (all starts equally weighted) and preserve within-history dependence over nested budgets. Compute mean regret and PCS at each of the 13 budgets, and pre-specified budget-averaged regret; independent budget-specific episodes must not be interpreted as matched sequential paths. Preserve valid pairing within policy across covariance/prior settings, independent-policy comparisons otherwise, and pre-specified multiplicity families. In cross-method and structural contrasts, use the actual shared RNG convention, not a nominal claim of pairing. Check uncertainty estimates against block-level variation; report intervals conditional on these finite reference matrices, not generalization over independent systems. The increase to 200 improves precision of acquisition randomness; it does not increase the number of reference conditions or make the original historical and fresh prediction references independent systems.

Require 200 accepted repetitions for every retained start/configuration/budget, no missing or duplicated episodes, complete manifest and input/code hashes, valid terminal scoring, reproducibility/regression checks, and independent summary validation. Retain all results in the new evidence package, including null and unfavorable outcomes. Before editing the manuscript, verify all updated numbers and claims against this single evidence register. Rebuild the experimental sections, tables, figures, appendices and conclusions around scientific questions rather than work-package chronology. Disclose the earlier exploratory development and the fact the design was consolidated after observing preliminary results; the final campaign is not prospective preregistration.

**Current status (17 December 2026):** P0 passed on the execution host. P1 completed all ten blocks (200 repetitions per start), and the uploaded archive passed independent verification. P1 is frozen; see [freeze record](p1_frozen/FREEZE.md) and [independent audit](p1_frozen/independent_audit.json). P2 completed all ten blocks and is frozen after independent summary and sampled selector verification; P3 scope remains to be approved. No changes to the WP5h archive or manuscript.
