# Phase 3, Stage 5A: post-confirmatory P2 results

November 28, 2026. **STOP 5A.** These are exploratory checks after the confirmatory Phase 3 run. The confirmatory primary contrasts and their reported values remain unchanged. No population-risk integration, Credit run, or manuscript revision was performed here.

## A1. Half-step grid

The grid generator enumerates integer coordinates from `-radius` through `radius` and reduces positive multiples to one canonical score. Radius 4 with coefficient step 0.5 spans [−2, 2]. This is the half-step grid, not the quarter-step radius 8. All other settings came from the frozen configuration: γ = 2, ε = 0.02 (8 training errors), 100 training seeds 31001–31100, the original 8,000-point evaluation panel, the same nuisance generator, training-mean baseline, score-SD normalization, and strict sign tolerance 10⁻⁶. The class-relative cap and shared Linear-reference label were recomputed on the half-step grid.

| Family | Raw candidates | Canonical candidates | Mean optimum errors (range) | Mean absolute cap (range) | Mean eligible (range) | Original-feature conditioned pair / existential |
|---|---:|---:|---:|---:|---:|---:|
| Linear | 729 | 578 | 102.78 (84–122) | 110.78 (92–130) | 14.70 (4–29) | 0 / 0% |
| Interaction | 6,561 | 5,856 | 87.50 (65–111) | 95.50 (73–119) | 29.90 (3–128) | 6.899 / 22.992% |
| Nuisance | 6,561 | 5,856 | 102.13 (82–118) | 110.13 (90–126) | 33.49 (6–86) | 0 / 0% |

The Linear and Interaction canonical counts match the Phase 2 half-step counts. Nuisance has the same canonical grid as Interaction. The two original-feature contrasts, Interaction − Linear and Interaction − Nuisance, are both **+6.899 percentage points** on this grid because Linear and Nuisance each have zero strict original-feature sign disagreement. They are one numerical finding, not separate confirmations. Mean matched coverage is 7,791.05 of 8,000 points (97.388%), compared with 7,821.21 (97.765%) on the quarter-step grid.

Paired half-step minus quarter-step mean differences across the 100 seeds are below. Each percentage-point difference is computed within a seed before averaging. The quarter-step values come from the stored confirmatory JSONL, not from a new confirmatory run.

| Measure | Linear | Interaction | Nuisance |
|---|---:|---:|---:|
| Optimal training errors | +1.53 | +2.65 | +2.10 |
| Absolute cap errors | +1.53 | +2.65 | +2.10 |
| Eligible models | −65.10 | −162.12 | −225.58 |
| Predictive ambiguity, full panel (pp) | −2.679 | −3.379 | −2.485 |
| Conditioned original-feature pair disagreement (pp) | 0 | +0.248 | 0 |
| Conditioned original-feature existential disagreement (pp) | 0 | −3.769 | 0 |

Both paired primary-contrast changes are +0.248 pp. Mean matched count changes by −30.16 points. Nuisance IG_z, reported separately from the original-feature averages, is 9.562% pairwise and 81.020% existential on the half-step matched conditioned points. Its paired changes are −8.485 and −17.316 pp against the quarter-step grid. The smaller candidate set has lower existential disagreement, but the Interaction pairwise average is slightly higher. The half-step check therefore does not establish convergence to continuous coefficients.

The Linear reference model changes in 92 seeds. Its labels change on a mean 295.18 evaluation points, with a change in 92 seeds. Original-grid and half-step matched membership differs in 90 seeds, by a mean 179.8 points. The estimate changes both because the eligible models change and because conditioning and matched points can change.

As a separate sensitivity, I fixed the archived quarter-step Linear anchor and retained only points matched under **both** grids. This leaves a mean 7,760.71 points. Interaction pairwise disagreement is 6.689% on the quarter-step grid and 6.917% on the half-step grid, a paired mean difference of +0.228 pp. This check removes changes in reference labels and matched-point membership from that comparison. It remains exploratory.

## A2. Feature-space figure

![Seed 31001 feature-space figure](../results/multiplicity_phase3_p2/figure/seed31001_feature_space.png)

