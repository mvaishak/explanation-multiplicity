# Predictive multiplicity pilot results

At zero injected noise and a true interaction of γ=2, adding the product improved clean test accuracy by **3.36 percentage points** (paired 95% interval [1.80, 4.92]). The ambiguity difference was **+2.01 points** [−7.45, 11.46] at class-relative caps and **+35.12 points** [23.26, 46.99] at a common cap. The expanded class had a 3.55-point lower training optimum, so its own eligibility threshold removed many of the alternatives available under the common cap. [Protocol](multiplicity_protocol.md) · [Paired contrasts](../results/multiplicity/synthetic_contrasts.csv)

Synthetic intervals are descriptive 95% Student t intervals over 5 training/validation draws, conditional on the same 8,000 evaluation inputs. Contrasts use paired seed differences. All main cells enumerate their declared class. Rates in the tables are percentages and differences are percentage points (pp).

## A. Measurement validation

| Toy case | Best training error | Eligible truth tables | Test ambiguity | Test discrepancy |
|---|---:|---:|---:|---:|
| Three zero-labeled inputs, ε=0 | 0% | 2 of 16 | 25% | 25% |
| Four zero-labeled inputs, one-error allowance | 0% | 5 of 16 | 100% | 25% |

The second case uses 4 witnesses, each flipping one point. Uniformly drawing 8 of the 16 truth tables with the reference included found 40.63% mean ambiguity and 21.88% discrepancy across 40 orders. Farthest-first sampling found zero of both at budget 8. Its early diverse truth tables had too many training errors. Both strategies recovered the exact values at budget 16. The result illustrates why diversity before risk filtering can fail. All sampled subsets satisfied both exact upper bounds. [Exact and scalar-verified toy](../results/multiplicity/toy_exact.json) · [Sampling rows](../results/multiplicity/toy_sampling.csv)

## B. Controlled synthetic experiments

The factorial produced 180 seed × γ × noise × family fits and 720 class-relative cells over the tolerance grid. The cap and noise-scaling audits bring the total to 2,160 measurement rows. The complete grammars contain 578 linear scores, 5,856 product scores, and 1,952 distinct tree functions. Every row includes training risk, reference validation accuracy, train and test disagreement, eligible membership size, and distinct joint train/validation/test prediction vectors. [Per-seed cells](../results/multiplicity/synthetic_cells.csv) · [Means, SDs and intervals](../results/multiplicity/synthetic_summary.csv) · [Paired differences by seed](../results/multiplicity/synthetic_paired_differences.csv)

### Label noise

Linear class with γ=0 and ε=2 pp. Membership overlap is mean Jaccard similarity to the matched zero-flip set.

| Flip rate | Ambiguity | Discrepancy | Clean accuracy | Noisy training error | Distinct patterns | Membership overlap |
|---|---:|---:|---:|---:|---:|---:|
| 0% | 31.66% | 18.27% | 76.73% | 22.85% | 21.0 | 100.00% |
| 5% | 31.30% | 17.20% | 76.47% | 25.00% | 20.8 | 80.02% |
| 15% | 36.45% | 20.53% | 76.92% | 30.70% | 23.0 | 60.54% |
| 30% | 54.40% | 31.34% | 75.37% | 37.30% | 37.6 | 29.36% |

At 30% flips the ambiguity difference was +22.74 pp [−2.22, 47.70], discrepancy was +13.07 pp [−5.91, 32.05], and accuracy was −1.37 pp [−3.81, 1.08]. The low-rate dip and broad intervals limit a monotonicity claim. Across ε=0, 1, 2 and 4 pp the mean ambiguity differences were +5.62, +11.18, +22.74 and +27.17 pp. At ε=4 pp the paired interval was [5.37, 48.97]. At ε=2 pp after scaling the noisy tolerance by 1−2q, the difference was −4.27 pp [−36.91, 28.36]. The positive fixed-tolerance trend is consistent with population loss contraction. This sensitivity does not identify a causal fraction of the finite-sample effect.

