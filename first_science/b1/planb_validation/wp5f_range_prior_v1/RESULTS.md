# WP5f — preliminary two-reference results

Mean terminal regret (all 13 budgets, initial conditions, repetitions), units 1e-3. Baseline is a new matched replay, not the previously published baseline trace.

| Policy/model | Fresh original | Fresh generic | CMMS original | CMMS generic |
|---|---:|---:|---:|---:|
| Random/additive | 4.672365 | 6.224850 | 8.254154 | 8.559727 |
| Balanced/additive | 3.541787 | 4.267338 | 5.466451 | 5.610288 |
| Joint KG/additive | 1.953842 | 1.565433 | 2.076799 | 1.779191 |
| Adaptive KG/additive | 2.047274 | 1.526646 | 2.506704 | 1.829618 |
| Uniform KG/additive | 2.161125 | 1.684032 | 3.843060 | 3.033252 |
| Joint KG/exchangeable | 2.056324 | 1.724557 | 5.064988 | 4.278603 |
| Adaptive KG/exchangeable | 2.316339 | 1.582829 | 5.116658 | 4.224492 |

## Primary contrasts

Generic minus original adaptive KG: fresh -0.520628 [-0.853801, -0.216932], CMMS -0.677085 [-0.905295, -0.445167]. Relative aggregate reductions 25.4% and 27.0%. All three additive KG variants improve in both references with nominal intervals excluding zero; Random and Balanced do not improve in point estimate. Same random/balanced action paths across priors, so their difference is purely from recommendation estimation.

Generic additive minus moment-matched exchangeable: fresh joint -0.159124 [-0.420268,+0.107094]; adaptive -0.056183 [-0.267019,+0.175972]. CMMS joint -2.499412 [-2.877174,-2.120301]; adaptive -2.394873 [-2.790733,-1.990432]. The strong CMMS structural advantage persists without quantitative domain-specific calibration. Fresh structural contrasts remain inconclusive, and adaptive vs uniform is also inconclusive in fresh under the generic rule. Adaptive vs joint remains inconclusive in both. All intervals conditional and nominal, not multiplicity adjusted.

The generic prior was defined before the new replay, but after previous application results were known. No independent prospective validation. Retain the original priors, existing results and sensitivity analysis; do not promote the generic rule to a new primary baseline based on these results. Complete historical reference before deciding how to integrate.
