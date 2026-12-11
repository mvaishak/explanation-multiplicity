# Phase 3 STOP 4B: P0/P1 diagnostics and verification

November 28, 2026. This is the required interim P0/P1 delivery. P2 was **NOT RUN** and requires separate student approval. The frozen primary outcome, both contrasts, configuration, and confirmatory archives were preserved. No manuscript revision was begun.

## Compact review summary

`VERIFIED` means the specified calculation or diagnostic completed and passed its numerical checks. It does not approve a scientific interpretation.

| Check | Priority | Status | Key evidence | Artifact |
|---|---|---|---|---|
| Before/after archive integrity | P0 | VERIFIED | 239 files before and after; no added, removed, or changed paths or hashes; configuration and original report hashes unchanged | [comparison](../results/multiplicity_phase3_stop4b_diagnostics/archive_comparison_p0p1.json) |
| Candidate enumeration and canonicalization | P0 | VERIFIED | Raw 4,913/83,521/83,521; canonical 4,034/76,256/76,256; ordered candidate hashes reconstruct archived cache keys | [separate verifier result](../results/multiplicity_phase3_stop4b_diagnostics/separate_verification.json) |
| Separate primary replicate verification | P0 | VERIFIED | Seed 31001, γ = 2: optima 102/80/98; caps 110/88/106; eligible 142/167/426; matched 7,826; reported metrics reproduced | [committed script](../multiplicity_pilot/phase3_stop4b_verify.py) |
| Aggregate primary means and intervals | P0 | VERIFIED | Both +6.650716 pp; descriptive 95% CI [6.325443, 6.975989] pp; maximum interval delta 2.78 × 10⁻¹⁷ in proportion units | [verifier result](../results/multiplicity_phase3_stop4b_diagnostics/separate_verification.json) |
| Linear zero-disagreement audit | P0 | VERIFIED | Exact zero in every replicate, both original features, all inspected γ/policy/conditioning combinations | [diagnostic summary](../results/multiplicity_phase3_stop4b_diagnostics/diagnostic_summary.json) |
| Nuisance original-feature zero audit | P0 | VERIFIED | Exact zero except **γ = 0 common cap, seed 31080**: conditioned pair .09536%; this is an empirical qualification, not a stored-result mismatch | [coefficient counts](../results/multiplicity_phase3_stop4b_diagnostics/coefficient_sign_counts.csv) |
| Coefficient-sign mechanism | P0 | VERIFIED | At γ = 2 relative cap, Linear/Nuisance have no negative β₁ or β₂ in any of 100 replicates; Interaction has β-sign coexistence in only 2/4 replicates for x₁/x₂ but positive IG disagreement in all 100 | [counts](../results/multiplicity_phase3_stop4b_diagnostics/coefficient_sign_counts.csv) |
| Actual eligible-model example | P0 | VERIFIED | First qualifying point is evaluation row 1, feature x₂, model IDs 34306 and 35804; normalized IG₂ −.04107 and +.07247 with the same prediction | [example](../results/multiplicity_phase3_stop4b_diagnostics/actual_eligible_model_example.json) |
| Nuisance-feature attribution | P0 | VERIFIED | At γ = 2 relative cap, IG_z conditioned matched pair **18.0468%**, existential **98.34%**; denominator mean 7,821.21 matched points | [per-replicate data](../results/multiplicity_phase3_stop4b_diagnostics/nuisance_attribution_replicates.jsonl) |
| Paired γ comparison | P0 | VERIFIED | γ = 2 minus γ = 0 Interaction pair **+5.5242 pp**, descriptive 95% CI **[5.1384, 5.9100] pp**; 99 positive, 1 negative | [100 paired rows](../results/multiplicity_phase3_stop4b_diagnostics/paired_gamma_differences.csv) |
| Unanimous-prediction analysis | P1 | VERIFIED | Interaction mean 5,195.78 unanimous points; pair 6.9523%, existential 27.0646%; family-specific denominator retained | [unanimous rows](../results/multiplicity_phase3_stop4b_diagnostics/unanimous_replicates.jsonl) |
| Nuisance predictive ambiguity | P1 | VERIFIED | Nuisance − Linear **+7.3908 pp**, descriptive 95% CI **[6.4757, 8.3058] pp**; original-feature conditioned sign disagreement remains zero in the primary condition | [paired rows](../results/multiplicity_phase3_stop4b_diagnostics/nuisance_predictive_ambiguity_pairs.csv) |
| Credit feature ordering and IG | P1 | VERIFIED | x₁ PAY_0, x₂ log1p(LIMIT_BAL); Linear pair 0%/30.0702% by feature, 15.0351% equal-feature aggregate | [source preprocessing](../multiplicity_pilot/run.py), [diagnostics](../results/multiplicity_phase3_stop4b_diagnostics/diagnostic_summary.json) |
| Population-risk findings | P1 | VERIFIED | On common nine-set points, γ = 2 Interaction pair 6.7090%/7.5145%/5.9465% for training/population/intersection | [archived analysis](../results/multiplicity_phase3_confirm/analysis_summary.json) |
| Risk precision qualification | P1 | VERIFIED | γ = 2 Linear p99 difference .0019941846113 versus .002 threshold; margin .000005815389, a narrow pass | [risk manifest](../results/multiplicity_phase3_confirm/risk/manifest.json) |
| Half-step grid sensitivity | P2 | NOT RUN | Requires P0/P1 delivery and explicit student approval | — |
| Feature-space visualization | P2 | NOT RUN | Requires P0/P1 delivery and explicit student approval | — |
| Extended population-risk diagnostics | P2 | NOT RUN | Requires P0/P1 delivery and explicit student approval | — |

