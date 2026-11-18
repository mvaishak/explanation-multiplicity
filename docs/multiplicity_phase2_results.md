# Predictive multiplicity Phase 2 results

**Decision.** The study is ready for a focused paper on how the training-error cap changes the measured effect of adding a true interaction. All three frozen criteria cleared on fresh draws at both finer grid resolutions. The second evaluation panel agreed. The study also finds a positive mean ambiguity contrast under class-relative caps at the primary tolerance. The pilot left the direction of that contrast unresolved. [Frozen protocol](plans/multiplicity_phase2.md) · [Paired results](../results/multiplicity_phase2/paired_summary.csv)

## 1. Synthetic replication

The primary comparison uses 20 fresh independent training and validation draws, 8,000 shared evaluation inputs, γ=2, zero label flips and an allowance of 2 pp in empirical training error. Brackets give descriptive paired 95% Student t intervals across draws, conditional on the evaluation panel. All entries in the table are percentage-point differences.

| Grid and evaluation panel | Clean accuracy gain | Common-cap ambiguity gain | Ambiguity removed by tightening | Class-relative ambiguity gain |
|---|---:|---:|---:|---:|
| Half-step, primary | +3.26 [2.71, 3.81] | +38.38 [35.82, 40.95] | 32.66 [27.61, 37.70] | +5.73 [1.04, 10.42] |
| Quarter-step, primary | +3.12 [2.59, 3.65] | +42.31 [39.59, 45.03] | 31.30 [26.02, 36.58] | +11.01 [5.06, 16.96] |
| Eighth-step, primary | +3.08 [2.69, 3.47] | +43.87 [41.17, 46.57] | 32.08 [26.60, 37.55] | +11.79 [5.21, 18.38] |
| Quarter-step, second panel | +2.94 [2.39, 3.49] | +41.83 [39.15, 44.51] | 31.06 [25.73, 36.38] | +10.77 [4.84, 16.71] |

On the quarter-step grid, the product reference reduced mean training error from 26.02% to 22.31% and improved clean test accuracy from 72.82% to 75.94%. With the true label probabilities in place of realized test labels, the accuracy advantage was +3.08 pp [2.53, 3.62]. The corresponding Bayes expected accuracy was 77.34%.

Grid refinement mattered for the residual contrast. Quarter-step increased class-relative ambiguity gain by 5.28 pp [1.00, 9.57] versus half-step on the same draws. Going to eighth-step changed it by +0.78 pp [−0.85, 2.42]. Tightening removed ambiguity in all 20 draws at each resolution. At quarter-step, relative-cap ambiguity increased in 16 of the 20 draws. Across ε = 0, 1, 2 and 4 pp, the mean quarter-step relative contrasts were +1.41, +7.36, +11.01 and +14.54 pp. The interval at zero tolerance spanned zero. [Paired draws](../results/multiplicity_phase2/paired_draws.csv) · [Grid comparisons](../results/multiplicity_phase2/grid_sensitivity.csv) · [Bayes panels](../results/multiplicity_phase2/bayes_panels.csv)

![Cap decomposition across tolerance and coefficient steps](../results/multiplicity_phase2/cap_and_resolution.png)

### Where the ambiguity came from

At the primary cell, the average number of distinct joint train/validation/test prediction patterns was 90.8 for linear, 269.9 for product-relative and 2,702.3 for product-common. These averages also equal the coefficient set counts at this grid to the reported precision. The tighter cap kept a mean 11.26% of the product-common eligibility set per draw. It kept 1.42% of the eligible linear candidates embedded in the product class. The draw-level correlation between optimum gap and ambiguity removed was 0.94. This is a descriptive association within the same generator and cap rule.

| Evaluation region | Linear | Product, relative cap | Product, common cap |
|---|---:|---:|---:|
| All inputs | 28.07% | 39.08% | 70.38% |
| Near Bayes boundary (1,206 rows) | 56.76% | 95.50% | 100.00% |
| Farther from boundary (6,794 rows) | 22.97% | 29.06% | 65.12% |

Near means |p − 0.5| ≤ 0.10. The relative product set gained ambiguity on 20.53% of evaluation rows and lost it on 9.52%, on average, versus the linear set. Of the rows where tightening eliminated ambiguity, a mean 98.11% per draw were farther from the boundary.

The common-cap ambiguity ordering follows from nesting. Its magnitude, the reduction under tightening, and the spatial redistribution are empirical. Common-cap discrepancy rose by +20.16 pp [17.51, 22.82] with the shared linear reference and +12.50 pp [9.78, 15.21] with the class references. The class-relative discrepancy contrast was +2.14 pp [−1.72, 5.99]. [Exact cells](../results/multiplicity_phase2/exact.csv) · [Reference predictions, masks and membership IDs](../results/multiplicity_phase2/exact_arrays.npz)

