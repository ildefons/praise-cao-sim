# CV200 P2 evidence freeze (17 December 2026)

**Status: frozen; full independent summary audit and sampled original-selector
replay passed.** Retain all four new P2 policies and all five reused WP5h
comparators without further repetitions or outcome-conditioned selection.
Manuscript baseline v0.314 is unchanged. The P3 scope remains a separate
decision.

## Provenance and archive boundary

- Production executable and protocol: commit
  57f5cd40939268940a2089b1d7b359a10c9685db.
- Production host ran p2.py --selftest, --pilot --workers 3, then
  --complete --workers 3. P0, self-test and production pilot passed.
  Pilot real time 47.885 s; nine remaining blocks plus report 1m38.066s.
- Uploaded raw archive CV200_P2_evidence.tar.gz SHA-256:
  c81dbc9ef853ef7b29b96b16839b5c2bbd7c1a4e11e787e32a2bc1cb9622b857.
  Original host directory: ~/praise/cv200_p2_v1.
- P2 manifest SHA-256:
  41b6eeab48f5d6874778d7c1d4e382eda7540277276c39151be77410195381b3.
- P1 and WP5h parent archive manifest hashes match the frozen records;
  the production P0 reverified all 540 WP5h raw files, original matrix
  hashes, and the 702 archived WP5h curve rows.
- The five production summary CSVs, plan, manifest, and block00 regression
  record (renamed pilot_regression.json) are byte-identical copies.
  The original raw archive remains separately retained by the author
  and in the conversation upload/Library; it is not embedded in GitHub.

## Independent verification

The separate verify_p2_freeze.py audit verifies plan, script, protocol,
pinned sources, P1/WP5h lineage, block file sets and hashes, 1,200 new NPZs,
352,000 new histories, and 457,600 new terminal decisions.
All acquired action IDs are in range and distinct within a history,
charged starts match, recommendation indices and raw terminal scores
(regret and PCS) are valid, recorded numerical audits and counts match.

Additionally, one deterministically selected trajectory from each NPZ
(1,200 paths in total) is reproduced without the P2 vectorized runner
using the original coefficient-space core at the same fixed uniform ranks:
52,850 acquisition actions match exactly and 1,560 terminal recommendations
are within 1e-12 of the minimum posterior mean. This checks sampled paths
rather than independently re-executing all 352,000 histories.

The uploaded P2 archive contains only new raw P2 paths, not the reused
WP5h comparator paths. The audit regenerates 150 reused original-prior
additive comparator blocks with the pinned WP5h engine and recomputes
all 27 aggregate, 351 budget curve, 270 block-mean, 27 audit and 15 contrast
rows. All statistical summaries (including the independent-vs-nested
budget variance calculations and paired prediction-only controlled Top2
contrasts) match with maximum absolute numerical error 3.47e-18,
excluding degrees of freedom (maximum absolute error 7.28e-12).
New recorded numerical errors match the audit table; regenerated comparator
numerical errors are verified to remain below tolerance, not to equal
the production environment's exact floating-point values.

The fresh reference CSV is exact (original SHA-256 verified); historical
and CMMS are the committed recovered exports, for which the maximum
terminal regret reconstruction discrepancies are 5.55e-17 and 2.78e-17.
All PCS values match. Production P0 separately verified the original
source-format hashes and archived WP5h input files. Accordingly, this
is an independent summary reproduction and sampled original-selector audit,
not byte-identical regeneration of all production paths. Differences in
software versions are recorded in independent_audit.json.

Audit reproduction after extracting the raw tarball in a fresh directory:

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python first_science/b1/planb_validation/cv200_v1/verify_p2_freeze.py \
  /path/to/extracted/CV200_P2 --archive /path/to/CV200_P2_evidence.tar.gz --workers 3
```

Optional --historical and --cmms arguments can point to the exact original
source-format files instead of recovered exports, and --fresh can override
the default exact repository CSV.

## Scientific status (conditional on the fixed reference matrices)

Mean terminal simple regret (x 1e-3), uniformly averaged over all starts
and 13 budgets:

| Original policy | Historical | Fresh | CMMS |
|---|---:|---:|---:|
| Random | 7.381 | 3.973 | 8.264 |
| Balanced | 5.091 | 3.421 | 5.382 |
| Informed | 4.993 | 2.802 | 4.365 |
| Joint KG | 2.633 | 1.980 | 2.281 |
| Adaptive KG | 2.637 | 2.051 | 2.406 |
| Uniform KG | 3.711 | 2.223 | 3.928 |
| Joint Top2 | 3.198 | 2.206 | 2.765 |
| Adaptive Top2 | 3.248 | 2.244 | 2.841 |
| Uniform Top2 | 4.439 | 2.540 | 4.571 |

The 15 pre-specified contrasts belong to three Bonferroni-adjusted
families (3, 9, 3). Fourteen adjusted intervals exclude zero:

- Joint KG improves on Informed on all three references: 47.3%, 29.3%,
  and 47.7% lower regret.
- Adaptive KG has lower point-estimate regret than all three Top2 policies
  in every reference. Eight of the nine adjusted contrasts exclude zero; adaptive KG
  minus joint Top2 on fresh is the exception (fresh reduction 7.0%; adjusted
  interval [-3.23e-4, +1.36e-5]). This exception is inconclusive, not
  equivalence, and must remain visible.
- Adaptive Top2 improves on uniform Top2 in all three references
  (26.8%, 11.7%, 37.9% reductions; prediction paired within budget,
  CMMS independent). This supports the value of the condition-selection
  rule in the controlled Top2 comparisons.
- PCS is a separate descriptive endpoint; regret is the primary
  inferential endpoint. No adjusted significance claim based on the
  PCS point estimates is made. Do not equate P2's favorable results
  with external or population generalization.
- The nine-policy table uses the original application prior and additive
  covariance only. The P1 centered-sharing and other structural controls
  remain separate scientific comparisons. The untested cross-family
  comparisons do not support additional superiority claims.

All outcomes are retained, particularly the fresh joint Top2 comparison.
The results describe acquisition randomness on fixed reference loss
matrices, not uncertainty in the construction of those references or
performance on new independent systems. The per-budget Top2 experiments
remain independent histories, not artificially nested trajectories.

**P2 frozen.** Proceed to a separate, explicitly agreed P3 scope before
writing the consolidated manuscript.
