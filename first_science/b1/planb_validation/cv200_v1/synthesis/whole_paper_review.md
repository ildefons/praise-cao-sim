# When does better evidence lead to a better method choice?

**Whole-paper review of PRAISE v0.314 · 17 December 2026**  
For discussion before editing. [Scientific synthesis and numerical register](README.md) · [Frozen campaign](../README.md)

## Editorial decision

Keep the title and the three research questions. Change the order in which the reader encounters the evidence. The paper opens with the cost of choosing a method, then spends much of its analytical development on estimating one method's mean. A reader needs to see early why these objectives sometimes agree and sometimes diverge.

Use one question to connect the sections. **If a researcher knows which conditions share a provider world or cluster configuration, what should that knowledge change about the next evaluation and the final choice?**

Give three answers in sequence. Identities can guide coverage without estimating effect sizes. They can change the relative weight of observations. Shared effects across methods can influence comparisons when the methods have been evaluated under different conditions. For each answer, show the circumstances in which it ceases to help. Keep KG as an established way to act on those beliefs.

## Proposed abstract

> Choosing a predictor or controller for a computing environment can require evaluating every candidate under many operating conditions. Some conditions share a provider, a service graph or a cluster configuration. We study when these relationships can reduce the effort required to select one method with low average loss across a fixed catalogue. For crossed additive models, we characterize when balanced coverage minimizes estimation error and when observations on a subset suffice to recover the catalogue mean in the absence of residual variation. We also identify when structural weighting leaves method rankings unchanged. We evaluate these ideas by replaying sequential decisions on two simulation references for composed-service prediction and one physical-testbed reference for edge scheduling. With joint Knowledge Gradient held fixed, modeling factor identities reduced budget-averaged selection regret by 40.8%, 8.7% and 53.4%, respectively, relative to a model that pools conditions exchangeably. All three comparisons remained supported after multiplicity adjustment. Using the same identities solely to guide coverage also reduced regret on all three references. In scheduling, however, requiring a second complementary condition for every controller reduced mean squared estimation error by 42.8% while increasing regret by 11.3%. These results show why validation designs should be assessed by the decisions they support as well as by the accuracy of their estimates.

The abstract gives one controlled gain and one limitation. The percentages refer to different contrasts. The first three compare covariance models under the original priors. The last two compare charged starts under the same structured policy. MSE is descriptive. Keep the 200 repetitions per start in the design summary. If space is tight, drop the two MSE/regret percentages before dropping the comparator or the scope.

## A result already in the paper deserves to move forward

Appendix A.3 gives a stronger and more useful statement than the current main text's observation that unequal weights are necessary for a ranking change. With the common prior mean, positive catalogue covariance row sum and the same fixed observations for each method, structured and exchangeable inference agree on the ranking **for every possible set of observed values** precisely when the observed covariance submatrix has equal row sums. On the crossed grid this means that the variance-weighted sum of the two observed level counts is constant over observed cells.

**Suggested insertion in §3.3**

> Consider evaluating every method at the same two operating conditions. Under the crossed additive model the two losses have equal marginal variance. Their covariance is the same in either direction, so the two rows of the observed covariance matrix have equal sums. Both observations consequently receive equal weight. Learning that the two conditions share a provider world may change the uncertainty of the estimate and the value of evaluating a third condition, even though it cannot change the current ranking relative to exchangeable inference. With three observations, one can share a world with the second and a graph with the third. The first observation then overlaps with both others and can receive less weight.

For instance, take (P1, PAR), (P1, PARSEQ), (P3, PAR) under the original prediction prior. Normalizing the three posterior weights by their sum gives 0.199, 0.371 and 0.429 in that order. Show these as relative contributions, since the posterior also shrinks toward the prior. One or two observations ensure equal weights here. Three observations allow a difference without guaranteeing it.

**What P4 tests.** At the end of each common start, the two covariance models must agree on rankings given that start. Different initial conditions can still produce different rankings. P4 changes which losses are available and how many adaptive choices remain. It does not isolate a reweighting benefit at initialization. I checked the charged prefixes of all 26,400 P4 histories and all distinct masks they use. Each prediction reference covers 12 singletons, 66 unrestricted pairs and 36 complementary pairs. Scheduling covers 20, 190 and 120. All passed. These checks cover initialization only.

