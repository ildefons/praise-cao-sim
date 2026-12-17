# CV200 P4 and P5 | 17 December 2026

**Accepted and frozen.** Production revision `e78b5756da5506497c335b4b87520a45c2d92bda`. The [protocol](../P45_PROTOCOL.md) and [plan](plan.json) specify separate questions and three multiplicity families. The host completed the remaining blocks and reporting in 1m51s after the pilot. Keep the raw archive and parents externally.

| Evidence | SHA-256 |
| --- | --- |
| CV200_P45_evidence.tar.gz | `0bdfea481a4ad87c26ba7d37a30da8c65a6cea3fc574857d99c85c93546003f6` |
| manifest.json | `060debafd935e53b973ea1653da82b1d9133bd949450c3b477f00bf279bb0a06` |

## P4. A second charged condition

Mean regret in thousandths of loss, averaged over 12 prediction budgets (excluding 10) or 13 scheduling budgets. I1 uses one common condition, I2R adds a random distinct condition and I2C adds a condition differing in both factors. All three use joint KG thereafter.

| Reference | I1 | I2R | I2C | I2C minus I1, adjusted 95% interval |
| --- | ---: | ---: | ---: | ---: |
| Historical | 1.774 | 2.048 | 1.864 | 0.089 [−0.103, 0.282] |
| Fresh | 1.601 | 1.692 | 1.591 | −0.010 [−0.164, 0.144] |
| CMMS | 2.281 | 2.636 | 2.540 | 0.258 [0.125, 0.392] |

Four of nine paired contrasts exclude zero after Bonferroni adjustment. Random second starts increase regret on historical and CMMS. Complementary starts improve on random second starts on historical, yet increase regret relative to I1 on CMMS. The remaining five are unresolved. Retain I1 as the default. These comparisons do not establish equivalence or optimality.

I2C reduces model-based initial variance relative to I2R by 21.1%, 20.3% and 12.3% in table order. Separately, I2C has the lowest observed budget-averaged estimation MSE on each matrix. On CMMS, MSE falls from 0.007147 to 0.004091 relative to I1 (42.8%) while regret rises 11.3%. Spending six additional evaluations on common coverage leaves six fewer adaptive choices at each budget. The results illustrate why estimation accuracy alone cannot determine selection quality. MSE and variance are descriptive.

## P5. Equal replication in scheduling

All nine policies retain their observed mean-regret order when the reference uses the first three runs in every cell. Each column uses its own losses for acquisition and terminal scoring. Values are in thousandths of loss.

| Policy | Primary | Balanced runs |
| --- | ---: | ---: |
| Joint KG | 2.281 | 2.208 |
| Adaptive KG | 2.406 | 2.398 |
| Joint Top2 | 2.765 | 2.758 |
| Adaptive Top2 | 2.841 | 2.796 |
| Uniform KG | 3.928 | 3.902 |
| Informed | 4.365 | 4.344 |
| Uniform Top2 | 4.571 | 4.477 |
| Balanced | 5.382 | 5.314 |
| Random | 8.264 | 8.142 |

On balanced runs both leading KG policies outperform all seven other policies. Adaptive minus joint KG is 0.190 [0.049, 0.332], also favoring joint KG after adjustment across the 15 allocation comparisons. The corresponding primary comparison in P3 was unresolved under its adjustment. No interaction test was specified. The two references share 360 observations.

All nine regret point estimates decrease and all nine probabilities of correct selection decrease. Five paired regret shifts exclude zero after adjustment across nine policies (Random, Balanced, joint KG, adaptive Top2 and uniform Top2). The reference changes the target as well as the observations. These shifts cannot be attributed solely to improved decisions.

## Audit and reproduction

The host verified original inputs. The [independent verifier](../verify_p45_freeze.py) uses the committed historical export by default, the exact fresh input and both CMMS matrices rebuilt from the benchmark ZIP. Supply --historical for the original historical CSV. From the repository root, with the original archive unpacked and the ZIP path set, run

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python first_science/b1/planb_validation/cv200_v1/verify_p45_freeze.py \
  ~/praise/cv200_p45_v1 ~/praise/cv200_p2_v1 "$CMMS_ZIP"
```

All 90 P4 and 450 P5 files passed integrity checks. Separate finite-vector conditioning checked every P4 joint KG action after initialization and all 796,800 P4 and balanced-run P5 terminal decisions. P5 original selector replay sampled one path per file. A separate comparison with the pre-production local run matched paths, recommendations and PCS in all 540 files. The audit regenerated WP5h comparator cases and read the matching P2 files. P4 includes 109,600 reproduced I1 terminals. P5 includes 468,000 reused primary terminals. The combined 1,264,800 entries therefore include 687,200 new decisions beyond the earlier baselines.

See the [audit](independent_audit.json), [aggregate](aggregate.csv), [curves](curves.csv), [blocks](block_means.csv), [initialization diagnostics](initialization.csv) and [contrasts](contrasts.csv). Uncertainty is conditional on the fixed references. Preserve earlier exploratory results separately. The manuscript remains unchanged.
