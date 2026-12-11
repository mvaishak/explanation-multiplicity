# Phase 3 confirmatory results, STOP 4

November 27, 2026. The approved Stage 4 integration, 100 paired synthetic replicates, and 20 archived Credit splits were completed. This is the experimental handoff for student review. The manuscript was not revised, and the overall research project is not declared complete.

## 1. Executive summary and frozen identity

The two prespecified γ = 2, class-relative headline contrasts both equal **+6.651 percentage points** of shared-label-conditioned pairwise strict Integrated Gradients (IG) sign disagreement on matched evaluation points. The unadjusted descriptive 95% Student t interval is **[6.325, 6.976] pp** for each, over 100 independent training seeds. Interaction averaged 6.651%; Linear and independently generated Nuisance each averaged 0.000%. Every paired contrast was positive. This equality of the two contrasts is an observed result, not a substitution of one endpoint for another.

The frozen [configuration](../multiplicity_pilot/phase3_config.json) SHA-256 is `66bc17373a0cfd45a5657d9b18f465966b77cac0fdb55cb473819fe06bcb9382`. It specifies training seeds 31001–31100, evaluation seed 31101 and 8,000 points, integration seeds 31201/31301 and 400,000 rows each, γ ∈ {0,2}, no corruption, n_train = n_validation = 400, ρ = .25, signal (1.5,1), prevalence .5, quarter-step radius-8 grid, 2 pp allowance, τ = 10⁻⁶ after score-SD normalization, training-feature-mean baseline, training-selected Linear-label anchor, and equal weight on x₁/x₂. Credit uses archived split seeds 29401–29420. No design setting was selected after seeing the confirmatory outcomes.

## 2. Commands and safeguards

Commands executed from the repository root with `OPENBLAS_NUM_THREADS=1`:

```bash
uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt python -m pytest tests/test_multiplicity_phase3.py -q
uv run --no-project --python 3.13.7 --with-requirements requirements.txt --with-requirements multiplicity_pilot/requirements.txt --with pandas --with folktables python -m pytest -q
shasum -a 256 -c results/multiplicity_phase2/protocol.sha256
python3 -m compileall -q multiplicity_pilot/phase3.py multiplicity_pilot/phase3_risk.py multiplicity_pilot/phase3_run.py multiplicity_pilot/phase3_cli.py
git diff --check
uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt python -m multiplicity_pilot.phase3_cli risk --stage confirm --n 400000 --out results/multiplicity_phase3_confirm/risk
uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt python -m multiplicity_pilot.phase3_cli synthetic --stage confirm --replicates 100 --risk-dir results/multiplicity_phase3_confirm/risk --out results/multiplicity_phase3_confirm/synthetic
uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt python -m multiplicity_pilot.phase3_cli credit --stage confirm --out results/multiplicity_phase3_confirm/credit
uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt python -m multiplicity_pilot.phase3_validate
```

The risk builder and synthetic loader now reject the wrong stage, integration seeds or size, grid radius, γ conditions, noise, generator parameters, source identity, candidate identity or count, file hash, frozen configuration hash, and failed numerical precision. A pilot cache is explicitly rejected by a confirmatory run. The CLI reads the approved runtime settings from the frozen JSON and checks their fixed implementation conventions. Risk construction and every replicate record carry the configuration hash; synthetic records also carry the exact risk manifest hash and six cache keys. The loader validates both γ caches before any training replicate is evaluated. Targeted regression tests first failed on the missing stage-aware loader API, then passed after implementation. The full repository suite passed 73/73 before execution.

## 3. Confirmatory population-risk integration

The independent panels passed all three frozen checks for each of six family-by-γ cells: optimum difference ≤ .001, candidate-risk absolute-difference p99 ≤ .002, and eligible-set symmetric difference ≤ 5% of union. The combined risk is the per-candidate average of the two approved panels. The 99th-percentile difference for γ = 2 Linear, .001994, is close to its .002 limit. These are numerical-stability checks, not a guarantee of exact population eligibility.

| γ | Family | Panel optima | Optimum Δ | Risk Δ p99 / max | Eligible symmetric Δ / union | Near threshold / switches | Combined optimum / threshold / eligible |
|---:|---|---|---:|---:|---:|---:|---:|
| 0 | Linear | .221745 / .222077 | .000331 | .001860 / .002110 | 0 / 0.00% | 19 / 0 | .221911 / .241911 / 144 |
| 0 | Interaction | .221745 / .222077 | .000331 | .001776 / .002495 | 14 / 1.02% | 338 / 14 | .221911 / .241911 / 1,365 |
| 0 | Nuisance | .221745 / .222077 | .000331 | .001940 / .002872 | 11 / 1.66% | 182 / 11 | .221911 / .241911 / 657 |
| 2 | Linear | .265317 / .265519 | .000203 | .001994 / .002196 | 3 / 2.14% | 32 / 3 | .265420 / .285420 / 138 |
| 2 | Interaction | .227922 / .228017 | .000094 | .001948 / .002745 | 7 / 1.46% | 194 / 7 | .227969 / .247969 / 473 |
| 2 | Nuisance | .265317 / .265519 | .000203 | .001825 / .002277 | 13 / 2.03% | 206 / 13 | .265420 / .285420 / 635 |