## Two examples that separate the objectives

| Question | Fixed observations, fresh prediction | Sequential evaluations, scheduling |
|---|---|---|
| What changes? | Exchangeable to additive inference, with the same eleven conditions per predictor | One common start to two complementary starts, with joint KG and the same total budgets |
| What improves? | MAE on the omitted cell falls from 0.079800 to 0.074133 | MSE across estimated controller means falls from 0.007147 to 0.004091 |
| What worsens? | Correct choices fall from 11/12 to 6/12. Mean regret rises from 0.000060 to 0.000358 | Mean regret rises from 0.002281 to 0.002540. The adjusted interval for the increase is [0.000125, 0.000392] |
| What can we infer? | Exhaustive description of twelve overlapping omissions on one matrix | Paired inference over acquisition randomness on one fixed matrix. The MSE comparison is descriptive |

In the fresh example, each incorrect choice picks the runner-up. The gap is only about 0.000716. This explains how a large PCS change can coexist with a small absolute loss penalty. The eleven-condition example predates this synthesis in E.1. The mask-specific MAEs and regrets above are additional descriptive calculations. Do not equate held-out cell MAE with MSE of catalogue means, or either with regret. Do not use the fixed-mask Gaussian identity as a prediction for these realized matrices or for adaptive paths.

## Main-text interventions

| Location in v0.314 | Concrete change |
|---|---|
| Title, author block and keywords, p. 1 | Retain the current title, authors and affiliations. Consider replacing “adaptive testing” with “ranking and selection” for discoverability. Keep the version notice in the working copy only. |
| Introduction, pp. 1–3 | Open with the decision to recommend one controller across 20 conditions. Six controllers give 120 cells, each requiring a bundle of measurements. Ask what to learn next after testing every controller once. Introduce the predictor example second. Replace the three-step preamble and repeated RQ paraphrases with a brief contribution paragraph. |
| Related work, pp. 3–4 | Retain the closest comparisons to ranking and selection, contextual selection, racing and per-set comparison. Organize by what is selected, what an evaluation reveals and what is shared across conditions. Explicitly credit established KG. Avoid novelty claims about sequential allocation itself. |
| §2, pp. 4–5 | Keep Figure 1. Use one concrete example in both branches. A different cluster and workload enlarge coverage. A repeated cluster informs a loss at an unseen workload under the model. End with the controller overload example to motivate cancellation. Remove the second generic description of a validation catalogue. |
| §3.1, pp. 5–7 | Define the true catalogue mean, the final recommendation, regret and PCS together. Write PCS as the probability of choosing any minimizer. Introduce the assumed covariance M and the evaluation covariance T before the weight formula. Keep the correct-mean assumption visible. Move Table 1's untested geometries to A.2 if length is constrained. |
| §3.2, pp. 7–8 | Separate exact feature calibration, exact marginal balance and noiseless recovery. Show the difference in a two-row example below. Say explicitly that recovery may require signed weights. Keep the residual-error warning. |
| §3.3–3.4, pp. 8–10 | Promote the row-sum criterion and three-cell example. Explain why multiplying all centered estimates by a positive constant changes MSE while preserving ranking. Present the misspecification inequality as an MSE test. Close with the shared-effect term and three short decision rules, each with a condition of applicability. |
| §4.1, pp. 10–12 | Put the charged observation contract before the first update. Identify the realized finite mean as the decision target. State the independent-method setting explicitly in Proposition 1, whose proof conditions on a method's own observations. Describe range-based and application-specific priors side by side. Keep the original application prior clearly identified as the headline comparison. |
| §4.2, pp. 12–14 | At line 454 replace “closest competitor” with “best other method according to the current posterior means”. For a method that trails several others, the closest in absolute distance may be the wrong competitor. Introduce joint, adaptive and uniform KG together before discussing cross-method covariance. Explain centering before the covariance diagram. |
| §4.3–4.4, pp. 14–16 | Make one small policy table showing what chooses the method, what chooses the condition, whether the budget is needed and what is held fixed. Keep KG-Balance adjacent to exchangeable KG. Separate Balanced from KG-Balance and adaptive two-stage KG from joint KG, which also adapts. Move detailed challenger and fallback logic to C. |
| §5, pp. 16–18 | Retain the seven-method portfolio, provider-information boundary, exclusion of world P2 before predictor comparison, 555 points per cell and the frozen predictions shared by both references. Move detailed reconstruction settings and weighting mechanics to a supplement if space is needed. State why changing the reference can change the winner. |
| §6, pp. 18–19 | Mirror §5 in the order decision, portfolio, factors, loss, run aggregation, prior. Explain that the selected object is a controller family with condition-specific training where applicable. Keep the Raw SLO denominator and skipped-work limitation. Show 376 and 360 next to their replication rules. Neither is the number of replay repetitions. |
| §7, pp. 20–27 | Use a single 200-repetition design, then organize by coverage and inference, budget and charged starts, sharing across methods, and robustness. Move variance-component derivations and the family registry to a statistical appendix. Give the primary paired comparison and its uncertainty in the main text. See the [numerical synthesis](README.md) for all comparison scopes. |
| §8, pp. 27–28 | Answer each RQ with one finding and its limiting case. Explain why the two examples above can coexist with lower average regret under joint KG. Separate uncertainty about random acquisition from reference uncertainty and transfer. Avoid reprinting the results section in prose. |
| §9 and artifacts, pp. 28–29 | End with a decision rule and a boundary. Replace chronology with an inventory of code, data, frozen summaries and externally held raw files. Use the actual release status. Keep the planned permanent deposit separate from current access. |