## Executive summary and scope

The confirmatory numbers checked in this review agree with the archived records within the frozen tolerance. The primary contrast equality has a concrete source: in the primary synthetic setting, Linear and Nuisance both have zero original-feature strict IG sign disagreement. This does **not** mean their explanations are identical. Nuisance has substantial disagreement on its own added feature, and Linear has a substantial feature-specific Credit result. Interaction's original-feature IG signs can oppose even when the corresponding main-effect coefficients are both positive. A post-confirmatory restriction to eligible Interaction models with β₁, β₂ > 0 retained a 6.4667% mean pair value over 99.9704% of original matched points, versus 6.6507% with the original eligible set. This restriction is a diagnostic, not a revised primary estimand.

The original pairwise contrasts remain **Interaction − Linear** and **Interaction − Nuisance** at γ = 2 under class-relative training eligibility. The two numerically identical results share the same Interaction values and are not independent confirmations. No formal hypothesis tests were performed.

## Archive integrity and provenance

Before diagnostic execution, SHA-256 was recorded for every file under `results/multiplicity_phase3_confirm/`, including JSONL records, NPZ arrays, risk caches and manifest, summaries, metadata, logs, figure inputs, and any existing figures. The [before manifest](../results/multiplicity_phase3_stop4b_diagnostics/confirmatory_before_sha256.json) contains **239 files**. The [after P0/P1 manifest](../results/multiplicity_phase3_stop4b_diagnostics/confirmatory_after_p0p1_sha256.json) contains the same 239 relative paths and hashes. The [comparison](../results/multiplicity_phase3_stop4b_diagnostics/archive_comparison_p0p1.json) records empty added, removed, and changed lists. No diagnostic output was written into that archive.

The approved [configuration](../multiplicity_pilot/phase3_config.json) SHA-256 remained `66bc17373a0cfd45a5657d9b18f465966b77cac0fdb55cb473819fe06bcb9382`. The original [Phase 3 results report](multiplicity_phase3_results.md) SHA-256 remained `33f9aadcd64911c8295675df001f40869962f087122feea79cb89ed7bae8c178`. All three Phase 2 frozen files passed `shasum -a 256 -c results/multiplicity_phase2/protocol.sha256` before and after required diagnostics. The initial repository commit and full working-tree status are in [baseline identity](../results/multiplicity_phase3_stop4b_diagnostics/baseline_identity.json); the post-verifier commit and full status are in the archive comparison. The verification script was committed as `24210bb64a7b9dadfaee0645f5c80a419f1a1d84` before numerical comparisons. Its SHA-256 is `f0f1d4dd449fd1664e162c435482ade1d08dbcd3df992be6c30bfe2610ee57d8`.

