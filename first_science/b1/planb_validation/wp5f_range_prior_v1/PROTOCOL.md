# WP5f — Range-only generic prior initialization (v1)

Date: 3 December 2026. Baseline manuscript v0.167; pending manuscript edits remain unapplied.

## Fixed hypothesis and design

A common range-only prior may provide a useful practitioner default without complete-matrix calibration. This is a new retrospective robustness extension, not independent confirmation. The rule was specified before running any acquisition replay in this extension. Prior results on these benchmark families were already known.

For bounded losses [L,U], R=U-L, set m0=(L+U)/2 and tau_alpha=tau_w=tau_g=sigma=R/sqrt(48). Each of the four independent additive components contributes R^2/48 to the marginal variance of a condition-level loss; the total R^2/12 matches the variance of a uniform distribution on the loss range. This is an equal-component, moment-based heuristic, not a bounded Gaussian likelihood or a unique range-implied covariance. Both applications have L=0,U=1. The factor identities and full crossed catalogues remain known. No loss-dependent selection or adjustment of this rule is permitted.

## Reference, policies, and comparisons

Historical and fresh PRAISE: seven methods, 12 conditions, budgets 10,15,20,25,30,35,40,45,55,65,70,75,80. Baseline (tau_alpha,tau_w,tau_g,sigma,m0)=(.12,.07,.045,.055,.17). CMMS: six methods, 20 conditions, 376-run primary reference, budgets 14,21,29,36,43,50,57,64,79,93,100,107,114. Baseline (.20,.12,.08,.09,.50).

Use all initial conditions and 20 repeats per condition; one common initial condition across methods, charged to the budget. Six nested comparisons per prior: Random, Balanced, joint KG, adaptive two-stage KG, uniform two-stage KG, plus moment-matched exchangeable joint KG. Also run moment-matched exchangeable adaptive KG (seven configurations total). Use the same terminal posterior mean rule, no repeated acquisition, same latent/finite ranking equivalence, same budget grid. Exchangeable has identical marginal latent variance and catalogue-average variance; same residual and mean. No change to original experiments, no top-two schedule retuning, no new physical evaluations. New replay root 20261203; identical streams across prior and covariance settings for a given policy and start/repetition. Independent streams between policies. The new baseline replays are for paired within-extension comparison, not replacements for published baseline results.

Primary endpoint: equally weighted mean simple regret over budgets, starts and repeats. Report every setting, PCS, per-budget means, generic-minus-baseline for same policy (paired conditional strata), generic adaptive-minus-Random/Balanced/uniform, and generic structured-minus-exchangeable for joint/adaptive KG. Report stratified paired bootstrap intervals across start/repetition indices, conditional on the fixed catalogue, nominal 95%, descriptive, not multiplicity adjusted. No preselected winning rule or claim of equivalence; report reversals and absolute differences. No pooling across loss scales. Positive evidence would support a practical starting heuristic only; not calibrated uncertainty, not universal competitiveness. An incomplete historical replay cannot be presented as a three-reference result.