### Two thresholds worth stating in the applications

| Per method | First possible exact marginal balance | Fewest cells permitting noiseless additive recovery |
|---|---:|---:|
| Prediction, 3 × 4 | 12 | 6 |
| Scheduling, 5 × 4 | 20 | 8 |

Counts on the right require a spanning connected design here. They are per-method existence results. They give no six- or eight-evaluation stopping rule for the entire portfolio. A third, separate quantity is the empirical budget at which a policy meets a chosen regret target.

### Proposed opening and closing

**Opening.** Choosing a scheduling controller for a heterogeneous edge system can require testing six controller families under twenty operating conditions. A full comparison then requires 120 controller–condition evaluations, each potentially involving several hardware runs. Suppose each controller has been evaluated under the same first condition. Should the next evaluation test a promising controller under a different workload, change the cluster configuration, or gather comparable evidence about a close competitor? The answer depends on what the observed conditions tell us about the remaining ones and on which uncertainties could change the final recommendation.

**Closing.** In these two applications, knowing which operating conditions shared a factor helped choose informative evaluations even when the inference model treated conditions exchangeably. Modeling those relationships explicitly yielded an additional supported gain over coverage alone in scheduling. More extensive initial coverage and stronger assumptions about sharing across methods could also increase regret. For a fixed validation budget, the practical question is which remaining uncertainty could change the choice of method and how much a new evaluation can reduce it.

## Appendix decisions

Use current labels during revision. Retain the logic of A–C. Rebuild D–F around distinct scientific questions. Add a short statistics and reproducibility section, either as G or as a separately indexed supplement.