The numerical work used the approved seed registry, frozen configuration hash, stored canonical candidate identity keys, archived candidate-error and eligibility arrays, and the original 8,000-point evaluation panel. The source hash of `phase3.py` in the risk manifest matches the local source used for the supplemental exact membership and sign-count comparisons. That comparison uses the original production reducer as a reference **outside** the separate verifier. The separately implemented script itself imports only the deterministic original and nuisance generators from production.

## P0: separately implemented numerical verification

The [script](../multiplicity_pilot/phase3_stop4b_verify.py) freezes these agreement tolerances in its header: exact equality for integer counts, canonical vectors and ordering, training errors, eligible membership, reference IDs, available archived binary labels, matched membership when compared with the source-identical reducer, and sign counts; absolute difference ≤ 10⁻⁹ in proportion units for aggregate metrics and interval endpoints; scale-aware absolute difference ≤ 10⁻¹⁰ × max(1, |expected|) for continuous scores, SDs, baselines, and raw or normalized IG. The scientific attribution sign threshold stays **10⁻⁶ normalized units**. These tolerances were committed before the numerical comparison and were not changed.

The verifier independently uses a Cartesian product over integer coordinates −8…8, reduces each nonzero vector by the GCD of absolute coordinates, preserves its sign, maps the all-zero score to the positive constant, and sorts canonical tuples lexicographically. It found the expected raw counts 4,913 and 83,521, canonical counts 4,034 and 76,256, no duplicate canonical vectors, and Linear embedding in both augmented families. Recomputed candidate-byte hashes reconstruct all three archived cache keys, validating identity **and ordering**. The archive contains hashes rather than a separate full canonical-vector file; this is the strongest archived ordering comparison available. An additional [positive-multiple check](../results/multiplicity_phase3_stop4b_diagnostics/positive_multiple_checks.json) tested all 728 nonzero 3-vectors and 6,560 nonzero 4-vectors in the −4…4 subgrid: doubling each vector preserved its canonical identity, while negating it gave a distinct identity. The zero and positive-constant convention is handled explicitly in enumeration.

For seed **31001**, γ = **2**, the separately computed optima were Linear 102, Interaction 80, Nuisance 98 training errors; caps were 110, 88, 106; eligible counts were 142, 167, 426; selected reference IDs were 1411, 39363, 26096. All candidate training-error vectors, eligible ID arrays, and training score SD arrays agreed with stored arrays. The baseline and archived Linear-reference labels agreed. The independent reduction yielded **7,826 matched points**. Original report metrics, including per-feature unconditional and conditioned pairwise, existential, near-zero fractions, unanimous results, nuisance-feature archived pair and near-zero values, and both within-replicate contrasts agreed within tolerance.

An additional [exact membership comparison](../results/multiplicity_phase3_stop4b_diagnostics/primary_membership_comparison.json) showed the independently reconstructed matched mask equals the source-hash-matched original reducer's mask at every one of 8,000 evaluation rows. An [exact sign-count comparison](../results/multiplicity_phase3_stop4b_diagnostics/primary_sign_count_comparison.json) matched positive, negative, and near-zero counts at every point for all eligible models and all features. These are source comparisons because the original archive stores the anchor and aggregate counts, not a full matched mask or pointwise sign-count arrays. The separate verifier did not import the production reduction.

Maximum observed continuous differences in the separate verifier were **3.55 × 10⁻¹⁵** for score SD, **2.84 × 10⁻¹⁴** for raw IG completeness, and **3.55 × 10⁻¹⁵** for normalized completeness. The maximum primary mean or interval difference was **2.78 × 10⁻¹⁷ proportion units**. Recomputed primary means were `.06650716112978143` for each contrast; the 95% descriptive t interval was `[.06325443414057064, .06975988811899222]` with sample SD `.016393000707962797`, t critical value `1.9842169515864172`, and n = 100. Seed completeness and pairing were checked. This is **separately implemented verification by the same task agent**, not independent external validation.

