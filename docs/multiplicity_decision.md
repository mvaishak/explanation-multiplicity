# GO

**Proposed paper title:** Predictive multiplicity after adding an interaction: the role of the training-error cap

**Research question:** How much does explicitly representing a true interaction change hard-label disagreement when the model classes share a training-error cap, and how much of that change remains when the better-fitting class receives its own tighter cap?

The pilot can support a short DSC 291 paper. With an interaction that the linear class cannot represent, the product class gained 3.36 pp of clean accuracy. The same expanded class gave 61.10% ambiguity at the common cap and 27.98% at its own cap. Across 5 draws the expanded-minus-linear ambiguity contrast was +35.12 pp [23.26, 46.99] at the common cap and +2.01 pp [−7.45, 11.46] at the relative caps. The direction of the relative contrast changed across the tolerance grid. This answers a narrower question than ranking the intrinsic importance of all three factors. [Executed results](multiplicity_pilot_results.md)

## Defensible contributions

1. Decompose the effect of adding a known interaction into the change in attainable predictions at a common risk cap and the change induced by tightening the expanded class's cap. Measure both exactly in nested finite classes and localize ambiguity against the Bayes boundary.
2. Replicate a fixed-tolerance label-noise effect with hard-label metrics and report sensitivity to loss contraction, with separate within-set and between-fit measurements. The 5-draw pilot gives limited precision for a dose-response claim.
3. Show on one preselected public dataset that matched fit can coexist with different ambiguity, and quantify how a fixed candidate-search budget can reverse the observed ordering.

The nesting direction follows from set inclusion and the noise contraction follows from symmetric 0–1 risk. The course contribution is their empirical magnitude, the interaction ablation, and the exact sampling audit. Related work already studies noisy Rashomon sets, complexity, and local disagreement. [Literature review](multiplicity_literature.md)

## ICML paper outline

1. **Introduction.** Why a better-fitting representation can change the meaning of a fixed excess-error tolerance.
2. **Related work.** Hard-label multiplicity, probabilistic multiplicity, noise, and underspecification.
3. **Methods.** Define train-risk eligibility and held-out disagreement. Give the finite grammar, reference rule, matched-cap decomposition, paired generator, and scope of exactness.
4. **Synthetic results.** Lead with the cap comparison at γ=2. Include γ=0, the full epsilon grid, the clean accuracy contrast, and a spatial or margin diagnostic. Use label noise and the contraction sensitivity as a secondary result. Place tree and H4 estimates in the appendix.
5. **Real-data feasibility.** Credit Default at equal fit, with the exact and sampled search comparison.
6. **Limitations.** Finite grids, one generator, 5 draws, a fixed synthetic test sample, a single real split with two predictors, and reference-dependent discrepancy.

## Final paper work

- Use the existing primary, negative-control and epsilon analyses. The essential main-text exhibits are the cap comparison, the spatial map, and a compact real-data table with exact and sampled estimates. Put the noise plot, tree comparison, and toy audit in the appendix if space is tight.
- As one final-paper sensitivity, repeat the strong-interaction and γ=0 contrasts on the same seeds with a finer coefficient grid. Predeclare the finer grid and stop after checking whether the relative/common-cap contrast and clean-accuracy result persist. This addresses the largest design choice the pilot leaves open.
- Draft and compile the ICML paper. Include the five-draw paired intervals, the conditional nature of the UCI intervals, and links to reproducible artifacts. The existing static spatial figure covers the main explanatory need. An interactive visualization would add little to the submission.