| Current location | Disposition and checks |
|---|---|
| A.1, pp. 33–34 | Retain the proofs and crossed example. Define the two factor variances u and z locally. Distinguish minimum-risk posterior weights from exactly calibrated weights. The 495 four-cell masks reproduce random-coverage MSEs 1.27028 and 1.11838, and minima 0.70131 and 0.56747, in thousandths. Of the 924 six-cell masks, the 90 most balanced reproduce the 72/18 split and MSEs 0.280000/0.293335. Add a small connected/disconnected drawing with identical degree counts rather than another paragraph of algebra. |
| A.2 | Keep other geometries as analytic extensions and state that empirical results concern complete crossed catalogues. Do not frame the two applications as validation of continuous, nested or interaction models. |
| A.3 | Keep the derivations for comparative regret, positive rescaling and the equal-row-sum criterion. Move the criterion's consequence into §3.3. State explicitly that a zero-variance estimator has undefined correlation and needs separate tie handling. |
| A.4 | Keep the shared-gap calculation and identify the estimated versus true gap explicitly. The seven-method diagnostic uses common masks and independent method-specific contributions after cancellation. Recomputed values for exchangeable, correct-marginal and differential inference are 2.573, 2.720, 2.573 with sharing and 3.583, 2.986, 2.986 without, in thousandths. Do not read this as a prediction of which adaptive sharing level wins. |
| B, pp. 36–37 | Retain the positive affine mapping and the expected-improvement derivation. Separate exact order preservation from implementation details. Multiplication by a positive constant preserves exact maximizers. An absolute numerical tie tolerance must also be scaled to preserve every near-tie set. State which score units each implementation uses. Distinguish the independent-model proof from the joint finite update in E.4. |
| C, p. 37 | Retain Top2 phases and exhaustion rules, TTTS challenger safeguards, and the two-stage equations. Add a short table of policy IDs or link to code. Six policies use nested histories. Three Top2 variants restart for each budget. Adaptive and uniform Top2 share ranks in prediction but use independent streams in CMMS. |
| D.1–D.4, pp. 38–40 | Retain the two parameter grids after checking SD versus variance labels. Replace the old 234-row wording with 351 base curve rows across three references, including 234 for prediction. Random and Balanced paths are prior invariant even when recommendations change. Replace Tables 11, 12 and 14 using P3 or move the full budget breakdown to data. Report 336 within-setting contrasts and 351 paired changes separately. Keep the CMMS doubled-prior reversal and the fresh unresolved reversal. |
| D.5, pp. 40–41 | Preserve the verified range results. This is a separate numerical prior comparison outside the original 14-setting grid. Remove repetition-history prose. Name the fresh exception separately for each prior. |
| E.1, pp. 41–42 | Keep Table 18. I reproduced all eight MAEs and the fresh 11-condition PCS values by enumerating 4,094 nonempty proper masks per prediction matrix. This study has no acquisition repetitions. It supplies the cleanest fixed-observation counterexample in the manuscript. |
| E.2 | Retain the 200-repetition covariance comparisons. Label the cell-specific variant as shrinking off-diagonal covariance by 25% at fixed marginal variance. Only the exchangeable control also matches the variance of the catalogue mean by design among the A/C/D alternatives to B. |
| E.3, pp. 42–43 | Retain the moment-matching construction. All eight rows of Table 20 reproduce. State that the residual column combines diagonal components in the total loss covariance. Rebuild Table 21 using P1. The four-model comparison comprises 35,200 histories and 457,600 checkpoints including reused baselines. Unify F here with B in the main covariance table. |
| E.3, end | **Withdraw the claim that the common-mask diagnostic misses all three sequential winners.** The old text gives W, D and F as the diagnostic winners. P1 now gives F, F and F by point estimate among those four models. The CMMS choices therefore coincide. The old 8/12 and 9/12 directional counts also need a fresh reconciliation before reuse. Archive the five-repetition exploratory selector separately. It supplies no 200-repetition selector conclusion. |
| E.4, p. 44 | Keep the positive-semidefinite argument, posterior updating and lower-envelope integration. Explain that full sharing covers centered factor effects only. Replace the old 2,640-path production description, audit counts and 20-repetition baseline attribution. The comparison now includes 26,400 histories and 343,200 terminals, including the reused zero-sharing baseline. Preserve both harmful and beneficial outcomes. |
| E.5, p. 44 | Replace the former all-inconclusive pilot. Use the three starts, costs, variance and MSE definitions and P4 intervals. Omit prediction budget 10 for all three starts. The 26,400 histories yield 328,800 decisions. The new audit checks 2,232,000 post-initialization KG actions. Cross-reference the one- and two-observation result in §3.3. |
| F.1, pp. 45–46 | Replace the old nine-policy graphic and Table 22 from P2. Retire the earlier contrast tables as primary evidence. Preserve the original family definitions for any retained contrast. P2's adaptive versus joint Top2 on fresh is unresolved. P5 concerns the secondary scheduling matrix, so it cannot replace a missing primary contrast. |
| F.2–F.3, pp. 46–48 | Regenerate Tables 25–28 from the [checkpoint calculations](budgets.csv). Use the same threshold through all remaining tested budgets. Include all nine policies in prediction workload. Confirm the regenerated WP5h workload totals against original paths before publication. Replace any old threshold bootstrap with a matching analysis or report descriptive results only. Add the structural comparator alongside Random and Balanced. |
| New statistical supplement | Explain start stratification, independent budget-specific components, paired differences, Welch–Satterthwaite intervals and multiplicity. Identify 87 as WP5h's scope only. The 849 rows in the register reuse comparisons. Keep the original scopes and separate the two P3 grid adjustments. Include P5 reference construction and the policy order under both references. |