## P0: zero audit and coefficient-sign mechanism

The [zero-audit matrix](../results/multiplicity_phase3_stop4b_diagnostics/diagnostic_summary.json) and [per-feature zero audit](../results/multiplicity_phase3_stop4b_diagnostics/per_feature_zero_audit.json) check 100 replicates at each γ, both original features, unconditional full panel, unconditional matched panel, and shared-label-conditioned matched panel, under relative, common, estimated population, and intersection eligibility. Linear's pairwise and existential strict sign disagreement is exactly zero in every such record. Nuisance's original-feature pairwise and existential values are exactly zero in every class-relative, population, and intersection record and every γ = 2 common-cap record. At γ = 0 under the **common** cap, Nuisance is nonzero in **one** seed, 31080. Its conditioned pair is `.0009535845819551479` in proportion units (.09536%), entirely on x₂; conditioned existential is `.3795625`. Seed 31080 has 873 common-cap eligible Nuisance models, with β₂ counts 861 positive, 1 negative, and 11 zero. This does not contradict the original primary γ = 2 result, but qualifies any broad claim that Nuisance is always zero.

Under the primary γ = 2 relative cap, across all 100 seeds, neither Linear nor Nuisance contains a negative β₁ or β₂. Linear mean β₂-zero count is .03 and Nuisance .02 per replicate; β₁ is strictly positive for every eligible model. The [per-seed coefficient counts](../results/multiplicity_phase3_stop4b_diagnostics/coefficient_sign_counts.csv) include positive, negative, zero, minimum, maximum, both-sign replicate status, and conditional opposing-sign point counts for every family, feature, γ, and eligibility policy. Linear and Nuisance have no opposing original-feature coefficient signs in any of the four policies at either γ, except the γ = 0 common-cap Nuisance case above. Interaction under γ = 2 relative cap has both β₁ signs in 2/100 replicates and both β₂ signs in 4/100; its IG sign disagreement is positive in all 100. The near-zero attribution fractions and positive/negative sign fractions are in [original-feature sign rows](../results/multiplicity_phase3_stop4b_diagnostics/original_feature_sign_fractions.jsonl). Under the primary condition, the mean conditioned positive/negative/near-zero attribution fractions on x₂ are **49.9376%/50.0224%/.0401%** for Linear and **49.9508%/50.0352%/.0140%** for Nuisance. Positive and negative signs here occur across different **evaluation points**, not opposing models at the same point.

For Linear and Nuisance, `IG_j(x) = β_j(x_j − b_j)`. At a fixed point the displacement is shared. With no negative β_j in these primary eligible sets, the nonzero strict signs cannot oppose across models, although zero coefficients and a finite sign tolerance create near-zero contributions. The result depends on the observed eligible sets, the fixed baseline and panel, and this sign metric; it does not imply identical coefficient magnitudes or identical explanations. Nuisance's added coefficient directly enters IG_z and can indirectly alter original-feature eligibility, conditioning, coefficient tradeoffs, and normalization. It does not directly enter the raw original-feature IG formulas.

### Manually checkable seed-31001 coefficient table

These are the **canonical integer coordinates**; a raw grid coordinate corresponds to quarter-step units before positive rescaling. The [CSV export](../results/multiplicity_phase3_stop4b_diagnostics/seed31001_gamma2_relative_eligible_coefficients.csv) contains every eligible candidate ID, full canonical vector, training-error count, and class cap.

| Family | Feature | Eligible | Positive β | Negative β | Zero β | Minimum | Maximum |
|---|---|---:|---:|---:|---:|---:|---:|
| Linear | x₁ | 142 | 142 | 0 | 0 | 2 | 8 |
| Linear | x₂ | 142 | 142 | 0 | 0 | 1 | 8 |
| Interaction | x₁ | 167 | 167 | 0 | 0 | 1 | 8 |
| Interaction | x₂ | 167 | 167 | 0 | 0 | 1 | 7 |
| Nuisance | x₁ | 426 | 426 | 0 | 0 | 2 | 8 |
| Nuisance | x₂ | 426 | 426 | 0 | 0 | 1 | 8 |

