# Phase 3 technical validation, STOP 3

November 27, 2026. Stage 3 implementation and technical pilots only. No Phase 3 confirmatory training seed, evaluation seed, integration seed, or archived Credit split was executed. The proposed frozen configuration awaits student approval before Stage 4.

## Implementation and files

| File | Role |
|---|---|
| `multiplicity_pilot/phase3.py` | Unchanged Phase 2 grid reused for L/I/N; independent nuisance RNG; continuous scores; analytic IG; score-SD normalization; completeness; training fits; streaming sign and conditioning reductions. |
| `multiplicity_pilot/phase3_risk.py` | Conditional-probability risk estimator, prediction reuse across γ, independent-panel diagnostics, candidate-keyed cache. |
| `multiplicity_pilot/phase3_run.py` | Synthetic and Credit partitions, shared linear-reference anchor, common/training/population/intersection sets, matched coverage, per-family metrics and the 2 fixed contrasts. |
| `multiplicity_pilot/phase3_cli.py` | Risk, synthetic, and Credit commands. Saves per-replicate JSONL and NPZ arrays plus configuration, hashes, and runtime metadata. Confirmatory commands are implemented but were not run. |
| `multiplicity_pilot/phase3_config.json` | Proposed STOP 3 freeze: 100 training replicates, 400,000 rows per independent integration panel, seeds and all primary conventions. |
| `tests/test_multiplicity_phase3.py` | New mathematical, RNG, cache, conditioning, and output tests. |
| `results/multiplicity_phase3_pilot/` | Technical risk caches, precision summaries, batching measurements, 5-seed diagnostics, full-size single-replicate timing, and pilot CLI archives. |

The Phase 2 runner, configuration, result files, manuscript, and reproduction records were not edited. `shasum -a 256 -c results/multiplicity_phase2/protocol.sha256` passed for the 3 frozen files. No new dependency was introduced.

## Commands and validation results

Executed from the repository root:

```bash
uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt python -m pytest tests/test_multiplicity_phase3.py -q
OPENBLAS_NUM_THREADS=1 uv run --no-project --python 3.13.7 --with-requirements requirements.txt --with-requirements multiplicity_pilot/requirements.txt --with pandas --with folktables python -m pytest -q
shasum -a 256 -c results/multiplicity_phase2/protocol.sha256
python3 -m compileall -q multiplicity_pilot/phase3.py multiplicity_pilot/phase3_risk.py multiplicity_pilot/phase3_run.py multiplicity_pilot/phase3_cli.py
git diff --check
OPENBLAS_NUM_THREADS=1 uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt python -m multiplicity_pilot.phase3_cli synthetic --stage pilot --replicates 1 --risk-dir results/multiplicity_phase3_pilot/cli_risk_manifest --out results/multiplicity_phase3_pilot/cli_synthetic
OPENBLAS_NUM_THREADS=1 uv run --no-project --python 3.13.7 --with-requirements multiplicity_pilot/requirements.txt python -m multiplicity_pilot.phase3_cli credit --stage pilot --out results/multiplicity_phase3_pilot/cli_credit
```

The final full suite passed **68/68** tests, including **22** new Phase 3 tests. Compilation, whitespace check, and Phase 2 hash check passed. Technical integration, batching, 5-seed, parity, and cache-manifest pilots were run as inline Python through the same pinned `uv` environment with `OPENBLAS_NUM_THREADS=1`; their machine-readable outputs are in the pilot directory. The full risk pilot tested 50,000, 100,000, 200,000, and 400,000 rows per independent panel on seeds **31461/31462**. Only technical training seeds **31401–31405**, evaluation seed **31451**, and technical Credit split seed **31401** were used.

Two implementation defects were found and fixed: an empty eligible set had been reported with zero predictive or existential disagreement, and NumPy scalar types broke JSON serialization of a risk summary. Undefined metrics now stay undefined and become JSON `null` in stored records. A separate test expectation for a hand-built matched-point fixture was corrected after recalculating its labels. The first 50,000-row risk arrays survived the JSON failure; their precision summary was reconstructed from those saved arrays and is marked as such. No invariant violation remains in the executed tests and pilots.

## Worked IG and disagreement example

Take baseline b = (0,0), evaluation point x = (1,1), and the 4 training-reference inputs (−1,−1), (−1,1), (1,−1), (1,1). Four retained linear scores have coefficient vectors (β₀,β₁,β₂) equal to (2,1,0), (2,−1,0), (2,0,1), and (2,0,−1). Each training-reference score SD is **1**. At x, their scores are 3, 1, 3, and 1, so all predict label 1. Their raw and normalized IG vectors are (1,0), (−1,0), (0,1), and (0,−1). All 4 satisfy completeness: their attribution sums 1, −1, 1, −1 equal their respective f(x) − f(b), since each baseline score is 2.