The independent validation artifact contains exact values and both panel thresholds. [Candidate differences](../results/multiplicity_phase3_confirm/risk/candidate_differences.csv.gz) contains every candidate's panel estimates, absolute difference, combined estimate, threshold adjacency, and membership-switch indicator. The risk [manifest](../results/multiplicity_phase3_confirm/risk/manifest.json) hash is `4122ad919c5b962f2dd65c5baf01af3a71de8c658d518fd2c3e0a0a30ea5d150`.

## 4. Complete execution matrix and primary outcomes

| Run | γ | Families | Eligibility | Records | Status |
|---|---:|---|---|---:|---|
| Synthetic primary and paired control | 2 and 0 | Linear, Interaction, Nuisance | Class-relative training | 100 per γ | Complete |
| Cap-policy analysis | 2 and 0 | Same | Common training cap | Same fits | Complete |
| Population robustness | 2 and 0 | Same | Estimated population and training ∩ population | Same fits | Complete |
| IG, existential, near-zero, ambiguity and conditioning views | 2 and 0 | Same | All above | Same fits | Complete |
| Within-family unanimous predictions | 2 and 0 | Same | All above | Same fits | Complete |
| Credit focused illustration | Observed data | Linear, Interaction | Class-relative and common training | 20 archived splits | Complete |
| Archived search audit | Phase 2 | Linear, Interaction | Archived | No new run | Preserved |

The primary metric averages x₁ and x₂ equally within each matched point and then averages points within a replicate. The contrast is taken within each seed before averaging 100 differences. No formal hypothesis test was conducted.

| Prespecified contrast | Family means, % | Paired mean, pp | Descriptive 95% CI, pp | Replicate distribution, pp (min / Q1 / median / Q3 / max) | Positive / zero / negative |
|---|---|---:|---|---|---|
| Interaction − Linear | 6.651 − 0.000 | +6.651 | [6.325, 6.976] | 3.389 / 5.560 / 6.484 / 7.767 / 10.610 | 100 / 0 / 0 |
| Interaction − Nuisance | 6.651 − 0.000 | +6.651 | [6.325, 6.976] | 3.389 / 5.560 / 6.484 / 7.767 / 10.610 | 100 / 0 / 0 |

Matched coverage averaged **97.765%** (min 92.0%, max 100%), or 7,821.21 of 8,000 points per replicate on average. Across the 100 γ = 2 replicates, the anchor-conditioned Interaction subset was empty at 17,879 replicate-points and singleton at 4,015; Linear and Nuisance had zero empty or singleton points. No primary replicate had zero or below-10% coverage. Mean near-zero attribution fractions on the matched conditioned set were Linear .0202%, Interaction .0015%, and Nuisance .0072%. Interaction's per-feature pair means were 4.421% for x₁ and 8.881% for x₂; the two original features are equally weighted in the headline.

## 5. Supporting multiplicity and controls

At γ = 2 under class-relative eligibility, mean predictive ambiguity was 27.00% Linear, 35.05% Interaction, and 34.39% Nuisance. Thus Nuisance increased predictive ambiguity over Linear without inducing any strict original-feature IG sign disagreement in this primary configuration. Interaction's conditioned existential explanation disagreement was 26.76%, versus 6.651% pairwise; existential asks whether any opposite signs exist and can saturate. The γ = 2 common-cap Interaction existential value reached 50.43% while pairwise was 8.99%. Full-panel unconditional pair means were 0%, 7.361%, 0%; on the matched panel without label conditioning, 0%, 7.295%, 0%. The conditioned Interaction value was 6.651%.

Within each family, points where all eligible models agreed on the prediction still showed Interaction explanation disagreement: γ = 2 class-relative unanimous-point pair mean 6.952% and existential 27.06%, over a mean 5,195.78 unanimous points per 8,000. Linear and Nuisance unanimous-point pair means were zero. This family-specific unanimous subset is distinct from the shared Linear-label-conditioned matched subset.

The γ = 0 control had class-relative conditioned pair means 0%, **1.127%**, 0% for Linear/Interaction/Nuisance; Interaction's existential value was 16.68%. The paired γ = 2 minus γ = 0 contrast increased by 5.524 pp on average, but ranged from −1.307 to +10.267 pp across seeds. The nonzero γ = 0 result is a negative control qualification: the Interaction family can produce IG sign multiplicity even when the generator's true interaction coefficient is zero.