Standalone check of that export, from the repository root:

```bash
python3 - <<'PY'
import csv
from collections import defaultdict
path = 'results/multiplicity_phase3_stop4b_diagnostics/seed31001_gamma2_relative_eligible_coefficients.csv'
groups = defaultdict(list)
for row in csv.DictReader(open(path, newline='')):
    groups[row['family']].append(row)
for family, rows in groups.items():
    for feature in (1, 2):
        coefficients = [int(row[f'beta{feature}_integer']) for row in rows]
        print(family, f'x{feature}', len(rows),
              sum(v > 0 for v in coefficients), sum(v < 0 for v in coefficients),
              sum(v == 0 for v in coefficients), min(coefficients), max(coefficients))
PY
```

## P0: actual eligible Interaction example and mechanism

The deterministic first eligible example uses **seed 31001, γ = 2, evaluation row 1 (zero-based), x₂**. The original x is `(−1.5067300807341404, .8046187737491179)` and the training-mean baseline is `(.04798442445669051, −.007522756386826395)`. The shared Linear-reference label is **0**; the class-relative Interaction cap is **88 errors**. The first qualifying canonical pair is model IDs **34306** and **35804**, both with 88 training errors and both predicting 0. Their full-precision values and completeness residuals are in the [example JSON](../results/multiplicity_phase3_stop4b_diagnostics/actual_eligible_model_example.json).

| Model ID | Canonical (β₀,β₁,β₂,β₃) | Score | Raw (IG₁,IG₂) | Training score SD | Normalized (IG₁,IG₂) | Strict signs |
|---:|---|---:|---|---:|---|---|
| 34306 | (−1,2,4,6) | −8.069045 | (−6.827199, −.305558) | 7.440360 | (−.917590, −.041068) | (−,−) |
| 35804 | (−1,7,7,8) | −15.613526 | (−15.840028, +.946159) | 13.055942 | (−1.213243, +.072470) | (−,+) |

For x₂, the first model's main-effect factor is 4 and its interaction factor is −4.376237; the sum is negative. The second model's factors are 7 and −5.834983; their sum is positive. Both have **positive β₂**. The shared displacement `x₂ − b₂` is positive, so the interaction-adjusted factors account for the opposite IG₂ signs in this example. Raw completeness residuals are −8.88 × 10⁻¹⁶ and −1.78 × 10⁻¹⁵; normalized residuals are −1.11 × 10⁻¹⁶ and −2.22 × 10⁻¹⁶. This single example does not establish the mechanism of every disagreement event.

As a post-confirmatory check, restricting each replicate to originally eligible Interaction models with **β₁, β₂ > 0** retained positive pair disagreement in **100/100** seeds. The mean was **6.4667%** on the restricted conditioned set, versus 6.6507% in the unmodified primary analysis; mean retained matched coverage was **99.9704% of original matched points** (minimum 99.3250%). The restriction and its denominator are archived separately in the [per-seed table](../results/multiplicity_phase3_stop4b_diagnostics/positive_main_restriction.csv). This supports interaction contributions as a mechanism in the tested model sets, while leaving other possible contributions and wider generalization open.

## P0: Nuisance's own attribution and paired γ comparison

The Nuisance family matches Interaction's augmented coefficient dimension and candidate count, and its added feature has a matched marginal distribution. Its added term differs in relationship to the original features. The next table measures **IG_z only**. It is never pooled into the two-original-feature primary average. Full values use all 8,000 points; conditioned values use the fixed shared Linear label and each policy's three-family matched points. Unanimous values use that Nuisance family's own unanimous-prediction points.