![Ambiguity frequency across draws with the Bayes boundary in cyan](../results/multiplicity_phase2/disagreement_regions.png)

The map uses the primary evaluation panel. White bins have fewer than 3 evaluation rows.

## 2. Interaction strength and label noise

Across γ = 0, 0.5, 1, 1.5 and 2, the quarter-step clean accuracy gains were −0.05, +0.13, +0.89, +1.68 and +3.12 pp. The paired gain at γ=2 minus the gain at γ=0 was +3.16 pp [2.62, 3.71]. Mean ambiguity removed by tightening rose across the same settings from 5.91 to 9.59, 15.08, 25.14 and 31.30 pp. The corresponding difference in class-relative ambiguity gain from γ=0 to γ=2 was +5.61 pp [−0.73, 11.95]. The strength sweep varies boundary geometry and Bayes error even with fixed prevalence. [Interaction contrasts](../results/multiplicity_phase2/interaction_contrast.csv) · [Bayes panels](../results/multiplicity_phase2/bayes_panels.csv)

At a nominal tolerance of 2 pp, averaging the two flip masks per draw, the 30%-minus-zero noise contrasts were:

| True interaction and class | Fixed excess-error cap | Contraction-scaled cap |
|---|---:|---:|
| γ=0, linear | +13.09 [8.48, 17.70] | −8.74 [−13.12, −4.35] |
| γ=0, product | +18.18 [12.22, 24.13] | −9.20 [−14.58, −3.82] |
| γ=2, linear | +18.98 [12.22, 25.75] | −4.06 [−10.03, 1.90] |
| γ=2, product | +17.44 [10.22, 24.67] | −12.24 [−18.74, −5.75] |

All four fixed-cap means increased across the measured doses. The initial 0%-to-5% change was unresolved in three of the four cases. Scaled tolerances shrink the integer error allowance, from 8 to 3 additional errors at 30% flips and n=400. The sign change shows sensitivity to how tolerance is defined. At zero tolerance, which scaling leaves unchanged, ambiguity for γ=0 linear still rose by +2.86 pp [0.74, 4.99]. The data therefore support an empirical noise effect and sensitivity to scaling. They leave the relative contributions of finite-sample loss changes and tolerance contraction unidentified.

For γ=0 linear at 30% noise, the mean eligible-set Jaccard overlap with the clean set was 28.82%, and references fitted to the same development data with different flip masks disagreed on 12.94% of test rows. These quantify set change and between-fit instability, respectively. The fixed-cap endpoint noise × γ contrasts were +5.89 pp [−0.64, 12.43] for linear and −0.73 pp [−7.90, 6.44] for product. Evidence for a noise × interaction effect remains inconclusive. [Noise by draw and mask](../results/multiplicity_phase2/noise_draws.csv) · [Noise summary](../results/multiplicity_phase2/noise_summary.csv) · [Noise × interaction](../results/multiplicity_phase2/noise_interaction_summary.csv)

![Interaction sweep and noise tolerance sensitivity](../results/multiplicity_phase2/interaction_and_noise.png)

## 3. Credit Default across 20 splits

The two classes tied in training optimum and test accuracy on all 20 new splits at both grid resolutions. At quarter-step the shared training optimum averaged 18.05% error, and mean held-out accuracy was 82.04% against 77.88% for the majority class. Equal optima made the common and relative caps identical. At ε=2 pp, all 20 new splits on each grid had higher product ambiguity.

| Grid | Linear ambiguity | Product ambiguity | Paired ambiguity gain, range | Mean discrepancy gain |
|---|---:|---:|---:|---:|
| Half-step | 14.86% | 20.40% | +5.54 pp [3.17, 8.73] | +1.57 pp |
| Quarter-step | 21.65% | 26.10% | +4.45 pp [3.77, 5.07] | +0.52 pp |

