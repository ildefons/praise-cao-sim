# WP5h — results freeze, 3 December 2026

**Status: COMPLETE / FROZEN.** User explicitly approved closure. No more repetitions, seed selection or tuning. Manuscript baseline v0.173 remains unchanged. Executable and protocol pinned at 958e062fa20fc345c8628f662bdb65b62baf2092 and unchanged in this freeze.

## Evidence provenance

Source: user-supplied production transcript `Pasted text(20261203-143902).txt`. Lines 63–76 record selftest and exact WP5f regression of 12 configurations. Lines 626–636 record completion and the primary contrasts. Lines 640–694, 695–782 and 783–837 contain the three CSV tables reproduced verbatim in frozen_aggregate.csv, frozen_contrasts.csv and frozen_audit.csv (newline at EOF). The user reports all ten new blocks completed, 158,400 new trajectories, 2,059,200 terminal decisions. All reference-hash checks and production assertions passed according to the transcript. The separate frozen_summary_audit.json records reconciliation of the 87 contrasts and relative differences against the 54 means and audit totals; it is not a new independent full-trajectory audit.

Original per-budget curves.csv, block_means.csv, block_contrasts.csv, plan.json, manifest.json and complete raw block directories remain at ~/praise/wp5h_precision_v1 on the execution host. They were not supplied in the transcript and have not been independently rehashed here. Retain them unchanged for manuscript figure generation and final reproducibility archive.

## Frozen primary findings

Original-prior additive-minus-exchangeable mean regret reductions (historical, fresh, CMMS): joint KG 40.834%, 8.695%, 53.447%; adaptive KG 36.145%, 7.033%, 52.930%. Five of six contrasts exclude zero after prespecified nine-contrast family adjustment; fresh adaptive contrast is inconclusive after adjustment. All three original-prior and all three generic-prior adaptive-minus-joint adjusted intervals include zero. Neither superiority nor equivalence is established. Use the high-precision estimates as the primary source for overlapping comparisons; retain earlier blocks as separate historical sensitivity evidence, not silently combined or replaced.

Historical adaptive additive-minus-exchangeable contrast, units 1e-3: original -1.659 (nominal interval [-2.271,-1.047]), WP5f -0.469 ([-1.027,+0.091]), WP5h -1.493 ([-1.677,-1.308]); WP5h adjusted interval [-1.754,-1.232]. This addresses the Monte Carlo precision concern; no formal interval-coverage validation is claimed. Block-to-analytical standard error ratios across all 87 contrasts: median 0.969, mean 0.939, range 0.396–1.431. Ten-block diagnostic is noisy; no clear systematic underestimation apparent.

All nine additive KG point estimates improve under generic range initialization, seven with adjusted intervals excluding zero; Random and Balanced deteriorate on all three references with adjusted intervals excluding zero. Historical generic-prior joint and adaptive improvements are inconclusive. The primary evidence remains conditional on three fixed reference matrices; the experiment reduces acquisition-randomization uncertainty, not domain generalization or physical reference uncertainty. Other supplementary studies (including WP5g, TTTS, KG-Balance, Informed, Top2, factor ablation and fourteen-setting prior grid) remain their original separate blocks. No new experiments authorized or needed for WP5h.

## Next manuscript consolidation

Use WP5h for overlapping structural comparisons, joint/adaptive comparisons, and range-prior claims; disclose original 20-repeat estimates and the precision audit; revise abstract, Section 7, discussion and conclusion accordingly. Update budget curves only after recovering the actual curves.csv. No manuscript changes made in this freeze.