For either original feature, p₊ = 1/4, p₋ = 1/4, and p₀ = 1/2 at τ = 10⁻⁶. Pairwise strict opposing-sign disagreement is 2(1/4)(1/4) = **1/8** and existential disagreement is **1**. Equal feature weighting gives pairwise **1/8** and existential **1** at this point, despite unanimous binary predictions. The pairwise metric's mathematical maximum is **1/2**, achieved by 2 equally weighted positive and 2 negative attributions with no zeros.

For an interaction check, take β = (2,1,0,1) on the same reference inputs and x. Its training-reference scores are (2,0,2,4), so s = √2. The exact IG vector is (3/2,1/2), whose raw sum 2 equals f(x) − f(b) = 4 − 2. Normalized IG is (3/(2√2),1/(2√2)); its sum √2 equals f(x)/s − f(b)/s. Tests also compare interaction IG with a dense numerical path integral and check L/N formulas, constant scores, embedded linear scores, and valid positive score rescaling of normalized values and signs.

## Worked prediction conditioning

At xᴬ = (1,0) and xᴮ = (−1,0), let the training-selected linear reference score be fL = x₁, giving anchor labels (1,0). Suppose the eligible I scores are −x₁ and the negative constant −1, while an eligible N score is x₁. At xᴬ both I scores predict 0, so I's anchor-conditioned set is empty and that point is excluded from a 3-family matched comparison. At xᴮ the negative constant I score predicts the anchor label 0; L and N also have anchor-matching models. The matched set is {xᴮ}, with coverage **1/2**. The empty I metric at xᴬ is undefined, not zero. This anchor remains the original training-selected L label under population and intersected eligibility.

The implementation records unconditional full-panel, unconditional matched-panel, and conditioned matched-panel estimates separately, along with each family's empty/singleton counts, nonempty conditioned-subset sizes, matched counts, and coverage. The 10% coverage threshold is a diagnostic flag, not a representativeness guarantee. A zero-coverage replicate has undefined contrasts and cannot silently enter an aggregate.

## Candidate, RNG, and invariant checks

The quarter-step raw grid contains **4,913** L vectors and **83,521** vectors per augmented family. Retained canonical counts are **4,034 L** and **76,256 each for I and N**. Tests confirm every L vector embeds in both augmented grids at β₃ = 0, with identical scores and original-feature IG. On pilot seed 31401, all **1,613,600** L and **30,502,400** I training prediction comparisons matched the Phase 2 scorer exactly.

The original `synthetic_draw` still produces its feature, label-uniform, and flip-uniform arrays from 3 spawned generators under `SeedSequence([seed,stream])`. Nuisance draws use the separate `[seed,stream,3]` domain. Repeating the original call before and after nuisance generation gave byte-identical arrays in the test. A 20,000-row pilot check found nuisance and product marginal means/SDs within 0.05 and correlations of nuisance with x₁ and the label uniform below 0.05; independence follows from the separate RNG construction, not those finite-sample correlations. Nuisance generation never reads labels.

Across 5 technical training seeds at γ = 0 and 2, all 10 full quarter-step pilot fits passed embedded-L error equality, optimum ordering, common-cap inclusion, nonnegative common-cap predictive ambiguity gain, the cap decomposition identity, pairwise range 0–0.5, and nonempty matched coverage. The minimum training-set matched coverage was **95.2875%**; the minimum matched coverage shared by training, population, and intersected eligibility was **94.9%**. A full-size pilot replicate repeated deterministically. Tests also cover strict τ boundaries, empty and singleton subsets, fixed-anchor matching, exact pairwise hand cases, and a slow loop compared with streaming conditional counts. Existing Phase 2 tests cover partial-search bounds and their original invariants.

## Population-risk precision and cache

The estimator averages η(X)(1−ŷ) + (1−η(X))ŷ over independently seeded integration rows. Original covariates and η are shared across L/I/N, nuisance z is independent, and candidate predictions are reused for γ = 0 and 2 while risk arrays stay separate. It evaluates all 4,034 + 76,256 + 76,256 candidates, with no model-by-panel tensor. Risk caches include canonical-candidate hashes, source hashes, generator condition, seeds, sample size, score/tie conventions, and estimator version. Cache round trips succeeded; a changed candidate identity is rejected. Credit uses no population cache because its features are standardized per training split.

| Rows per independent panel | Time for both panels and all families | Maximum optimum difference | Maximum 99th-percentile candidate risk difference | Maximum eligible-set symmetric difference / union | Approved checks |
|---:|---:|---:|---:|---:|---|
| 50,000 | 17.3 s recorded wall time | 0.000464 | 0.004040 | 8.98% | Failed |
| 100,000 | 33.52 s | 0.000708 | 0.003118 | 5.34% | Failed |
| 200,000 | 66.81 s | 0.000964 | 0.002113 | 4.39% | Failed |
| **400,000** | **136.11 s** | **0.000406** | **0.001397** | **2.42%** | **All 6 class × γ checks passed** |

