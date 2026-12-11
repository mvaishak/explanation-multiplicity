# Phase 3, Stage 5B: outline and evidence plan

November 28, 2026. **STOP 5B.** This amends Part B of the Stage 5 prompt. The writing-style rules, claim-to-evidence requirements, and Part D citation audit still apply. The experimental phase is closed. This document plans the paper; it is not manuscript prose.

## Executive summary

The paper can center on a narrow, measured result: eligible models can make the same binary prediction and assign opposite signs to a baseline-relative Integrated Gradients contribution. In the primary synthetic condition, Interaction has 6.651% conditioned pairwise sign disagreement over the 2 original features. Both prespecified contrasts are +6.651 pp [6.325, 6.976], because Linear and Nuisance each have zero strict original-feature disagreement. They are one numerical finding. A within-Interaction unanimous-prediction subset, a worked pair of eligible models, and a Credit Linear-family result give distinct supporting views.

The Nuisance own-feature result qualifies any simple “stable nuisance explanations” story. Its original-feature result is zero in the primary condition, while IG_z pairwise disagreement is 18.047% on matched conditioned points. That is a different estimand from the 2-original-feature average. The exploratory half-step grid gives 9.562% for Nuisance IG_z, showing substantial dependence on the finite grid. Interaction's original-feature pairwise result changes less across those two tested grids. No grid-convergence or universal-effect claim is proposed.

The [claim-to-evidence table](multiplicity_phase3_stop5b_claims.md) lists each proposed quantitative and mathematical claim, its denominator, uncertainty, artifact field, qualification, and placement. The [12-source literature check](multiplicity_phase3_partb_literature.md) narrows the contribution statement. Laberge et al. already study sign consensus in Rashomon sets, and Brunet et al. show explanation disagreement despite predictive agreement. The paper should make no first-of-kind claim.

## Reporting clarifications from STOP 5A

The [new machine-readable calculation](../results/multiplicity_phase3_p2/part_b_reporting_clarifications.json) reads the existing 100-seed paired CSV and uses a two-sided paired Student t interval with 99 degrees of freedom. The half-step minus quarter-step change in either primary contrast is **+0.248114 pp**, descriptive 95% interval **[+0.056107, +0.440120] pp**. With the quarter-step anchor fixed and points matched under both grids, the change is **+0.227784 pp**, interval **[+0.021948, +0.433621] pp**. These intervals condition on the fixed evaluation panel and do not turn the post-confirmatory grid check into a primary result.

For seed 31001 at the original quarter-step grid, unconditional Nuisance IG_z pairwise disagreement is **2.466442%** on all 8,000 panel rows. The conditioned matched value is **2.755174%** on 7,826 rows. The unconditional eligible set has 6 negative β₃ coefficients among 426 models. The sign-only upper bound from that unconditional mix is **2.777227%**. Prediction conditioning can change the sign mix, so this bound must never be applied to the conditioned value. The existing [IG_z diagnostic](../results/multiplicity_phase3_stop4b_diagnostics/nuisance_attribution_replicates.jsonl) and [eligible-coefficient export](../results/multiplicity_phase3_stop4b_diagnostics/seed31001_gamma2_relative_eligible_coefficients.csv) are the sources.

## Research gap and proposed contribution