On the same test inputs, disagreement between references fitted to different draws averaged 9.95% at zero flips and 16.39% at 30% flips. Holding the training/validation inputs and clean labels fixed and changing only the noise mask yielded 14.30% mean reference disagreement at 30% flips. These are between-fit summaries. The 10 pairs of draws share seeds and were used descriptively. [Reference instability](../results/multiplicity/reference_instability.csv)

![Label noise and disagreement](../results/multiplicity/figures/01_label_noise.png)

Figure 1. Means and 95% intervals across 5 draws, with the class-relative cap and γ=0.

### Flexibility and the true interaction

At γ=2, zero injected noise, and ε=2 pp, the tree had the largest relative-cap ambiguity. It had fewer distinct eligible test-and-development patterns than either score family. Its grammar is a separate family and offers no ordered capacity comparison with the score grids. The product class reached 76.25% accuracy versus a conditional Bayes expected accuracy of 77.30%.

| Family and cap | Training error | Clean accuracy | Ambiguity | Discrepancy | Distinct patterns |
|---|---:|---:|---:|---:|---:|
| Linear | 25.55% | 72.89% | 25.98% | 14.53% | 17.2 |
| Product, relative | 22.00% | 76.25% | 27.98% | 13.15% | 22.8 |
| Product, common | 22.00% | 76.25% | 61.10% | 24.70% | 230.4 |
| Depth-2 tree, relative | 25.95% | 73.99% | 44.49% | 26.13% | 13.6 |

At the strong interaction, the relative-cap ambiguity difference changed sign over ε (−5.40, −7.36, +2.01, +9.36 pp). The common-cap difference stayed positive (+39.37, +36.64, +35.12, +36.09 pp), with a positive increase in every seed at 2 pp. At 2 pp, tightening the cap within the expanded class removed 33.12 pp of ambiguity on average. Under the common cap the product class's discrepancy increased by +10.18 pp [5.22, 15.14] against its own reference and +16.09 pp [10.22, 21.96] when both classes used the linear reference. The sign of common-cap ambiguity is guaranteed by nesting. The measured size of the increase and how much tightening the cap removes are empirical.

![Flexibility and accuracy](../results/multiplicity/figures/02_flexibility.png)

Figure 2. The circle shows each class-relative estimate and the square shows the common-cap estimate using the class reference. Accuracy concerns the reference, which is held fixed within a class.

| Seed | Linear A | Product A, relative | Product A, common | Linear D | Product D, relative | Product D, common |
|---|---:|---:|---:|---:|---:|---:|
| 29101 | 31.30% | 38.59% | 58.79% | 14.01% | 19.61% | 28.49% |
| 29102 | 30.75% | 32.59% | 77.71% | 21.60% | 12.05% | 32.15% |
| 29103 | 16.53% | 26.10% | 52.46% | 9.91% | 10.14% | 19.04% |
| 29104 | 23.90% | 25.32% | 47.75% | 13.64% | 12.26% | 17.68% |
| 29105 | 27.43% | 17.32% | 68.81% | 13.48% | 11.69% | 26.17% |

The γ=0 negative control concerns representational benefit. Adding the product reduced mean clean accuracy by 1.04 pp and increased relative ambiguity by 6.84 pp [2.84, 10.83]. Comparing γ=2 to γ=0, the interaction × representation contrast was +4.40 pp [3.10, 5.69] for accuracy and −4.83 pp [−14.14, 4.48] for relative ambiguity. The benefit of representing the true interaction is clearer for accuracy than for aggregate ambiguity.

![True interaction and ambiguity](../results/multiplicity/figures/03_interaction.png)

Figure 3. As γ increases, the same nominal ε yields different conclusions depending on whether the classes share the same maximum training error. The generator calibrates population prevalence at each γ. Its Bayes geometry and uncertainty can both change with γ.

At γ=2, the relative-cap ambiguity of the product class was 85.28% near the Bayes boundary (|p−.5|≤.10), versus 17.71% elsewhere. The linear rates were 53.38% and 21.06%. Representing the interaction shifted ambiguity toward the true low-margin region even with little change in its overall mean. At a common cap the product class had 100.00% ambiguity in the low-margin region and 54.13% outside it. The map uses the preselected first seed and a regular display grid. The percentages use test points from the generator.