### Informative structure, nuisance capacity, and cap mechanics

| γ | Mean optimum training errors L / I / N (of 400) | Mean absolute class-relative caps L / I / N | Mean eligible counts L / I / N, relative | Mean eligible counts L / I / N, common | Mean ambiguity %, relative L / I / N | Mean ambiguity %, common L / I / N |
|---:|---|---|---|---|---|---|
| 0 | 84.47 / 82.76 / 83.19 | 92.47 / 90.76 / 91.19 | 76.23 / 452.50 / 266.30 | 76.23 / 701.66 / 389.09 | 29.05 / 35.08 / 36.66 | 29.05 / 39.62 / 39.99 |
| 2 | 101.25 / 84.85 / 100.03 | 109.25 / 92.85 / 108.03 | 79.80 / 192.02 / 259.07 | 79.80 / 2,356.27 / 373.69 | 27.00 / 35.05 / 34.39 | 27.00 / 69.22 / 37.48 |

At γ = 2, the common-cap ambiguity gain over Linear was +42.22 pp for Interaction and +10.48 pp for Nuisance. For Interaction the gain decomposes into about +34.17 pp from common rather than relative cap and +8.06 pp from the relative-cap class comparison. For Nuisance the corresponding terms are about +3.09 and +7.39 pp. These are accounting decompositions; nonnegative common-cap gains follow finite-class embedding. Matched distributions and equal augmented candidate counts do not fully isolate model capacity. The large γ = 2 Interaction optimum improvement is consistent with informative structure; residual ambiguity also reflects flexibility and the eligibility rule.

### Population-risk eligibility

Using the fixed training-selected Linear anchor, γ = 2 class-relative training / estimated population / intersection sets yielded mean eligible counts L/I/N of 79.80/192.02/259.07, 138/473/635, and 66.46/129.54/185.97. Intersection retention relative to training was therefore about 83.3%/67.5%/71.8% using ratios of mean counts; per-replicate retention varies. Their own matched coverages were 97.765%/98.417%/96.721%. On the common nine-set matched points (96.721% mean coverage), conditioned pair means for Interaction were **6.709% / 7.515% / 5.946%**; Linear and Nuisance remained zero. Population-set ambiguity percentages under γ = 2 were 30.59/39.85/36.83; intersection-set values were 22.64/29.25/28.37. The population cache's independent-panel differences quantify numerical uncertainty; paired descriptive intervals across seeds quantify training-replicate variability conditional on this fixed cache and evaluation panel. They are separate uncertainty sources.

At γ = 0, corresponding own matched coverages were 99.997%/99.956%/99.944%, and on the common matched points Interaction pair means were 1.127%/1.017%/.662% for training/population/intersection. The population-risk set uses Monte Carlo estimates and must not be called exactly population eligible.

### Credit and archived search

All 20 archived Credit splits produced focused Linear/Interaction results, with 100% matched coverage. Mean optimum training errors were equal at 3,249.9 of 18,000, so both mean absolute caps were 3,609.9. Mean eligible counts were 86.45 and 876.10. Relative-cap predictive ambiguity was 21.65% and 26.10%; conditioned pair IG disagreement was **15.04%** and **21.61%**, respectively, a descriptive +6.58 pp split-level contrast. The first-feature pair means were 0% for Linear and .214% for Interaction; the second-feature means were 30.07% and 43.01%. Credit's existential metrics were near saturation: 49.99% and 57.85% after equal-feature averaging. Common and relative sets coincide here because the class optima are equal. These overlapping splits are one dataset's supporting illustration, not 20 independent external confirmations. Credit validation filtering was not run because its threshold has not been approved.

The [Phase 2 search audit](multiplicity_phase2_results.md) remains unchanged. At equal counts of 100, 400, and 1,600 proposals, Credit ambiguity-order reversals were 453/800, 579/800, and 702/800; equal 25% class coverage gave 0/800. The 800 order-level comparisons reuse 20 splits and are descriptive, not 800 independent trials. Uniform proposals were without replacement, class orders independently randomized, budgets nested within order, exact cap and reference fixed, and acceptance filtered by eligibility. At 400 proposals, finite-universe coverage was 400/4,034 = 9.92% for Linear and 400/76,256 = .52% for Interaction, before eligibility filtering. No new search was run.

## 6. Optional prespecified diagnostics

After mandatory validation, the single zero-vector baseline sensitivity was run over the same 100 γ = 2 seeds, fitted candidate sets, score-SD normalizers, anchor, and evaluation panel. Its two mean contrasts were **6.662 pp**, versus 6.651 pp under the frozen training-mean baseline; matched coverage was unchanged at 97.765%. This does not change the primary analysis. An unconditioned original-feature coefficient-sign diagnostic gave mean pair probabilities of (0, 0) for Linear, (.000208, .003055) for Interaction, and (0, 0) for Nuisance. It is a separate coefficient metric, not a replacement for IG. The large gap between Interaction's small raw coefficient-sign disagreement and its IG result is consistent with the interaction contribution along the integration path. No optional Credit filter, new dataset, grid, family, attribution method, or search algorithm was introduced.