Prior work establishes that models with similar performance can disagree in local explanations and attribution signs. [Laberge et al.](https://jmlr.org/papers/volume24/23-0149/23-0149.pdf) study consensus across good models, including attribution sign and a same-gap condition. [Brunet et al.](https://papers.nips.cc/paper_files/paper/2022/file/33201f38001dd381aba2c462051449ba-Paper-Conference.pdf) measure Shapley-based explanation contradictions among approximately equivalent models, including cases with predictive agreement. [Ewald et al.](https://arxiv.org/pdf/2603.15321) study predictive multiplicity and feature-importance variation across model classes. Their methods and outcomes differ from the exact, analytic IG-sign measurements proposed here.

The defensible contribution is a controlled **finite-grid case study** joining four pieces: (1) pairwise and existential strict normalized-IG sign measures after shared-label conditioning; (2) exact comparison of nested Linear, Interaction, and distribution-matched Nuisance candidate grids under class-relative and common caps; (3) an analytic explanation of how the Interaction cross term enters both original-feature attributions, with a verified eligible-model example and a separate Nuisance own-feature check; and (4) measured sensitivity to generator condition, eligibility policy, and one coarser grid. Exact enumeration establishes results for the declared finite candidates, training samples, and evaluation panel. It does not give a continuous-coefficient theorem or a causal attribution interpretation.

The proposed organizing questions are: **Can prediction agreement coexist with opposite attribution signs? Where does that disagreement appear? How do eligibility, generator condition, and discretization change its measured size?** Their final order can change at STOP 5B approval.

## Proposed titles

1. **Attribution Sign Disagreement Among Near-Optimal Finite Classifiers**
2. **When Near-Optimal Classifiers Agree on Predictions but Disagree on Integrated Gradients Signs**
3. **Eligibility and Attribution Sign Disagreement in Nested Finite Classifier Families**

The first is the safest. None claims universal instability, a first result, or a causal effect of informative interactions.

## Section outline and page budget

The working budget is about **8 pages of main text excluding references**, pending course confirmation. It assumes an ICML-style two-column layout and allows one full-width figure. The current `paper/main.tex` uses `icml2026` preprint mode; the cited course brief points to ICML 2024 instructions, but does not settle the required style release.

| Section | Target main-text pages | Planned content |
|---|---:|---|
| Abstract | 0.25 | Write last in Part C. State the exact finite scope, both identical primary contrasts, prediction agreement with opposite signs, the separate Nuisance IG_z result, and the finite-grid, generator, and one-dataset limits. |
| Introduction | 0.75 | Problem of explaining one selected model when several qualify. State the specific research questions and narrow contribution after acknowledging Laberge and Brunet. |
| Related work | 0.70 | Rashomon eligibility; predictive versus explanation multiplicity; Laberge/Brunet/Dong/Ewald; IG. Search and regression-interval papers get only brief context where used. |
| Finite families and eligibility | 0.95 | Three scores; raw/canonical candidate universe; 0-1 training loss, ε and absolute caps; common versus class-relative sets; reference and match rule. State nesting guarantee and Phase 2 cap identity. |
| Attribution and measures | 0.85 | Exact IG formulas, baseline, score-SD normalization, strict sign tolerance, 2-feature pair and existential measures, IG_z separately, and monotonicity limits. |
| Experimental design | 0.80 | Synthetic generator, 100 paired seeds, fixed panel, γ=0/2, Nuisance construction, Credit splits, population-risk cache and numerical check, exploratory half-step. |
| Results | 2.45 | Primary table and unanimous result; eligible worked pair; Nuisance own-feature and predictive ambiguity; γ and cap policies; estimated population and half-step sensitivities; feature-space figure. Keep qualifying facts next to headline values. |
| Discussion and limitations | 0.95 | What the IG mechanism supports; grid-weighting hypothesis marked unverified; training-error eligibility; score/baseline dependence; incomplete complexity control; fixed-panel intervals; Credit and risk precision limits. |
| Conclusion | 0.20 | One measured take-away with finite scope. |
| **Total** | **7.90** | Reference length and permitted appendix length remain unconfirmed. |

The appendix is provisionally **3 to 5 pages**, subject to the course rules. It holds the detailed cap and search records, per-feature and coefficient tables, population-risk integration table, all grid comparisons, validation and verification details, and any figure too dense for the main text. The search audit stays secondary. If it mentions the 579/800 Credit equal-count reversals, the same paragraph or table must give 9.92% Linear and 0.52% Interaction proposal coverage, the 0/800 equal-fraction result at 25%, 20 overlapping splits reused for 40 orders each, and the oracle cap with a free exact reference.

## Planned main-text displays

| Display | Content and source |
|---|---|
| Table 1, primary results | Both prespecified contrasts, L/I/N family means, 95% descriptive interval, n=100, 8,000-point panel and mean matched coverage. `results/multiplicity_phase3_confirm/validation_summary.json`, `primary.*`; `results/multiplicity_phase3_confirm/analysis_summary.json`, `synthetic.2.relative.*`. The caption says the equal numerical contrasts share the same zero comparators. |
| Table 2, Nuisance own feature | Quarter-step IG_z pair and existential values on conditioned matched points, with unconditional values and the half-step comparison kept distinct. `results/multiplicity_phase3_stop4b_diagnostics/nuisance_attribution_replicates.jsonl`; `results/multiplicity_phase3_p2/part_a_summary.json`; `results/multiplicity_phase3_p2/part_b_reporting_clarifications.json`. It will not pool z with x₁/x₂. |
| Table 3, worked example | Seed 31001, row 1, model IDs 34306 and 35804, same prediction, opposing normalized IG₂ signs, factor terms. `results/multiplicity_phase3_stop4b_diagnostics/actual_eligible_model_example.json`. If space is tight, move full precision to the appendix and retain a short main-text reference. |
| Figure 1, one-replicate feature space | Re-layout the existing `results/multiplicity_phase3_p2/figure/seed31001_feature_space_data.npz` to a 2 × 2 full-width figure with panel labels, a shared IG colorbar, and an external legend. Keep selected IDs from `figure/selection_and_checks.json`. The caption names seed 31001, 8,000-point panel, γ=2, quarter-step class-relative eligibility, training-mean baseline, normalized IG, τ=10⁻⁶, shared-label conditioning, red undefined markers, Bayes boundary, and analytic-factor curves. The x₁-attribution horizontal band at low x₂ and x₂-attribution vertical band at low x₁ are **consistent with** sign changes of the corresponding analytic factors in this replicate; they do not establish a general spatial pattern. |

## Planned appendix displays

| Display | Content and source |
|---|---|
| A1, cap-policy decomposition | Phase 2 common gain, tightening loss, residual relative gain, and absolute caps. `results/multiplicity_phase2/paired_summary.csv`; `results/multiplicity_phase2/exact.csv`. |
| A2, eligibility and population-risk table | Same-point 9-set training/population/intersection values, eligible counts, coverage, and narrow γ=2 Linear precision pass. `results/multiplicity_phase3_confirm/analysis_summary.json`; `validation_summary.json`; `risk/manifest.json`. |
| A3, grid sensitivity | Half versus quarter original-feature pair/existential, matched counts, fixed-anchor common-point interval, and Nuisance IG_z. `results/multiplicity_phase3_p2/part_a_summary.json`; `half_step/paired_seed_results.csv`; `part_b_reporting_clarifications.json`. |
| A4, per-feature and signs | Original-feature IG fractions, eligible β sign counts, positive-main restriction, and γ=0 common-cap Nuisance exception. `results/multiplicity_phase3_stop4b_diagnostics/{original_feature_sign_fractions.jsonl,coefficient_sign_counts.csv,positive_main_restriction.csv}`; confirmatory synthetic JSONL. |
| A5, Credit and search audit | Feature-specific Linear and Interaction IG; 579/800 equal-count reversal with both coverage figures; 0/800 equal-fraction result; repeated-order and oracle-cap design. `results/multiplicity_phase3_confirm/credit/replicates.jsonl`; `results/multiplicity_phase2/sampling_summary.csv`; `exact.csv`. |
| A6, reporting/verification record | Candidate count and canonicalization checks, baseline and normalization, separate verifier and its limits, generalization and risk checks. `results/multiplicity_phase3_confirm/validation_summary.json`; `results/multiplicity_phase3_stop4b_diagnostics/separate_verification.json`; `results/multiplicity_phase3_p2/half_step/metadata.json`. |

Every display must be cited in the text. Captions need denominators, units, conditioning, uncertainty and coverage where relevant. The final PDF page and line locations in the claim map belong to STOP 5C.

## Required scientific qualifications

- Strict sign disagreement measures one aspect of explanation multiplicity. Zero does not mean identical explanations.
- IG describes a baseline-relative change in a continuous score. Its signs depend on that score, baseline, score-SD normalization, and tolerance. They are neither causal effects nor probability changes or SHAP values.
- Equal weighting of canonical grid models depends on the declared grid. It is not a posterior or a continuous Rashomon volume. Pairwise disagreement can fall when a set expands. Existential disagreement cannot fall for a nested set at fixed points, label condition, attribution representation, normalization, and tolerance; aggregation over changing matched subsets need not inherit that property.
- Linear and Nuisance original-feature IG is a coefficient times a shared displacement. Interaction allocates its cross term to both original-feature IGs. The observed eligible β signs support the mechanism in this generator. Strong original-feature signals may contribute to those sign restrictions, but their causal role was not isolated. The Credit Linear result rules out a universal Linear-zero claim.
- Nuisance matches added coefficient count, candidate grid, and added-feature marginal distribution. It does not match the interaction's attribution structure or established effective complexity. Its own IG_z result is a different estimand from the original-feature average. The γ=0 common-cap seed 31080 exception must remain visible.
- The paired γ change does not isolate informativeness. Labels, fits, eligible sets, reference labels, and matched points change. The population eligibility sets use Monte Carlo risk estimates. Their γ=2 Linear 99th-percentile panel difference was 0.001994 against a 0.002 limit, a pass margin of 0.29% of the threshold.
- The half-step check is post-confirmatory and compares two finite grids. The Nuisance grid-sensitivity explanation is **unverified**: finer equal-weighted grids may add more eligible small positive and negative nuisance coefficients near zero. The observed existence of IG_z sign instability at both resolutions is supported; its 18.047% quarter-step size is not a general level.
- Synthetic intervals are descriptive and unadjusted over paired seeds, conditional on one evaluation panel. No formal tests were run. Credit splits overlap; its feature-pair rationale cannot be recovered. The separate verification was implemented by the same agent and must be called “separately implemented verification,” not independent external validation.

## Open course and submission requirements

The repository records a short ICML-template paper due December 12, 2026. It does not establish the course-specific template release, exact main-text page limit, reference-page treatment, appendix permission or length, anonymization rule, author list, code/data submission requirements, or required wording/placement of the AI-use disclosure. `paper/main.tex` currently uses `icml2026` preprint style and one named author, with a visible AI-assistance section. The course brief reportedly links ICML 2024 author instructions. These items need the actual course instruction or instructor/TA confirmation before final formatting. The paper's current preprint header should be removed in Part C unless the course calls for it.

## Archive integrity and exact artifact roots

The 239 files in the prior [frozen archive manifest](../results/multiplicity_phase3_stop4b_diagnostics/confirmatory_after_p0p1_sha256.json) still have identical path-by-path SHA-256 hashes. The frozen configuration hash is `66bc17373a0cfd45a5657d9b18f465966b77cac0fdb55cb473819fe06bcb9382`. `shasum -a 256 -c results/multiplicity_phase2/protocol.sha256` passed for all 3 frozen Phase 2 files. A `.DS_Store` exists separately as filesystem metadata. Its hash changed since the Stage 5A after-manifest, while the 239 original files did not; it must not be mistaken for a scientific-output discrepancy. The [Part B before-manifest](../results/multiplicity_phase3_p2/part_b_archive_before_sha256.json), [after-manifest](../results/multiplicity_phase3_p2/part_b_archive_after_sha256.json), and [comparison](../results/multiplicity_phase3_p2/part_b_archive_comparison.json) record 240 files including `.DS_Store` at each check, with no files added, removed, or changed during Part B. All 239 prior scientific files match the frozen manifest.

The principal artifact roots are `results/multiplicity_phase3_confirm/` (frozen), `results/multiplicity_phase3_stop4b_diagnostics/` (accepted diagnostics), `results/multiplicity_phase3_p2/` (post-confirmatory Stage 5A and Part B calculations), and `results/multiplicity_phase2/` (frozen Phase 2 records). The [12-source literature file](multiplicity_phase3_partb_literature.md), [claim map](multiplicity_phase3_stop5b_claims.md), and [Stage 5A report](multiplicity_phase3_p2_results.md) give exact individual paths.

**STOP 5B:** No manuscript text, LaTeX, bibliography, or figure was edited. Part C awaits explicit student approval.
