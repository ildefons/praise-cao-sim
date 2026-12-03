# WP5b — recorded KG-Balance and TTTS application replay results

**Source:** PRAISE_Provisional_WP_Results_v0.13.md, sections 14, 15.2 and 15.4 (27 November 2026). Transcribed on 3 December 2026 to support manuscript integration. This is a provenance-preserving summary of the previously reported experiment, not a new execution or a WP5b freeze. The original WP5b_application_v1 and WP5b_evidence_audit_v1 evidence bundles are referenced in that dossier; their raw files and manifests have not been independently recovered or rechecked in this integration.

## Design and reported verification

The two new policies were replayed on the three fixed primary reference matrices with the existing numerical prior settings, common charged initial condition, all initial conditions (20 seeded repetitions each) and thirteen nested budget checkpoints. TTTS uses the original structured finite-target posterior, beta = 0.5, and maximum finite-target variance reduction within the selected method. KG-Balance uses moment-matched exchangeable KG for method allocation and a greedy squared factor-mass imbalance criterion for condition selection; exchangeable inference also supplies its terminal recommendation. It changes condition choice relative to exchangeable KG at the same history, not the method-selection kernel at that history. Subsequent histories need not coincide. The original structured and exchangeable joint-KG values are retained from existing verified archives, not rerun. Policy RNG streams were independent for the new policies.

The dossier records 1,760 new histories, 168,000 archived-cell reveals and 22,880 checkpoints independently reconstructed from revealed prefixes, all passing. It also reports a regression of 880 archived joint-KG trajectories, 78,240 acquisition argmax checks (maximum gap 1.015e-12, tolerance 2e-12) and 11,440 terminal recommendations (all identical, maximum regret error 2.78e-17). PRAISE matrices were reconstructed from consistent recorded cell values and agreed with WP2 reconstructions to 1e-15, but original standalone matrix hashes were not reverified in that replay. CMMS primary.csv was verified against its manifest. These are reported verification results, not checks newly executed here.

## Recorded aggregate mean terminal regret

Units 1e-3, equally weighted across thirteen budgets. Values reproduced at the precision given by the dossier.

| Policy | Historical | Fresh reference | CMMS |
|---|---:|---:|---:|
| Exchangeable joint KG (archived descriptive context) | 4.038 | 2.369 | 5.445 |
| KG-Balance | 2.856 | 2.088 | 2.532 |
| Structured joint KG | 2.847 | 2.212 | 2.168 |
| TTTS | 4.057 | 2.467 | 2.950 |

## Recorded contrasts

New policy minus structured joint KG, units 1e-3. Six contrasts form one Bonferroni family: individual 99.1667% stratified independent-stream Welch-Satterthwaite intervals on per-history mean regret over thirteen budgets, for approximate 95% familywise coverage.

| Policy | Historical | Fresh reference | CMMS |
|---|---|---|---|
| KG-Balance | +0.009 [-0.621,+0.638] | -0.124 [-0.754,+0.507] | +0.363 [-0.054,+0.781] |
| TTTS | +1.209 [+0.519,+1.899] | +0.255 [-0.375,+0.885] | +0.781 [+0.325,+1.238] |

Small differences between subtraction of displayed rounded means and the reported contrasts arise from rounding.

## Interpretation and boundaries

KG-Balance recovers much of the observed advantage of structured versus exchangeable KG descriptively. All three adjusted KG-Balance-versus-structured contrasts include zero; no equivalence or noninferiority margin was specified. There is no controlled inferential contrast against archived exchangeable KG in this supplementary replay, and differing subsequent histories preclude an additive causal decomposition. TTTS has higher regret than structured joint KG in historical prediction and CMMS with adjusted intervals excluding zero; fresh-reference result is inconclusive. This comparison concerns the specified finite-catalogue adaptation, not general KG optimality or state-of-the-art superiority. All results are conditional on three fixed reference matrices from two applications.

The original dossier records that WP4 baseline integration/replay was complete while WP5b final reference-robustness and synthesis review remained open at that checkpoint. Do not treat this summary as a declaration of final WP5b closure. Before submission, recover the original WP5b artifacts and verify the full-precision aggregate table, contrasts, acquisition histories and manifests; include them in the permanent reproducibility release. No original experimental outputs or policies have been changed.