## 7. Independent validation, resources, and artifacts

The independent [validator](../multiplicity_pilot/phase3_validate.py) passed. It checked exactly 100 distinct approved synthetic seeds per γ, 200 synthetic records, 20 approved Credit split records, no pilot seeds in aggregates, exact evaluation/integration seeds, candidate counts 4,034/76,256/76,256, empirical cap membership, population and intersection counts, common-cap ambiguity ordering and decomposition, matched denominators, empty/singleton counts, pairwise range [0,.5], equal-feature aggregation, per-seed contrasts, descriptive t intervals, metadata/cache identity, and all six risk precision checks recomputed from panel arrays. Six representative γ/family cases (20 candidates × 30 points each) matched direct per-model sign and conditioning loops. The three Phase 2 protocol files passed their archived SHA-256 check; the original Phase 2 artifacts were preserved. No failed numerical invariant was suppressed. The first validation-log command wrapper encountered zsh's read-only `status` variable after the validator itself ran; the corrected wrapper was rerun with exit code 0. [Validation summary](../results/multiplicity_phase3_confirm/validation_summary.json) and [log](../results/multiplicity_phase3_confirm/validation.log) preserve the result.

Measured risk integration: 136.80 s and 138.45 MB peak process RSS. Synthetic: 225.35 s and 521.33 MB. Credit: 69.84 s and 342.72 MB. The commands overlapped for part of synthetic and Credit execution, so these process times must not be added as elapsed wall time. Current output storage is about 158.47 MB: risk 17.06 MB including candidate diagnostics, synthetic 132.29 MB, Credit 8.94 MB. The machine-readable [synthetic records](../results/multiplicity_phase3_confirm/synthetic/replicates.jsonl), [Credit records](../results/multiplicity_phase3_confirm/credit/replicates.jsonl), [analysis summary](../results/multiplicity_phase3_confirm/analysis_summary.json), [zero-baseline summary](../results/multiplicity_phase3_confirm/zero_baseline_summary.json), and [coefficient diagnostic](../results/multiplicity_phase3_confirm/coefficient_diagnostic_summary.json) are the principal audit artifacts. Per-replicate NPZ arrays and run metadata are in the sibling synthetic and Credit directories.

## 8. Comparison with Phase 2, limits, and proposed interpretation

Phase 2 established that cap choice can strongly change predictive ambiguity and that a positive class-relative ambiguity gain at γ = 2 survived its selected quarter-step setting; it left some zero-tolerance and discrepancy contrasts unresolved. Phase 3 adds a distinct explanation endpoint, a nuisance extension, estimated population-risk eligibility, and a focused Credit explanation illustration. The Phase 3 γ = 2 relative predictive ambiguity gain for Interaction over Linear is +8.06 pp on these fresh seeds, while the explanation contrast is +6.65 pp. Direct numerical comparison to Phase 2's 20-seed tables is descriptive because this phase uses fresh seeds and a different endpoint, and no new search experiments were performed.

**Experimental evidence:** In this frozen finite grammar and generator, Interaction has substantial strict IG sign disagreement even among eligible models that share a prediction, while Linear and Nuisance have none for the original features under the primary policy. The γ = 0 control has a smaller but nonzero Interaction value. Estimated population-risk and intersection eligibility retain the qualitative pattern. Credit also shows explanation disagreement, including within Linear, with near-saturated existential values. The zero-vector baseline check changes the synthetic primary mean by only +.012 pp.

**Proposed interpretation for student review:** Organize the revised manuscript around (1) prediction agreement coexisting with opposing original-feature attribution signs, quantified by the pairwise metric and its denominator; (2) the informative-interaction versus matched-distribution nuisance contrast together with the γ = 0 qualification; and (3) how training-cap and estimated population eligibility change the size, but not the observed direction, of the synthetic explanation pattern. Credit can serve as a bounded external illustration. This is an interpretation proposal, not additional experimental evidence.

Limits remain: a finite coefficient grid and one synthetic generator; one fixed 8,000-point evaluation panel; Monte Carlo rather than exact population eligibility, with a near-limit γ = 2 Linear p99 precision result; observational ambiguity between informative structure, flexibility, and eligibility mechanics; an IG-sign metric sensitive to model representation, score normalization, baseline, and τ; overlapping Credit splits from one dataset; and no causal claim about feature importance. The zero γ = 0 value is not universal, and the Credit Linear nonzero result rules out generalizing the synthetic Linear zero across settings. No formal tests or simultaneous intervals were used. The student should review these findings and approve any manuscript revision at STOP 4.