## Figures, tables and submission hygiene

* **Figures 1–3.** Retain the conceptual split in Figure 1. Make the same named condition recognizable in Figure 2 and the three-cell illustration. In Figure 3 distinguish prior marginal blocks from cross-method blocks by labels as well as color. Introduce the preserved target covariance before the diagram. Figure 3 is schematic for four methods.
* **Figure 4.** The current external PDF shows the historical 20-repetition comparison. Replace it at source. Lead the main evaluation with the [three-policy comparison](coverage.png), and leave the full nine-policy curves in F with identifiable line styles, labeled axes and a readable legend. Use a shared or explicitly marked panel-specific vertical scale. Show 0.002 as illustrative.
* **Tables 1–9.** Keep the portfolio in Table 2. Correct Table 3 to 2,400 or 4,000 decisions per policy per tested budget. Retain verified Tables 4–5 with cleaner captions. Rebuild Tables 6, 8 and 9. Either extend Table 7 to the nine policies or use it for the direct budget comparison and place the full numeric results in F. Avoid two aggregate tables presenting the same five policies.
* **Tables 10–28.** Preserve parameter definitions separately from outcomes. Tables 10, 13 and 20 describe models. Tables 15–19 have different origins and do not require wholesale replacement. Tables 11, 12, 14 and 21–28 require regeneration, relocation or retirement as above.
* **References and artifacts.** The current source has 95 distinct labels, no duplicate labels or unresolved internal reference keys and 48 bibliography keys, all cited. Twelve keys start with “praise”. Consolidate repeated repository citations into an artifact index while retaining primary data and methodological citations. These checks cover source consistency only. External citation content, persistent release and access permissions remain separate checks.
* **Source package.** The ZIP includes main.tex, the external regret PDF, a historical table file and extensive internal revision notes. The historical table file is not included by main.tex. Keep the working history in the project archive and exclude it from the eventual clean submission bundle. Remove the interim banner and tracked-change machinery only during clean export.
* **Pending register.** The v0.314 register carries 29 S07 changes, one S08 change and two S09 edits. Do not apply old line-based replacements after reorganization. Supersede S07's old experiment labels, rewrite S08 against actual artifact access and carry the two consistent minimizer-set definitions in S09 into the next review. Preserve the implementation's numerical regret tolerance in the protocol.
* **Terminology.** Reserve “method” for a predictor or controller, “policy” for choosing evaluations and “recommendation” for the final method choice. Keep “application prior”, “range prior” and “charged start” distinct. Use “condition” in general sections, then give application-specific factor names. Replace “closest competitor” and “predictors” where the general rule includes controllers. Use one name for structured joint KG across all tables.

## Suggested revision sequence

1. Lock definitions, prior labels, family membership, source tables and the theory-to-experiment map. Retire superseded claims in the source register.
2. Revise §§2–4 together with A–C. Check the three-cell example, tie convention, scope of Proposition 1 and figure labels.
3. Align §§5–6 and rebuild §§7–8 together with D–F and the statistical supplement. Verify every displayed number against the reference and the correct comparator. Keep the protocols and audit trail available.
4. Rewrite the opening, abstract and conclusion against the final evidence. Compile and inspect the complete clean PDF. Validate artifact links and citations before release.

## Review scope and reproducibility

Reviewed the 48-page PDF, Overleaf source package and pending edit register for v0.314 against the [CV200 synthesis](README.md). The source SHA-256 is `db8130237189527d91f6fe1dd9fa7cac10e67de077977d40eeb12b2dbc4ffeeb`. The checks below are targeted numerical and editorial checks. They do not constitute a formal verification of every proof or external source. The historical numerical checks use the committed recovered export. Fresh prediction and primary CMMS use the exact reference inputs.

From the repository root in the project environment, run

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
s=first_science/b1/planb_validation/cv200_v1/synthesis
python "$s/appendix_check.py"
python "$s/start_check.py" ~/praise/cv200_p45_v1 ~/praise/wp3a_cmms_2026_11_27_v1/reference/primary.csv
```

[Appendix computations](appendix_check.py) · [Initialization check](start_check.py) · [Contrast register](contrasts.csv) · [Thresholds for structural controls](coverage.csv)