| γ | Training/risk policy | Mean eligible N | Mean matched points | IG_z full pair / existential | IG_z conditioned pair / existential | IG_z unanimous pair | IG_z conditioned near-zero |
|---:|---|---:|---:|---|---|---:|---:|
| 0 | Relative | 266.3 | 7,999.8 | 18.858% / 96.0% | 18.158% / 94.97% | 18.858% | 23.965% |
| 0 | Common | 389.1 | 8,000.0 | 21.517% / 100% | 20.748% / 99.46% | 21.517% | 23.174% |
| 0 | Population estimate | 657.0 | 7,996.4 | 30.484% / 100% | 29.202% / 99.68% | 30.484% | 22.133% |
| 0 | Intersection | 178.5 | 7,995.5 | 18.534% / 96.0% | 17.776% / 94.72% | 18.534% | 27.992% |
| 2 | Relative, **primary** | 259.1 | **7,821.2** | **18.585% / 99.0%** | **18.047% / 98.34%** | **18.585%** | **25.936%** |
| 2 | Common | 373.7 | 8,000.0 | 21.163% / 99.0% | 20.523% / 98.59% | 21.163% | 24.891% |
| 2 | Population estimate | 635.0 | 7,873.3 | 30.601% / 100% | 29.428% / 99.72% | 30.601% | 21.950% |
| 2 | Intersection | 186.0 | 7,737.6 | 18.359% / 98.0% | 17.786% / 97.03% | 18.359% | 29.450% |

The [diagnostic JSONL](../results/multiplicity_phase3_stop4b_diagnostics/nuisance_attribution_replicates.jsonl) gives every seed, policy, eligible count, denominator, pair, existential, and near-zero fraction. Recomputed IG_z full/conditioned pair and near-zero values agree with the original archived Nuisance metrics to 10⁻⁹. The new existential and unanimous IG_z values were derived from archived candidates and the fixed panel. An uninformative added feature in this generator is therefore **not** stable under this own-feature sign metric, although the original-feature strict sign metric is zero in the primary condition.

The [paired γ table](../results/multiplicity_phase3_stop4b_diagnostics/paired_gamma_differences.csv) contains all 100 seedwise contrasts for Interaction's primary class-relative metric. γ = 0 mean is **1.126501%**; γ = 2 mean is **6.650716%**. The paired γ = 2 minus γ = 0 mean is **+5.524215 pp**, descriptive 95% t interval **[5.138389, 5.910040] pp**, sample SD **1.944471 pp**. The replicate difference distribution (min/Q1/median/Q3/max) is **−1.3071 / 4.3371 / 5.3705 / 6.6551 / 10.2674 pp**; 99 positive, 1 negative, none zero. Mean matched coverage is **99.9971%** at γ = 0 and **97.7651%** at γ = 2. The paired interval was computed directly from the 100 within-seed differences. A common-both-γ matched-point sensitivity was not run because the original archive stores aggregate results rather than point-level metrics; it would be a new post-confirmatory recomputation.

Changing γ changes the conditional labels, fitted candidates, reference labels, and sometimes the matched evaluation population. The observed paired difference describes these two tested generator conditions. It does not causally isolate the informativeness of the interaction term.

## P1: unanimous predictions, predictive ambiguity, and Credit

For the primary γ = 2 class-relative condition, the within-family unanimous-prediction subset is **not** the shared Linear-label-conditioned subset. The following are means over 100 seeds. Coverage ranges are seedwise, and pair/existential/near-zero values use each family's own unanimous points. The per-feature values were recomputed directly and the equal-feature pair/existential aggregates checked against the archive.

| Family | Mean unanimous points; coverage range | Pair x₁ / x₂ / equal | Existential x₁ / x₂ / equal | Near-zero x₁ / x₂ |
|---|---|---|---|---|
| Linear | 5,840.26; 53.75–89.96% | 0 / 0 / 0% | 0 / 0 / 0% | 0 / .0445% |
| Interaction | 5,195.78; 50.68–81.33% | 4.4098 / 9.4948 / **6.9523%** | 19.1191 / 35.0102 / 27.0646% | .0006 / .0029% |
| Nuisance | 5,249.00; 50.59–80.35% | 0 / 0 / 0% | 0 / 0 / 0% | 0 / .0143% |

The original shared-label-conditioned matched Interaction mean is **6.6507%** on mean 7,821.21 points, while its within-family unanimous mean is **6.9523%** on mean 5,195.78 points. The two estimates have different conditioning and denominators. The unanimous analysis was prespecified supporting work, not a replacement primary contrast.

