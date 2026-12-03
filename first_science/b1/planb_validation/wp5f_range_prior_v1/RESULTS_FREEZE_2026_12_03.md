# WP5f — three-reference range-only prior results freeze (v1)

**Date: 3 December 2026. Status: FROZEN / COMPLETE, explicitly approved by the user.** This supersedes the preliminary two-reference status in RESULTS.md, which is retained unchanged as a historical record. The original experimental protocol and code are unchanged. Manuscript v0.167 and the pending three textual revisions remain unapplied; manuscript integration is a separate step. No additional WP5f runs or tuning are required.

## Executed evidence and provenance

- Executed source commit: 861541a5f5d289bcff56c367ceb4cb2a684025b0, branch praise-identifiability-feasibility. User log confirms fast-forward, successful replay and independent audit.
- Original frozen input hashes enforced by replay.py: historical 0b58b7b6ff7489aec169a36c88a166fdb75b88e5089f14b1a610721581bb314d; fresh 5c81f50af9fad98596f0eac17ec3e9afc7848661acf476740af48663119606a3; CMMS 882c7d512a957b1ddb40dec4d4fc6d9b429407a94aa2bb0158b7c3003104ea7e. The user used the original frozen CMMS primary.csv, not the preliminary reconstruction. Reported run passed these programmatic checks.
- Full output retained locally in ~/praise/wp5f_range_prior_v1. Preserve all original output bytes, manifest.json, curves.csv, audit.csv, per-case NPZ paths/recommendations/regrets/PCS, aggregate.csv, contrasts.csv and independent_audit.json; do not overwrite. The repository snapshots below are extracted from the user-supplied terminal output, not byte-for-byte copies of the original files; line endings may differ.
- [Complete aggregate table](frozen_aggregate.csv): 42 rows (all policies/covariance configurations and priors across the three references), including PCS. [Complete contrast table](frozen_contrasts.csv): 45 rows with nominal intervals. [Audit record](frozen_independent_audit.json): all 42 configurations passed.
- 12,320 trajectories, 160,160 terminal checks, 54,768 sampled acquisition score/feasibility checks, zero regret reconstruction error, zero near-tie argmin discrepancies. Exact RNG choices were not independently reproduced. The local output manifest and raw NPZ hashes have not been independently rechecked in this chat; the reported audit verified manifest-listed outputs. No new physical experiments.

## Fixed initialization rule

For a theoretically bounded loss [L,U], range R=U-L, set the common prior intercept mean (L+U)/2 and all four standard deviations (intercept, first factor, second factor and residual) to R/sqrt(48). Factor means zero. Independent Gaussian components, with marginal loss variance R^2/12 (uniform-range reference variance). Equal allocation of variance is a heuristic choice, not implied by the loss bounds and not calibrated. Both applications use [0,1] and identical parameters. The additive structural descriptors remain supplied; this is range-only numerical initialization, not absence of structural knowledge. The Gaussian working distribution is not bounded. No prior fitted to complete outcomes in WP5f. New matched streams for the baseline/generic comparisons; original primary experiments remain untouched.

## Results: generic versus baseline

Adaptive two-stage KG, aggregate mean regret and paired contrast with nominal 95% limits, units 1e-3. Reduction relative to original heuristic prior.

| Reference | Baseline | Generic | Reduction | Difference / low / high |
|---|---:|---:|---:|---|
| historical | 3.214 | 2.597 | 19.2% | -0.617 / -1.017 / -0.208 |
| fresh | 2.047 | 1.527 | 25.4% | -0.521 / -0.854 / -0.217 |
| cmms | 2.507 | 1.830 | 27.0% | -0.677 / -0.905 / -0.445 |

All nine additive KG point estimates improve; eight of nine nominal intervals exclude zero (historical joint KG inconclusive). Random and Balanced worsen in point estimate on all three references; historical/fresh increases have nominal intervals excluding zero, CMMS increases are inconclusive. Random and Balanced action paths are identical across priors (audited), hence these differences arise from terminal recommendations. This is not a causal isolation of individual hyperparameters. Under the generic prior adaptive KG has lower aggregate regret than Random and Balanced on all three references with nominal intervals excluding zero; adaptive versus uniform KG has lower point estimates on all three, but only CMMS excludes zero. Adaptive versus joint KG is inconclusive on all three. No universal policy superiority.

## Results: structure with uncalibrated numerical settings

Generic additive versus moment-matched exchangeable, units 1e-3. Negative contrast favors additive.

| Reference | Policy | Exchangeable | Additive | Reduction | Difference / low / high |
|---|---|---:|---:|---:|---|
| historical | kg_one_step | 3.083 | 2.468 | 19.9% | -0.615 / -0.885 / -0.370 |
| historical | kg_two_stage_adaptive | 2.975 | 2.597 | 12.7% | -0.378 / -0.610 / -0.162 |
| fresh | kg_one_step | 1.725 | 1.565 | 9.2% | -0.159 / -0.420 / 0.107 |
| fresh | kg_two_stage_adaptive | 1.583 | 1.527 | 3.5% | -0.056 / -0.267 / 0.176 |
| cmms | kg_one_step | 4.279 | 1.779 | 58.4% | -2.499 / -2.877 / -2.120 |
| cmms | kg_two_stage_adaptive | 4.224 | 1.830 | 56.7% | -2.395 / -2.791 / -1.990 |

The factor-specific advantage persists in historical prediction and CMMS for both KG policies; fresh-reference differences remain inconclusive. Matching marginal and catalogue-average variance controls generic pooling, not all differences in the covariance geometry. The results support the usefulness of qualitative factor structure even without precise numerical calibration in these examples, not a guarantee of structural benefit. The fresh prediction matrix remains a difficult near-tie case.

## Scientific boundaries and manuscript integration

This is a retrospective robustness extension, specified before its new acquisition replay but after previous application results were known. The two prediction matrices are not independent application families; there are two applications, three fixed reference matrices. Intervals describe conditional policy-randomization variation, use matched start/repetition strata (same streams across priors/covariances for a given policy; independent streams across policies), are nominal and not multiplicity adjusted. They do not measure deployment-population uncertainty. No general optimality or calibrated uncertainty claim; no assertion that Random/Balanced benefit, or that adaptive KG is universally best.

Retain the original heuristic priors, prior-sensitivity battery, existing primary evidence and all unfavorable results. The range-only rule is a practical starting heuristic supported by supplementary evidence, not a replacement primary prior. Proposed later manuscript integration: Section 4.1 initialization rule; Section 5.5 original prior provenance and pointer to robustness analysis; concise sensitivity result in main text and full numerical tables in Appendix D. Keep the three pending v0.167 corrections (compliance query, seven models, prior provenance) for the next agreed manuscript revision. No change to frozen WP1/WP2/WP3/WP5 evidence.