At 400,000 rows the L/I/N γ = 0 near-threshold candidate counts were **18/339/182**, with **2/21/9** independent-panel membership switches. The γ = 2 counts were **30/203/207**, with **0/12/6** switches. The largest p99 candidate risk difference is 0.1397 percentage points versus the approved 0.2-point criterion; the largest optimum difference is 0.0406 points versus 0.1; and the largest eligible-set symmetric difference is 2.42% versus 5%. The 2 independent panels agree under these checks, which is a numerical stability diagnostic, **not a formal population-risk accuracy guarantee**. Confirmatory integration seeds 31201/31301 must pass the same frozen checks in Stage 4; failure stops the run for review.

At 400,000 rows, all 6 compressed technical risk arrays together occupy about **4.66 MB**. A 10,000-row I-family batch comparison took **1.006/0.899/0.877/0.897 seconds** for candidate batches 64/128/256/512. The 256 batch had the lowest measured time and about **114 MB** peak RSS in that process; 512 reached about 138 MB. Timing is on this machine with one OpenBLAS thread.

## Feasibility and proposed freeze

A full-size technical synthetic replicate with cached risk took **1.09 s**, then **1.05 s** on an identical repeat, at about **361 MB** process peak RSS. The 10 full quarter-step pilot fits across 5 seeds and 2 γ values took **10.00 s** total, peak **446 MB**. One full-size technical Credit split took **3.19 s**, peak **292 MB**. The command-line synthetic pilot wrote 2 γ records, per-replicate NPZ arrays and JSONL summaries in about **2.07 s**; its output is about **1.3 MB**. The Credit command-line pilot wrote 1 split in about **3.51 s**, output about **444 KB**.

These are projections, not measured confirmatory runs: 50 synthetic replicates × 2 γ ≈ **100 s**, 100 replicates ≈ **200 s**, 20 Credit splits ≈ **70 s**, plus **136 s** for 400,000-row risk integration and validation. Total compute is roughly **5 minutes** for 50 or **7 minutes** for 100 before reruns, plotting, independent verification, and I/O headroom. Allow **10–15 minutes** and at least **1 GB RAM** for the 100-replicate run. Pilot archive sizes imply roughly **70 MB** for 50 synthetic replicates or **130 MB** for 100, plus about **9 MB** Credit and **5 MB** risk cache. These estimates vary by machine and candidate membership counts.

**Recommendation:** freeze **400,000 integration rows per independent panel** and **100 fresh synthetic training replicates**, justified solely by measured feasibility before viewing any confirmatory effect. The proposed seed list is the inclusive range **31001–31100**, with stream 0 training and stream 1 validation, shared original feature and label-uniform draws across γ = 0 and 2, independent nuisance domains, fixed evaluation seed **31101**, and confirmatory integration seeds **31201/31301**. The alternate evaluation seed **31102** remains reserved and unused. Phase 2 seeds 29101–29501 remain reserved for baseline reproduction. The exact proposal is in `multiplicity_pilot/phase3_config.json`.

## Execution matrix and remaining limits

| Work | Priority | Stage 3 status | Stage 4 status |
|---|---|---|---|
| Fresh γ = 2 L/I/N primary IG and 2 contrasts | Mandatory primary | Implemented, 5 technical pilot seeds validated | 100 confirmatory seeds not run |
| γ = 0 control, common caps, existential IG, p₀, predictive ambiguity, per-feature and unanimous subsets | Mandatory supporting | Implemented, pilot and tests exercised | Confirmatory runs not started |
| Training/population/intersection set comparison | Mandatory supporting | Implemented; 400,000-row technical risk checks passed | Confirmatory risk seeds and fits not run |
| Focused Credit L/I attribution | Mandatory supporting | Implemented; 1 technical split timed | Archived 20 splits not run for Phase 3 |
| Corrected Phase 2 search interpretation | Mandatory supporting | Archived counts reviewed at STOP 1; protocol fixes coverage and split-level wording | No new search run planned |
| Mathematical and computational validation | Mandatory | 68 tests passed; 10 technical fits and risk/cache checks passed | Independent final-output validation remains |
| Zero-vector baseline sensitivity and local-gradient diagnostic | Secondary | Baseline parameterization supports it; analysis not executed | After mandatory work if capacity permits |
| Credit validation filtering, quantiles, dominance, selected-reference deviation, Bayes-label/boundary checks | Optional | Not executed; Credit filtering has no approved threshold | May remain absent |

The confirmatory panel and risk seeds are untested, so pilot precision and coverage cannot be assumed to carry over. The one-machine runtime and memory estimates are projections. STOP 3 approval is the required gate before running the frozen configuration. ICML style release, page limit, appendix rules, and anonymity remain administrative items for manuscript preparation. The student-confirmed AI-assistance gate is satisfied; preserve truthful disclosure.
