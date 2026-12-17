# CV200 P4 and P5 | 17 December 2026

The two sensitivity checks use a single runner and evidence archive with separate estimands. The reference campaign is frozen at 234a9c3. Retain the original application priors, tie tolerance, policy IDs, 10 WP5h roots and 20 replicates per first condition per block. Leave the primary experiments and manuscript unchanged pending independent audit. This is a retrospective extension of earlier exploratory work.

## P4. Does a second common condition justify its cost?

Reproduce the WP5e design in manuscript v0.314 with the CV200 streams. The historical design source is WP5e_initialization_v1.zip, SHA-256 `b258685225fdc3ae8a92c9b746067602d5ff3fd5568b2534b6613417accceeba`. Use the historical, fresh and primary CMMS matrices. Joint KG follows each initialization.

* I1 reveals all methods at one common condition.
* I2R then reveals all methods at a second common condition sampled uniformly from all remaining conditions.
* I2C instead restricts the second condition to those differing in both factors.

Enumerate every first condition. Charge every initial observation. Compare only budgets feasible for all three starts, 12 prediction checkpoints from 15 through 80 and all 13 scheduling checkpoints from 14 through 114. Exclude prediction budget 10 even for I1. Pair the second choices by uniform rank in catalogue order using NumPy default_rng with entropy [root, first, replicate, 2026120101, reference index] (historical 0, fresh 1, CMMS 2). Use WP5h joint KG ranks [root, first, replicate, 3, 0] at absolute evaluation indices. These replace the old 20-replicate streams.

Regenerate I1 to recover finite posterior MSE and require exact WP5h agreement on paths and all retained recommendations, regret and PCS. Use the same WP5h latent update and KG score units throughout. For finite posterior means multiply the latent displacement from the prior mean by 1 plus residual variance divided by the common latent covariance row sum. Compute initial finite mean variance directly by conditioning the full covariance including the residual. MSE averages squared finite posterior mean errors across all methods. Report MSE, PCS, factor counts and model variance descriptively. Complementary coverage alone does not establish graph connectivity.

The family comprises I2C minus I2R, I2R minus I1 and I2C minus I1 on each matrix (nine paired contrasts). Total 26,400 histories and 328,800 terminals, including 8,800 baseline histories and 109,600 baseline terminals reproduced for regression. Verify the charged prefix and scores of every path and replay one replicate per first condition, block, reference and initialization through the original coefficient-space selector.

## P5. Does equal run replication change the scheduling conclusions?

Use the WP3a secondary matrix with runs 1 through 3 in each of 120 cells. The primary uses 376 runs and the secondary uses 360. Only eight AIF-Hier cells in the two 2-node configurations can change. Both input CSV hashes were reproduced from the original cmms-benchmark-7D80.zip via wp3a_cmms_replay.py before host execution.

* Primary SHA-256 `882c7d512a957b1ddb40dec4d4fc6d9b429407a94aa2bb0158b7c3003104ea7e`
* Balanced SHA-256 `bef5427b106b6abb9026667286922f0c7264056cfaac3a94e63cfac274b38fb9`

Replay all nine policies with I1 and the original scheduling prior on balanced losses. Recompute both acquisitions and terminal truth. Use the P3 engines, all 13 checkpoints, six nested policies and three budget-specific Top2 policies. Require identical Random and Balanced paths across references. Verify raw scores, checks and paths and sample the original selector for each file in every block. Reuse primary WP5h and P2 histories. Each reference contributes 180,000 histories and 468,000 terminal decisions.

Two separate Bonferroni families apply. Nine paired within-policy differences measure balanced-run minus primary regret, incorporating changes to both the information revealed and the target. Fifteen independent-policy comparisons on the balanced-run reference compare each of joint and adaptive KG to the seven other policies plus adaptive minus joint KG. This reference shares observations with the primary. It provides sensitivity evidence conditional on these two catalogues.

## Inference and execution

Use equally weighted start and budget averages of simple regret, left minus right. Preserve within-path dependence for nested histories and independent budget-specific components for Top2. Use P2 stratified standard errors, Welch-Satterthwaite degrees of freedom, nominal 95% intervals, family-adjusted intervals and block SE diagnostics. No pooled inference across families. Retain unfavorable and unresolved contrasts. No tuning on these outcomes.

Run from the repository root in the praise-cao environment.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
runner=first_science/b1/planb_validation/cv200_v1/p45.py
python "$runner" --selftest && time python "$runner" --pilot --workers 3
```

The runner expects the original WP3a balanced.csv beside primary.csv. Use --balanced for a different location. The P0 checks and P2 verification run before pilot and production. P3 is checked by frozen manifest digest. The pilot writes block00 only and retains its hashes. Require CV200_P45_PILOT_PASS before production.

```bash
time python "$runner" --complete --workers 3 &&
tar -czf ~/praise/CV200_P45_evidence.tar.gz -C ~/praise/cv200_p45_v1 .
```

Resume with the same plan and intact completed blocks. Preserve the output directory and parent archives. Expect 90 P4 and 450 P5 NPZ files, 27 aggregate rows, 345 budget rows, 270 block rows, 33 contrasts and nine initialization summaries. Independent review precedes the freeze.

Local engineering tests exercised all ten blocks, block00 resumption and report generation with recovered historical data, exact fresh and both exact scheduling inputs, regenerated WP5h cases and archived P2 data. These tests are excluded from production evidence.
