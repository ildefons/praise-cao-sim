# WP5f range-only prior replay — v1

**FROZEN / COMPLETE (3 December 2026):** See [RESULTS_FREEZE_2026_12_03.md](RESULTS_FREEZE_2026_12_03.md) for the completed three-reference experiment and audit. The original instructions and preliminary evidence below are retained for provenance. No additional run required.

3 December 2026. **Partial execution: fresh-reference prediction and CMMS completed; historical prediction pending the original frozen historical CSV.** No manuscript changes. PROTOCOL.md records the fixed rule and comparisons specified before acquisition replay. The generic prior is not an empirically calibrated distribution or a replacement for the existing sensitivity study.

## Run from the repository

Activate the existing praise-cao conda environment. From the repository root:

```bash
cd first_science/b1/planb_validation/wp5f_range_prior_v1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
H="$HOME/praise/planb_b1_fixed_budget_v1/seven_method_matrix.csv"
C="$HOME/praise/wp3a_cmms_2026_11_27_v1/reference/primary.csv"
F="../results/b0001_original_policies_v1/01_baseline/seven_method_matrix.csv"
sha256sum "$H" "$C" "$F"
python replay.py --historical "$H" --cmms "$C" --fresh "$F" --out "$HOME/praise/wp5f_range_prior_v1" --workers 4
python audit_results.py "$HOME/praise/wp5f_range_prior_v1" --historical "$H" --cmms "$C" --fresh "$F"
```

All three files must match the frozen SHA-256 values in replay.py. Expected: 14 x (240+240+400) x 13 = 160,160 terminal decisions. All outputs are written outside the repo. No overwrite; use a new output directory if one exists. To run historical only, use --only historical and omit --fresh and --cmms. This yields 43,680 terminal decisions. If the historical file has moved, locate it with find "$HOME/praise" -name seven_method_matrix.csv -exec sha256sum {} + and match the expected hash.

## Input provenance

- Historical: original matrix, SHA-256 0b58b7b6ff7489aec169a36c88a166fdb75b88e5089f14b1a610721581bb314d. Exact bytes not accessible during the initial two-reference replay.
- Fresh: repository matrix at F above; SHA-256 5c81f50af9fad98596f0eac17ec3e9afc7848661acf476740af48663119606a3.
- CMMS: prefer original frozen reference/primary.csv, SHA-256 882c7d512a957b1ddb40dec4d4fc6d9b429407a94aa2bb0158b7c3003104ea7e. The earlier preliminary two-reference replay used a reconstruction from the hash-verified canonical upstream paper_data/all_clusters_merged.csv (Daniel-Wang23333/cmms-benchmark, blob 09bcc868566fc6684e314c6e0d68ffcd84965957; SHA-256 e6c2a7bb5231c267f1974cefde6bb745bf5bf7f98ba1df7eb612707d92c57038). 376 eligible runs, 120 cells. make_inputs.py recreates the exact preliminary fresh and reconstructed CMMS matrices. The latter is numerically equivalent up to floating rounding, not byte-identical to frozen primary.csv. Reconstructed SHA-256 07f11ff87d3c54912d5116d740493c51c80f7592f696db5b2c6ecbff36aa1caf. If reproducing the preliminary replay rather than using original matrices, run python make_inputs.py, then use default --fresh and --cmms paths.

## Executed evidence

RESULTS.md summarizes the preliminary two-reference replay. All 8,960 trajectories and 116,480 terminal decisions were audited with zero regret errors and 42,504 sampled acquisition score/feasibility checks. New common random streams across priors/covariances; not the old archived trajectories. Exact RNG choices were not independently reproduced. Full preliminary trajectory archives were supplied separately, not committed. All intervals are nominal 95% stratified episode-bootstrap intervals conditional on the fixed matrices, not simultaneous confidence intervals or independent-world uncertainty. For across-policy comparisons, pairing is by initial-condition/repetition index, not identical streams. Do not infer optimum prior, equivalence, or universal dominance. The main 14-setting experiments and primary prior remain unchanged. The historical replay is required before claiming three-reference coverage.
