# CV200 P3 prior sensitivity | 17 December 2026

**Accepted and frozen.** Production revision `2cf0489e71f6d8477cded828e30153e3b039fae1`. The [protocol](../P3_PROTOCOL.md) and [plan](plan.json) define the grid, policy streams and multiplicity families. No manuscript changes. Preserve the external raw archive and both parent archives.

| Evidence | SHA-256 |
| --- | --- |
| CV200_P3_evidence.tar.gz | `7b94583b463b5eb43c9ae651a8394d58dda7940dd523baafebcce66277a1bed9` |
| manifest.json | `371f1d1b72c21017cc3eabe4c3d3447aa2dcd0a25dba5cfaeda47a171747529e` |

The host passed the original matrix and engine checks, verified WP5h and P2, and reproduced all 135 base block00 files on paths, recommendations, regret and PCS. The pilot covered all 13 nonbase settings. Production completed in 27m39s after the pilot. Each setting includes ten blocks of 20 repetitions per start. The new data cover 5,148,000 histories and 13,384,800 decisions. Including the reused base gives 5,544,000 histories and 14,414,400 decisions. Budget-specific Top2 episodes count separately.

## Independent verification

Run from the repository root with the unpacked production directories.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python first_science/b1/planb_validation/cv200_v1/verify_p3_freeze.py \
  ~/praise/cv200_p3_v1 ~/praise/cv200_p2_v1
```

The [audit](independent_audit.json) checked all 17,550 new NPZ files and 1,200 P2 files against their manifests. It validated charged starts, unique actions within each history, bounds, recommendation scores, PCS, numerical checks and unchanged Random and Balanced paths. It regenerated the 150 WP5h base cases with the pinned engine. The original WP5h file hashes were checked on the host. The independent run used the exact fresh matrix and committed historical and CMMS exports. Maximum absolute scoring discrepancy was 5.56e-17 or less. Original matrices may be supplied via --historical and --cmms.

A separate block09 sample used the runner's original-selector regression routine on 1,755 paths, checking 85,215 actions and 4,563 posterior recommendations. The audit independently reconstructed all seven tables with the P2 verifier's stratified variance arithmetic, including paired prior changes and independent competitor contrasts. Absolute tolerance was 1e-12 (1e-7 for degrees of freedom). Selector replay was sampled. Raw scoring was exhaustive.

## Interpretation

The table counts adaptive KG comparisons on budget-averaged regret across the 42 fixed reference and prior combinations. Lower regret is better. The final three columns use simultaneous 95% Bonferroni intervals across all 336 within-prior contrasts.

| Comparator | Lower point estimate | Lower | Unresolved | Higher |
| --- | ---: | ---: | ---: | ---: |
| Random | 42 | 42 | 0 | 0 |
| Balanced | 42 | 42 | 0 | 0 |
| Informed | 42 | 42 | 0 | 0 |
| Joint KG | 6 | 0 | 39 | 3 |
| Uniform two-stage KG | 42 | 35 | 7 | 0 |
| Joint Top2 | 40 | 29 | 12 | 1 |
| Adaptive Top2 | 40 | 30 | 11 | 1 |
| Uniform two-stage Top2 | 42 | 42 | 0 | 0 |

Joint KG had the lowest point estimate in 35 cells, adaptive KG in five and joint Top2 in two. Both Top2 wins occurred under all_prior_double, which doubles the intercept and factor standard deviations while holding residual noise fixed. On fresh the difference from adaptive KG was unresolved. On CMMS adaptive KG exceeded joint Top2 by 0.000287 (simultaneous interval 0.000095 to 0.000480). Joint KG also beat adaptive KG on CMMS under configuration_double, all_prior_double and mean_low after global adjustment.

For CMMS, adaptive KG regret increased from 0.002406 to 0.003097 under all_prior_double. The paired change was 0.000691 (simultaneous interval 0.000518 to 0.000864 across 351 prior changes). Of the 39 adaptive KG changes, eight reduced regret, twelve increased it and nineteen were unresolved under that adjustment. Preserve the base specification. These retrospective results quantify sensitivity on related fixed settings and finite matrices. They do not establish an optimal prior, equivalence between policies or generalization to independent systems.

See [aggregate](aggregate.csv), [budget curves](curves.csv), [block means](block_means.csv), [numerical audit](audit.csv), [within-prior contrasts](within_prior_contrasts.csv), [paired changes](prior_vs_base_contrasts.csv) and [descriptive ranks](robustness.csv).