![Spatial disagreement at the strong interaction](../results/multiplicity/figures/04_spatial.png)

Figure 4. Shading means that both labels are attainable among eligible models. The dark curve is the Bayes decision boundary.

### Hypothesis assessment

- **H1, qualified support.** Empirical set composition moved substantially with symmetric flips. The main increase in ambiguity was imprecise and changed with the tolerance policy. The zero-tolerance contrast had a wide interval.
- **H2, supported within the bounded classes.** The common-cap comparison gave the largest prespecified ambiguity contrast. Its magnitude survived across all 5 draws. Its class-relative counterpart was smaller and changed sign across ε.
- **H3, supported for fit and localization.** Representing the true product improved clean fit and changed where disagreement occurred. The aggregate class-relative ambiguity contrast and the interaction × representation contrast both had intervals spanning zero.
- **H4, exploratory.** At ε=2 pp the noise × true-interaction effects on ambiguity were −13.88 pp [−33.89, 6.14] for linear, −0.17 pp [−26.71, 26.37] for product, and +2.21 pp [−9.12, 13.53] for trees. The pilot cannot resolve a non-additive effect.

## C. UCI Credit Default

The 18,000/6,000/6,000 split had approximately 22.12% defaults in each partition. Both references reached 17.87% training error and 81.75% test accuracy [80.83%, 82.75%], compared with 77.88% majority accuracy. The linear and product classes had identical caps. At ε=0, 3 and 7 eligible scores respectively produced a single distinct joint prediction vector in each class. [UCI dataset](https://archive.ics.uci.edu/dataset/350/default%2Bcredit%2Bcard%2Bclients) · [Split and preprocessing](../results/multiplicity/real_split.json)

| ε | Linear A | Product A | Linear D | Product D | Distinct patterns, linear / product |
|---:|---:|---:|---:|---:|---:|
| 0 pp | 0.00% | 0.00% | 0.00% | 0.00% | 1 / 1 |
| 1 pp | 6.08% | 9.45% | 4.97% | 4.97% | 4 / 16 |
| 2 pp | 12.77% | 19.22% | 5.90% | 7.52% | 9 / 58 |
| 4 pp | 27.33% | 35.03% | 12.20% | 12.23% | 31 / 196 |

At 2 pp, exact ambiguity increased by **6.45 pp** [5.82, 7.08] and discrepancy by **1.62 pp** [1.30, 2.10]. Intervals are paired test-row bootstrap intervals conditional on the single training and validation split. The real data show that attainable disagreement can increase even when the reference training errors and accuracies tie. They do not identify a true interaction or a noise effect. [Exact cells](../results/multiplicity/real_cells.csv) · [Paired bootstrap](../results/multiplicity/real_paired_bootstrap.csv)

At ε=2 pp, sampling 100 non-reference scores before filtering understated ambiguity by 8.66 pp for linear and 14.67 pp for product on average across 40 orders. Product ambiguity gaps ranged from 10.28 to 19.22 pp, and the mean gap was still 10.20 pp at budget 400. Mean 100-budget discrepancy gaps were 2.55 and 3.18 pp. In the first prespecified order, sampled ambiguity was 7.45% for linear and 0% for product. That order reversed the exact comparison. At budget 400 the mean sampled comparison also pointed in the opposite direction (11.24% linear, 9.02% product). Finite search coverage is a property of the sampling scheme, cap, and class. A conditional test interval on a sampled set captures none of this missing coverage. [All sampling orders](../results/multiplicity/real_sampling.csv) · [Conditional bootstrap intervals](../results/multiplicity/real_bootstrap.csv)

![Exact and sampled multiplicity on credit default](../results/multiplicity/figures/05_credit_default.png)

Figure 5. Exact enumeration versus the first prespecified 100-candidate sample plus the exact reference. Error bars show conditional test-row bootstrap intervals. Accuracy is identical for both references.