The [column-width PDF](../results/multiplicity_phase3_p2/figure/seed31001_feature_space.pdf) uses training seed 31001 and the original 8,000-point panel. Dark points in the binary panels mark Interaction predictive ambiguity and unanimity. The two color panels show conditioned pairwise strict normalized-IG sign disagreement for x₁ and x₂, each on a 0–0.5 pair-probability scale. Red crosses mark points where the conditioned Interaction subset is empty (174 points); they are undefined, not zero. The black dashed line is the γ = 2 Bayes boundary. Colored lines are the analytic-factor zero crossings for 3 eligible models, chosen by the 10th, 50th, and 90th ranked β₃/β₂ ratios among models with β₂ ≠ 0 (IDs 36076, 36041, 38624). The x₁ panel uses β₁ + β₃(x₂ + b₂)/2 = 0; the x₂ panel uses β₂ + β₃(x₁ + b₁)/2 = 0. Axis units are the synthetic predictors' standard-normal units. The baseline is the seed's training mean; τ = 10⁻⁶ normalized score units.

For this seed, predictive ambiguity follows a region around parts of the Bayes boundary and extends beyond it. The strongest x₁ disagreement is a horizontal band at low x₂; x₂ disagreement is a vertical band at low x₁. These bands overlap the selected zero-crossing lines, but they do not trace one line exactly. The 3 lines represent selected models among 167 eligible Interaction models. The figure does not establish a general spatial law. The plotted seed's conditioned original-feature pair mean, 6.058%, matches its stored confirmatory result to 10⁻⁹.

## A3. Quarter-step Nuisance IG_z distribution

This distribution uses the **existing quarter-step** γ = 2, class-relative, conditioned diagnostic. Across 100 seeds, the per-seed pairwise disagreement has min/Q1/median/Q3/max **0 / 11.736 / 18.367 / 23.089 / 39.780%** and mean **18.047%**. Seed 31001 is 2.755%, so it is low relative to this distribution. The highest seeds are 31014 (39.780%), 31069 (35.359%), 31084 (34.348%), 31038 (33.389%), and 31039 (31.234%). The top 10 seeds contribute 17.64% of the sum of the 100 seed values; excluding them leaves a 16.515% mean. The distribution is close to symmetric by the measured third standardized moment (0.018); its mean and median are close, and 51 seeds lie above the mean. No single high seed drives the 18.047% mean.

## Artifacts, checks, and archive integrity

- [Half-step replicates](../results/multiplicity_phase3_p2/half_step/replicates.jsonl), [per-seed paired table](../results/multiplicity_phase3_p2/half_step/paired_seed_results.csv), and [machine summary](../results/multiplicity_phase3_p2/part_a_summary.json) contain the reported numbers. The 100 half-step NPZ files are in `results/multiplicity_phase3_p2/half_step/`.
- [Figure data](../results/multiplicity_phase3_p2/figure/seed31001_feature_space_data.npz) and [model selection and metric check](../results/multiplicity_phase3_p2/figure/selection_and_checks.json) preserve the figure inputs. The A3 source is the existing `results/multiplicity_phase3_stop4b_diagnostics/nuisance_attribution_replicates.jsonl`.
- Each quarter-step seed's recomputed Interaction pair mean and matched count matched its stored result within 10⁻⁹ and exactly, respectively. The corresponding half-step recomputation also matched its saved record. The existing Nuisance IG_z pair values matched the confirmatory records within 10⁻⁹. No stop-on-discrepancy numerical mismatch occurred.
- [Before](../results/multiplicity_phase3_p2/confirmatory_before_sha256.json) and [after](../results/multiplicity_phase3_p2/confirmatory_after_sha256.json) SHA-256 manifests match exactly: **`1c17b1092057c97d50599827b89fe17f27492ce0d665d4446e53866962b963d4`** for each sorted path-to-file-hash map. The [comparison](../results/multiplicity_phase3_p2/archive_comparison.json) records no file added, removed, or changed during Stage 5A. All 239 files in the prior frozen archive manifest retain their hashes. A pre-existing `.DS_Store` made the directory contain 240 files at both Stage 5A checks; it was left untouched. The frozen configuration still hashes to `66bc17373a0cfd45a5657d9b18f465966b77cac0fdb55cb473819fe06bcb9382`. All 3 Phase 2 frozen-file checks passed.

Commands run from the repository root, with the pinned requirements:

```bash
OPENBLAS_NUM_THREADS=1 uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt python -m multiplicity_pilot.phase3_p2 half-step
OPENBLAS_NUM_THREADS=1 uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt python -m multiplicity_pilot.phase3_p2_figure
OPENBLAS_NUM_THREADS=1 uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt python -m multiplicity_pilot.phase3_p2_summary
shasum -a 256 -c results/multiplicity_phase2/protocol.sha256
python3 -m py_compile multiplicity_pilot/phase3_p2.py multiplicity_pilot/phase3_p2_figure.py multiplicity_pilot/phase3_p2_summary.py
```

The figure PNG was inspected at its final column width. **STOP 5A:** Part B has not started and awaits the student's review.