At γ = 2 relative cap, predictive ambiguity was **26.9968% Linear** and **34.3875% Nuisance**. The paired Nuisance − Linear contrast is **+7.39075 pp**, descriptive 95% interval **[6.47572, 8.30578] pp**; 97 positive and 3 negative seeds. Both families' original-feature pairwise and existential disagreement is exactly zero on the primary matched points; their mean conditioned near-zero original-feature fractions are .0202% and .0072%, respectively. Matched coverage is 97.7651%. Archived comparable ambiguity percentages at γ = 2 are common-cap 26.9968%/37.481%, population 30.5875%/36.825%, and intersection 22.6406%/28.3713% for Linear/Nuisance. At γ = 0 relative cap the values are 29.047%/36.6575%. This measured separation concerns predictive ambiguity and **strict original-feature attribution signs**; it does not establish general explanation stability.

The actual [Credit preprocessing](../multiplicity_pilot/run.py) uses `PAY_0` first and `np.log1p(LIMIT_BAL)` second, before splitwise training-only standardization. Thus the archived x₂ effect is the transformed credit-limit feature. Across the 20 **overlapping** archived splits, with 100% matched coverage:

| Credit family | Pair x₁ / x₂ / equal | Existential x₁ / x₂ / equal | Unanimous pair / existential | Near-zero x₁ / x₂ | Mean eligible β₁ +/−/0 | Mean eligible β₂ +/−/0 |
|---|---|---:|---:|---|---|---|
| Linear | 0 / 30.0702 / **15.0351%** | 0 / 99.9842 / 49.9921% | 15.3165 / 50.0000% | 0 / 13.4344% | 86.45 / 0 / 0 | 21.10 / 54.35 / 11.00 |
| Interaction | .2138 / 43.0122 / **21.6130%** | 15.7033 / 100 / 57.8517% | 22.4623 / 57.9883% | .00002 / 1.3904% | 876.10 / 0 / 0 | 291.05 / 448.40 / 136.65 |

The Linear-family x₂ disagreement corresponds to opposing eligible β₂ signs; β₁ is positive throughout these archived splits. The feature-pair selection rationale is unrecoverable. The splits overlap, population conditional label probabilities are unavailable, and this one dataset does not establish general behavior across financial datasets. No claim about the transformed credit-limit feature's predictive strength follows from these sign counts.

## P1: estimated population-risk robustness and precision

The following γ = 2 table uses the **same** evaluation points matched under all nine family-by-eligibility conditioned sets for its pair and existential columns: mean 96.7205% of the 8,000-point panel. The anchor remains the training-selected Linear reference. Ambiguity uses each full panel, as originally defined. Own-policy coverage and per-seed mean retention provide context. Retention is the mean of each replicate's intersection/training count ratio, not a ratio of aggregate means.

| Eligibility | Mean eligible L / I / N | Own-policy matched coverage | Interaction pair / existential on common nine-set points | Predictive ambiguity L / I / N | Mean training retention L / I / N |
|---|---|---:|---|---|---|
| Training relative | 79.80 / 192.02 / 259.07 | 97.7651% | 6.7090% / 27.0121% | 26.9968 / 35.0528 / 34.3875% | 100 / 100 / 100% |
| Estimated population relative | 138 / 473 / 635 | 98.4166% | 7.5145% / 30.5071% | 30.5875 / 39.8500 / 36.8250% | — |
| Intersection | 66.46 / 129.54 / 185.97 | 96.7205% | 5.9465% / 22.7892% | 22.6406 / 29.2546 / 28.3713% | 84.9567 / 74.2106 / 75.7364% |

Linear and Nuisance original-feature pairwise and existential values remain zero on these common points under all three policies. The estimated population-eligible sets are **not exact** population sets. Their distinct numerical uncertainty comes from the two risk integration panels; training variation comes from the 100 paired training replicates conditional on that fixed cache and evaluation panel. These sources should not be pooled.