Brackets here give the observed split range. Split SDs for the two ambiguity contrasts were 1.52 and 0.34 pp. At zero tolerance the mean contrast was below 0.03 pp on both grids. The positive gain at nonzero tolerance shows that matched aggregate fit can coexist with materially different ambiguity. These randomized splits overlap within a single dataset and feature pair. A true interaction in Credit Default and cross-dataset generality remain open. The frozen study used one dataset to test whether the matched-fit example survived new splits and a finer grid. [Credit source](https://archive.ics.uci.edu/dataset/350/defaultofcreditcardclients) · [Split details](../results/multiplicity_phase2/credit_splits.json) · [All tolerances and split summaries](../results/multiplicity_phase2/paired_summary.csv)

## 4. Exact versus sampled multiplicity

The audit used 40 search orders for each draw, independent across classes, with the exact reference and cap fixed. Each sampled class gives a lower bound on its own exact ambiguity and discrepancy. Differing underestimation across classes can reverse or obscure the ranking. This study measures uniform proposals before filtering by training loss, conditional on known optima and references.

The following entries use the quarter-step grid, 2 pp tolerance and 800 paired orders per row (20 draws × 40). Gaps are mean exact-minus-sampled ambiguity in pp. A strict reversal means the sampled contrast has the opposite sign from the exact contrast. A missed ordering means the sampled contrast ties despite an exact ordering.

| Setting | Budget per class | Linear gap | Product gap | Strict reversals | Missed orderings |
|---|---|---:|---:|---:|---:|
| Synthetic γ=2, relative | 100 | 17.41 | 36.34 | 456/800 | 90/800 |
| Synthetic γ=2, relative | 400 | 8.78 | 30.11 | 483/800 | 0/800 |
| Synthetic γ=2, relative | 25% | 3.97 | 5.14 | 71/800 | 0/800 |
| Synthetic γ=2, common | 100 | 17.41 | 45.10 | 80/800 | 3/800 |
| Synthetic γ=2, common | 400 | 8.78 | 28.78 | 0/800 | 0/800 |
| Credit | 100 | 16.01 | 21.75 | 453/800 | 32/800 |
| Credit | 400 | 8.75 | 15.83 | 579/800 | 1/800 |
| Credit | 1,600 | 1.95 | 9.73 | 702/800 | 2/800 |
| Credit | 25% | 3.83 | 1.33 | 0/800 | 0/800 |

At 400 equal-count proposals on Credit, the 90th-percentile ambiguity gaps were 12.97 pp for linear and 19.35 pp for product. The mean absolute error of the class contrast was 7.28 pp. Discrepancy was underestimated by 1.17 and 1.35 pp, with 271 strict reversals. With a 0.5 pp tie band, 548 of 800 Credit ambiguity comparisons still reversed at 400 proposals, versus 468 of 760 eligible synthetic-relative comparisons at γ=2.

On quarter-step Credit, 25% coverage used 1,009 linear proposals and 19,064 product proposals. It recovered the ambiguity ordering on every audited order, with 2.74 pp mean absolute error in the class contrast. In the synthetic relative-cap condition, the same fractions still reversed 71 orders. More equal-count proposals improved each class's estimates but increased the Credit reversal rate over the tested range as the smaller class recovered faster. Rates describe the design, and 800 trials per row reuse 20 development draws. [Sampling summary with both metrics, tail errors, recall and tie bands](../results/multiplicity_phase2/sampling_summary.csv) · [All paired orders](../results/multiplicity_phase2/sampling.csv.gz)

![Credit ambiguity underestimation by count and fraction](../results/multiplicity_phase2/credit_search_coverage.png)

## 5. Validation and scope

The runner produced 9,856 exact cells and 204,800 paired sampling comparisons. The first full run took 208 seconds with the dataset cached and peaked at about 1.18 GiB resident memory. The initial attempt exposed a one-dimensional validation-vector error before producing a scientific result. A focused test reproduced it, the fix preserved the calculation on both one- and two-dimensional inputs, and the entire suite passed 46 tests.

The independent checker reconstructed the study lattice, checked all exact masks and memberships for structural invariants, reconstructed all 21 Credit partitions, and matched 220 pilot anchors. It independently enumerated 140 exact cells across 8 development cases, including one full eighth-step fit, and replayed 576 paired searches from raw proposal seeds. It verified the sampling summary and principal contrasts from raw counts. [Audit code](../multiplicity_pilot/phase2_verify.py) · [Validation log](../results/multiplicity_phase2/validation.log) · [Test log](../results/multiplicity_phase2/tests.log)

The clean rerun reproduced three raw scientific files, all 20,777 array payloads, and 13 derived tables and figures byte for byte. [Summary reproduction log](../results/multiplicity_phase2/summary_reproduction.log)

The claims supported at writing time are the size of the cap decomposition under a known interaction, its agreement across the fine grids and both evaluation panels, a positive relative-cap ambiguity gain at the primary tolerance, a matched-fit Credit illustration, and an identified failure mode of uniform finite-budget search. The study leaves generalization to other generators, coefficient bounds, feature sets, datasets and search strategies open. It also leaves the sign of the zero-tolerance relative contrast, the primary relative-cap discrepancy gain and the noise × interaction contrast unresolved. Exactness applies to the finite grammars and evaluation rows.

### Reproduction

Run from the workspace root with the cached Credit ZIP or the verified source URL in the pilot config. The runner checks the source SHA-256 before processing Credit.

```bash
shasum -a 256 -c results/multiplicity_phase2/protocol.sha256
export OPENBLAS_NUM_THREADS=1
repeat_dir=$(mktemp -d)
uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt \
  python -m multiplicity_pilot.phase2 --out "$repeat_dir"
uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt \
  python -m multiplicity_pilot.phase2_summary "$repeat_dir"
uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt \
  python -m multiplicity_pilot.phase2_verify results/multiplicity_phase2 --repeat "$repeat_dir"
```
