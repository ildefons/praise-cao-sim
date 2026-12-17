# What does structure buy in sequential validation?

Scientific synthesis for PRAISE v0.314 · 17 December 2026 · [Frozen evidence through P5](https://github.com/ildefons/praise-cao-sim/tree/f8f5702ca88aaa8e83ba4a6b3ac59b1197f13ee8/first_science/b1/planb_validation/cv200_v1)

[Whole-paper review, proposed abstract and appendix decisions](whole_paper_review.md)

**Keep the paper centered on how knowledge of operating conditions changes comparative decisions.** A practitioner can use the same descriptors to cover distinct conditions, infer unobserved losses and reason about effects shared by methods. The evidence separates these uses. In particular, lower mean squared error across the candidate methods can still lead to a worse choice under a fixed budget.

The clearest test is scheduling. Joint KG with factor identities reduces average regret by 53.4% relative to exchangeable KG. Using identities only to break acquisition ties already recovers much of that gain. Both approaches reach the illustrative target at 43 evaluations. Forcing a complementary second start, however, spends six more evaluations before KG can act and raises average regret by 11.3%. The timing and purpose of the additional coverage matter.

## 1. Answer the three research questions

### RQ1. Which characteristics create the opportunity?

Repeated factor levels link observations across the catalogue. For example, two graphs can expose a predictor to the same provider world. A controller can encounter several workload patterns on the same cluster configuration. These labels support complementary sampling even before the analyst assigns a magnitude to each factor effect.

The first factor carries much of the observed benefit here. With matched moments and joint KG, world-only or configuration-only covariance improves on exchangeable pooling on historical prediction and CMMS. Fresh is unresolved. The full additive model improves on graph-only or pattern-only covariance on all three. No adjusted full-versus-first-factor interval excludes zero. The pattern-only model even increases CMMS regret relative to exchangeable pooling. Thus a real descriptor can be a poor basis for inference in isolation. The tests do not establish that the second factor is dispensable.

### RQ2. How can the opportunity be exploited?

| Analytical result | Empirical test | Defensible interpretation |
|---|---|---|
| Balance can remove additive contributions from estimation error. Exact recoverability depends on the sampled factor graph and admissible weights. | KG-Balance keeps exchangeable inference and uses factor identities to choose among tied conditions. It improves on exchangeable KG on all three matrices. | Useful coverage can be obtained without fitting factor effects. The sequential heuristic does not guarantee exact balance or test the connectivity theorem. |
| With a common fixed mask, common linear weights and independent identically distributed Gaussian method profiles, expected selection regret depends on target–estimate correlation. Correct posterior estimation aligns the two objectives under those assumptions. | A complementary second start reduces observed estimation MSE on every reference, yet increases CMMS regret. | Adaptive histories and fixed empirical losses fall outside that theorem. The result illustrates the limits of MSE as a policy criterion. It neither falsifies the theorem nor identifies misspecification as the cause. |
| A common environmental effect cancels from a method difference under identical weighting. Unequal observations can disrupt cancellation. | Centered cross-method sharing preserves each method's marginal covariance and the prior covariance of catalogue means. Partial sharing helps, full sharing harms. | How observations update comparisons matters even when prior uncertainty about the targets stays fixed. The experiment varies an assumed dependence, without estimating its true value. |
| Structural utility depends on covariance alignment. Additional restrictions can degrade the decision. | First-factor versus second-factor ablation, weakened off-diagonal covariance, prior sensitivity and excessive sharing all change regret. | Factor identities provide information. Their numerical influence still requires sensitivity analysis. |

Keep the finite-catalogue target explicit throughout. The latent and finite recommendations coincide under the stated constant-row-sum conditions with the appropriate common positive scale. The full cross-method update needs its own justification. Distinguish an algebraic equivalence from numerical checks on recorded trajectories.

### RQ3. How much validation effort is saved?

Separate the effect of knowing factor identities from the effect of replacing a simple allocation policy. The first comparison holds joint KG fixed and varies its covariance. The second changes how evidence is acquired.

| Mean regret × 1,000, original priors | Historical | Fresh | CMMS |
|---|---:|---:|---:|
| Exchangeable KG | 4.450 | 2.169 | 4.901 |
| KG-Balance | 2.811 | 1.938 | 2.465 |
| Structured joint KG | 2.633 | 1.980 | 2.281 |
| Reduction from exchangeable to structured joint KG | 40.8% | 8.7% | 53.4% |

All three joint KG reductions survive adjustment in the original nine-comparison family. Structured joint KG also improves on KG-Balance on CMMS by 0.184 in these units (adjusted interval 0.047 to 0.321). The two prediction contrasts remain unresolved. Because policies generate different histories, these comparisons cannot assign independent percentages of the gain to coverage and inference.

![Mean regret at each tested budget for three uses of structural knowledge](coverage.png)

| First sustained mean regret at most 0.002 | Historical | Fresh | CMMS |
|---|---:|---:|---:|
| Random | 65 | 75 | 100 |
| Balanced | 55 | 70 | 93 |
| Exchangeable KG | 40 | 40 | 64 |
| KG-Balance | 35 | 40 | 43 |
| Structured joint KG | 35 | 40 | 43 |
| Adaptive KG | 35 | 40 | 43 |
| Joint Top2 | 35 | 40 | 50 |

A sustained crossing requires meeting the target at every subsequent tested budget. Against exchangeable KG, structured joint KG saves **5, 0 and 21** evaluations. Against Random it saves **30, 35 and 57**. Against Balanced it saves **20, 30 and 50**. Only the latter two comparisons support the familiar 36–57% range. In fresh prediction, average regret improves yet the crossing stays at 40. At the stricter 0.001 target, exchangeable KG reaches it at 45 and structured joint KG at 55. Retain this counterexample when discussing budget efficiency.

These are descriptive point estimates from the frozen curves. Extending the threshold calculation to the structural controls is a post hoc analysis. No interval for a mean-regret contrast transfers to a threshold crossing. No interpolation, deployment stopping guarantee, wall-clock saving or common utility across loss scales is implied.

## 2. Which conclusions change from v0.314?

| Issue | Evidence at 200 repetitions per start | Revision |
|---|---|---|
| Structural headline | Original application priors retain five of six adjusted additive versus exchangeable improvements. Fresh adaptive KG is unresolved. Under the range prior five of six also improve after adjustment, with fresh joint KG unresolved. | Keep the three original joint effects. State which prior each comparison uses. |
| Coverage control | The old comparison against exchangeable KG was descriptive. The new family supports KG-Balance on all three and resolves the additional structured KG benefit on CMMS. | Promote to the main mechanism test. Distinguish KG-Balance from the standalone Balanced policy. |
| Factor ablations | Earlier 44%, 11%, 57% reductions become 40.8%, 8.7%, 53.4% because the matched full and exchangeable endpoints now reuse the primary data. | Remove the old best-model percentages. Use W, G, full and exchangeable at matched moments. |
| Cross-method covariance | Partial sharing lowers regret by 24.2%, 55.2%, 16.5%. Full sharing raises it by 28.8%, 10.7%, 245.4%. All six adjusted comparisons against zero sharing resolve, up from four. | Elevate the sign reversal into the main argument. Three levels cannot establish the optimal sharing fraction. |
| Allocation | Joint KG improves on Informed and the tested TTTS adaptation on all three. Adaptive KG improves on Top2 in eight of nine adjusted comparisons. Fresh versus joint Top2 remains unresolved. Adaptive Top2 improves on uniform Top2 on all three. | Replace earlier policy tables and figures. Restrict conclusions to the implemented variants. |
| Joint versus adaptive KG | All six primary adjusted comparisons across original and range priors remain unresolved. In the 42 original-grid cells joint KG has the lowest point estimate in 35, adaptive KG in five and joint Top2 in two. | Use joint KG as the established reference policy. Limit the unresolved claim to the primary comparisons. No equivalence or universal winner. |
| Prior sensitivity | Adaptive KG beats the best observed Top2 variant in 14, 13 and 13 of 14 settings, replacing 13, 14 and 13. On CMMS its point estimate trails joint KG in all 14, up from eight. | Preserve unfavorable settings. Compare fixed competitors for inference and use best-of-three ranks only descriptively. |
| Charged starts | Four of nine adjusted contrasts now resolve, up from zero. A random second start harms historical and CMMS performance. Complementary beats random on historical and loses to one start on CMMS. | Retain one common start. Give the estimation–selection example main-text space. |
| Scheduling replication | All nine aggregate regret ranks persist with 360 runs. Joint KG beats adaptive KG by 0.190 in thousandths (adjusted interval 0.049 to 0.332) on this secondary matrix. | Replace the earlier means. The primary and secondary matrices overlap. No test establishes a change in the policy gap between them. |
| Tested budgets | CMMS Balanced moves from 79 to 93. The leading KG crossings stay at 35, 40 and 43. All nine policies now have action histories. | Replace the old curves, crossing tables and six-policy workload restriction. |

## 3. Where the scientific qualifications matter

**More precise estimates can yield a worse choice.** On CMMS, the one-condition start spends six evaluations and the complementary start spends twelve. Over the same thirteen budgets, the latter reduces mean squared error across controller means from 0.007147 to 0.004091 (42.8%), yet regret rises from 0.002281 to 0.002540 (11.3%). The paired regret increase is 0.000258 with adjusted interval [0.000125, 0.000392]. At budget 21 the respective regrets are 0.006056 and 0.008409. At budget 14 the ordering is slightly reversed. Keep the aggregate as the inferential result. MSE and individual checkpoints are descriptive. Initial model variance, realized MSE and regret have different definitions.

**More sharing has two distinct meanings.** Within methods the cell-specific alternative retains 75% of additive off-diagonal covariance. It lowers regret relative to full additive covariance for both KG policies on historical and CMMS, with fresh unresolved. Across methods, changing the centered common component affects inference from other methods. On CMMS the means for zero, half and full sharing are 2.281, 1.904 and 7.879 in thousandths. The nearly identical CMMS means for half sharing and the cell-specific alternative arise from separate interventions. No combined treatment or equivalence comparison was tested.

**A usable prior still has failure modes.** Range-based initialization improves all nine additive KG point estimates, seven after adjustment, while Random and Balanced worsen on all three. Those two policies retain their paths, so the change comes from the terminal decision. Distinguish numerical prior initialization from the choice of initial evaluations. Keep the range rule as an option when calibration is unavailable. Headline comparisons use the original application priors.

Across the original sensitivity grid, adaptive KG beats Random, Balanced and Informed in every cell under adjustment across 336 comparisons. When the intercept and both factor standard deviations double with residual noise fixed, adaptive KG on CMMS trails joint Top2 by 0.000287 [0.000095, 0.000480]. It also trails adaptive Top2 and joint KG there. Fresh shows a small unresolved reversal against joint Top2. The grid contains related settings, including the primary baseline. It cannot supply an empirical probability of success on a new system.

**Correct selection and regret can disagree.** On fresh prediction, joint KG's observed PCS falls from 63.6% under exchangeable pooling to 62.2% under additive pooling while regret falls by 8.7%. Selecting the runner-up can carry little penalty when the gap is small. The fresh best-two gap is 0.000716 and the leading predictor changes between the two prediction matrices. Likewise, balanced-run CMMS has lower PCS and lower regret point estimates for all nine policies. Report both outcomes and reserve confirmatory comparisons for regret.

## 4. Manuscript revision map

Keep the title and three research questions. Use joint KG as a common instrument for studying structure. The main contribution is an explanation of when operating-condition knowledge improves comparative validation.

| Location | Proposed intervention |
|---|---|
| Abstract and introduction | Keep the three joint KG reductions and specify the exchangeable comparator. Add the coverage result and one boundary case. Remove the chronology of exploratory versus precision runs from the abstract. Preserve that history in the methods. |
| Sections 2–3 | Introduce one running example of a shared provider world. Walk from representation through coverage and estimation to method differences. Explain the common-mask assumptions before the regret formula. End with the testable implications in the RQ2 table above. |
| Section 4 | Distinguish the prior over losses, the charged initial observations and the subsequent policy. Explain the centered cross-method construction as a controlled change to off-diagonal blocks. Keep joint KG central and specify both stages of adaptive KG. Retain the exact TTTS adaptation, Top2 budgets and tie conventions in the appendix. |
| Sections 5–6 | Keep candidate portfolios and reference construction. Explain the fresh rank change and the 376 versus 360 scheduling runs before presenting policy results. Label the application-specific and range priors consistently. |
| Section 7.1 | One design with 200 repetitions per first condition. State 2,400 or 4,000 decisions per policy and budget. Explain the 12-checkpoint prediction exception for charged starts. Describe matched streams, budget nesting, reused baselines and multiplicity scopes once. |
| Section 7.2 | Lead with exchangeable KG, KG-Balance and structured KG. Include the factor ablation and the cell-specific check. Keep the independent covariance baseline as a broader control. |
| Section 7.3 | Put the three-panel curve above beside the sustained crossings. Then show the broader nine-policy comparison. Include the charged-start example as a short subsection on how early spending affects later choice. |
| Section 7.4 | Give centered cross-method sharing its own result, with the three levels aligned with the theory figure. Retain the full-sharing deterioration on CMMS. |
| Section 7.5 | Collect acquisition organization, prior sensitivity and replication checks. Include the fresh Top2 exception, CMMS reversal and balanced-run joint KG result. Move detailed ranks and all intervals to the supplement. |
| Discussion and conclusion | Answer the research questions in order. Separate evidence for using factor identities from evidence for any specific covariance magnitude or acquisition organization. State the cost and external-validity boundaries. |
| Appendices and artifacts | Replace every 20- or 5-repetition quantitative replay table, figure, caption and associated prose used as current evidence. Keep deterministic theory examples, separate reference bootstraps and historical provenance. Retire old replay bootstrap intervals unless recomputed for the new paths. Point to immutable commits, scripts, manifests and raw archive availability. |

### Suggested concluding claim

> Across two computing-continuum applications, recurring relationships among operating conditions helped allocate a limited validation budget. Using factor identities to choose complementary conditions improved on exchangeable acquisition in all three reference matrices. Explicit factor-based inference provided an additional supported gain over that coverage strategy in scheduling. The value of structure depended on how it was used. Stronger assumed sharing across methods could increase regret, and spending more of the budget on initial coverage could improve estimation while worsening selection.

### Evidence and statistical boundaries

* P0 verified the original inputs and WP5h evidence. The ten blocks of 20 repetitions per first condition improve precision for acquisition randomness. The two prediction references share methods and operating conditions. The scheduling references overlap. There are two applications, with no independent population sample of systems.
* [Contrast register](contrasts.csv) retains 849 source rows, including reused comparisons. WP5h contributes 87, P1 contributes 27, P2 contributes 15, P3 contributes 687 and P4/P5 contribute 33. These rows are neither independent replications nor a single family. Lower and higher refer to the sign of the specified left-minus-right interval. Unresolved means the interval contains zero. Use the family columns for the original comparisons and the separate 336 and 351 global columns for grid-wide P3 statements. For example, fresh adaptive KG versus adaptive Top2 resolves within P2's nine comparisons but remains unresolved across P3's 336. Report both scopes where relevant.
* [Sustained budgets and workload](budgets.csv) uses the [nine-policy curves](../p2_frozen/curves.csv). A value above 80 marks nonattainment. Blank CMMS columns are outside the workload and prediction-target analysis. [Structural crossings](coverage.csv) extend the same rule to the [P1 curves](../p1_frozen/curves.csv). No new hypothesis tests were performed. The 200-repetition design was consolidated after earlier exploratory outcomes were known.
* At the 0.002 crossing the nominal graph workloads for joint KG are 53,863 and 54,490 trajectories versus 90,963 and 105,016 for Random on historical and fresh prediction. Fresh joint Top2 uses 53,856 at the same 40 evaluations as joint KG. Workload weights per evaluation are 100 for M1, 2,700 for M2 and 1,400 for each remaining method. Counts include initialization. Workload depends on the selected methods and excludes preparation, shared work and runtime variation. No hardware time or energy extrapolation is justified.
* The workload calculation used archived P2 paths for Informed and Top2, plus regenerated WP5h paths for the five reused policies with the exact fresh input and recovered historical export. It checked the mean regret at each crossing against the frozen curve to absolute tolerance 1e-12. Verify final nominal counts with the original WP5h paths before publication. Thresholds themselves use frozen curves directly.

### Reproduction

Run from the repository root with the production Python environment. The plot additionally needs Matplotlib. The first two commands write CSV to standard output. The third rebuilds the structural table and plot beside the script.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
s=first_science/b1/planb_validation/cv200_v1/synthesis
python "$s/register.py" > /tmp/cv200_contrasts.csv
python "$s/budgets.py" ~/praise/cv200_p2_v1 --wp5h ~/praise/wp5h_precision_v1 > /tmp/cv200_budgets.csv
python "$s/coverage.py"
```

Omit --wp5h to use the pinned engine as in the local workload reconstruction. Optional --historical selects the original historical input. The [WP5h contrasts](../../wp5h_precision_v1/frozen_contrasts.csv) and [P1](../p1_frozen/FREEZE.md), [P2](../p2_frozen/FREEZE.md), [P3](../p3_frozen/FREEZE.md) and [P4/P5](../p45_frozen/FREEZE.md) freeze records provide provenance. All proposed manuscript changes remain pending.