For γ = 2 Linear, the risk manifest's 99th-percentile independent-panel absolute candidate difference is **.001994184611299818** against the prespecified **.002** criterion. The absolute passing margin is **.000005815388700182011** risk units, or **0.29077% of the threshold**. It passed narrowly. Panel agreement is a numerical stability diagnostic, not a formal accuracy guarantee. No integration settings or cache contents were changed, and no new population integration was run.

## Commands, artifacts, and interpretation boundaries

The main execution commands, from the repository root, were:

```bash
shasum -a 256 -c results/multiplicity_phase2/protocol.sha256
python3 -m py_compile multiplicity_pilot/phase3_stop4b_verify.py
git add -- multiplicity_pilot/phase3_stop4b_verify.py
git commit -m 'Add frozen Phase 3 STOP 4B separate verifier'
shasum -a 256 multiplicity_pilot/phase3_stop4b_verify.py
OPENBLAS_NUM_THREADS=1 uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt python -m multiplicity_pilot.phase3_stop4b_verify
OPENBLAS_NUM_THREADS=1 uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt python -m multiplicity_pilot.phase3_stop4b_diagnostics
```

The before/after SHA-256 procedures, exact source comparisons, and restricted positive-main calculation were also executed as inline Python commands; the resulting scripts or machine-readable outputs are in the [separate diagnostics directory](../results/multiplicity_phase3_stop4b_diagnostics/). The [diagnostic script](../multiplicity_pilot/phase3_stop4b_diagnostics.py) can regenerate its JSONL/CSV outputs. The committed separate verifier is suitable for a fresh session with the original result archive and pinned project dependencies. Its status and maximum differences are in [separate_verification.json](../results/multiplicity_phase3_stop4b_diagnostics/separate_verification.json). No figure or figure-data artifact was produced; the P2 visualization is NOT RUN. The archive manifests provide a complete path-by-path integrity record.

**Verified empirical findings:** Both original primary contrasts and their descriptive intervals; substantial Interaction original-feature IG disagreement in the tested γ = 2 condition; smaller but nonzero γ = 0 Interaction disagreement; Nuisance predictive ambiguity above Linear on average; substantial Nuisance **own-feature** attribution disagreement; Credit's x₂ sign disagreement; and the population-set robustness pattern under the approved estimated-risk cache.

**Established mathematical relationship:** For Linear and Nuisance raw original-feature IG, each attribution is β_j times the shared point-to-baseline displacement. In the observed primary eligible sets, no negative original-feature coefficients coexist with positive ones, preventing opposing nonzero strict signs at a fixed point. For Interaction, the cross term can reverse an IG factor even with positive main coefficients; the selected actual model pair demonstrates that mechanism. Positive score-SD normalization preserves signs. These are properties of the formulas and observed sets, not universal claims about every model in a family.

**Plausible but unverified interpretations:** The interaction's informativeness, the larger family flexibility, coefficient geometry, and class-relative eligibility may jointly shape the observed contrast. Matched augmented dimensions and added-feature marginals do not causally isolate these contributions. A spatial concentration of disagreement has not been examined; the P2 visualization remains NOT RUN.

**Contradicted or qualified interpretations:** “Nuisance explanations are stable” is contradicted by IG_z disagreement. “Linear explanations have no sign disagreement” is contradicted by Credit x₂. “Nuisance original-feature disagreement is always zero” is qualified by γ = 0 common-cap seed 31080. “The two identical primary contrasts are independent confirmations” is false. “Zero strict sign disagreement means identical explanations” is unsupported. “γ alone isolates interaction informativeness” is unsupported because fits, labels, anchors, eligible sets, and matched populations change.

**Remaining limits:** One synthetic generator, one fixed evaluation panel, a finite coefficient grammar, fixed IG conventions, a risk estimate that narrowly passed one precision criterion, overlapping Credit splits, unavailable Credit population probabilities, and no recovered Credit feature-pair selection rationale. The verified findings can support subsequent manuscript work, but this report does not select a final narrative or prescribe a title, abstract, or hierarchy. The student must review this interim report before any P2 analysis or manuscript revision.
