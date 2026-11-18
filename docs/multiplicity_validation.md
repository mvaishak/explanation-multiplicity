# Predictive multiplicity validation

## Verified measurements

All 19 focused tests passed. The complete repository suite passed all 44 tests when run with the existing rare-rule dependencies available. The exact toy used a separate standard-library implementation to verify training error for every rule, the eligible set, the per-example ambiguity mask, the complete pairwise Hamming matrix among eligible rules, ambiguity, and discrepancy. Both analytic cases matched. The toy calculation ran before either substantive phase. [Tests](../tests/test_multiplicity.py) · [Independent calculation](../multiplicity_pilot/verify.py) · [Toy outputs](../results/multiplicity/toy_exact.json)

Tests cover integer risk and inclusive thresholds, ε=0 ties, both disagreement metrics, prediction duplicates, corruption, clean evaluation labels, the interaction term and prevalence calibration, disjoint partitions, nested predictions, deterministic streams, sampled lower bounds, search status, and aggregation over paired draws. No numerical optimizer defines a model set. The exhaustive path distinguishes a proved empty set from an empty incomplete search and assigns neither case a zero multiplicity estimate. The reported sampled subsets all include a feasible reference. [Measurement code](../multiplicity_pilot/core.py)

The output checker independently read all 2,160 synthetic cells per run and checked key uniqueness, eligibility counts and reference membership, set inclusion across increasing ε, common-cap consistency, agreement of ambiguity under two admissible references, and discrepancy monotonicity under the shared reference. It checked that the real split partitions all 30,000 source rows and that sampled disagreement never exceeded exact disagreement. The runner also checks the pointwise inclusion of the sampled ambiguity mask. These checks cover all 400 toy and 960 real sampling rows. [Output checker](../multiplicity_pilot/check_outputs.py)

## Corrective runs

- One test initially compared the tree prediction count with the length of a 3-field return tuple. The corrected assertion checks the rule-array length. The resulting tree domain has 1,952 distinct prediction functions.
- The first pipeline run completed the toy and synthetic phases and stopped before any real-data result. The loader searched for `Y` in the human-readable header row. The original XLS has `Y` in its variable-code row and `default payment next month` in the descriptive row. The correction uses the descriptive header.
- Before the first completed run, canonicalization merged the zero score with the positive constant, which both predict 1 everywhere. The linear and expanded candidate counts each fell by 1. Comparing the initial synthetic table with the corrected run, 1,680 class-size entries and 628 reference IDs changed. Every other synthetic table field, including the eligible counts, risks, and all outcome metrics, matched. The ID changes reflect reindexing.
- The first completed results and a clean rerun matched. The real figure was then adjusted to show one shared accuracy series with decimal tick labels. Two full runs with that final plotting code produced byte-identical scientific artifacts. The initial full-suite command had stopped during collection because the existing root requirements omit pandas. Supplying it for the full-suite run resolved collection.

## Clean rerun

The final two runs used Python 3.13.7 on macOS arm64. The second run matched all 28 scientific files byte for byte, including model grids, set memberships, per-seed cells, bootstrap summaries, and the 5 figures in PNG and SVG. Wall-clock runtime varied. The first final run took 11.93 seconds across phases, and the second took 11.08 seconds, both with the UCI archive already cached. The protocol and config hashes match their pre-run values. [Primary runtime](../results/multiplicity/runtime.json) · [Rerun record](../results/multiplicity/reproduction.json) · [Frozen hashes](../results/multiplicity/protocol.sha256)

Run from the repository root. The runner creates its output directory and downloads the UCI ZIP if missing. The archived source SHA-256 is `56c885f84457f6680f8438f02bfcdac9579323d8a94465ee5f26e32baa727602`.

```bash
uv run --no-project --python 3.13.7 \
  --with-requirements multiplicity_pilot/requirements.txt \
  python -m pytest tests/test_multiplicity.py -q

shasum -a 256 -c results/multiplicity/protocol.sha256

repeat_dir=$(mktemp -d)
OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg uv run --no-project --python 3.13.7 \
  --with-requirements multiplicity_pilot/requirements.txt \
  python -m multiplicity_pilot.run --out "$repeat_dir"

python3 -m multiplicity_pilot.check_outputs results/multiplicity "$repeat_dir"
```

The full repository suite used `uv run --no-project --python 3.13 --with-requirements requirements.txt --with xlrd==2.0.2 --with pandas --with folktables python -m pytest -q`. Exact numerical reproduction was verified in the recorded environment. Binary figure and floating-point equality across platforms is unverified.

## Limits on inference

- Exactness applies to the declared finite grids and evaluation inputs. Coefficient bounds, grid resolution, feature choice and tree threshold placement can change what classifiers are available. The score code canonicalizes positive multiples and the duplicate constant, and the tree class deduplicates exactly over its feature cells. Distinct observed vectors describe the observed rows and can merge functions that differ elsewhere.
- Synthetic intervals have 4 degrees of freedom and are conditional on a fixed test sample. Unadjusted intervals across the factorial grid are descriptive. The shared uniforms make the contrasts paired. Changes in γ can also change Bayes geometry and intrinsic uncertainty. The experiment controls prevalence and feature correlation, with no separate manipulation of either.
- The UCI analysis uses one split, two predictors, an observational label and a narrow grammar. Bootstrap intervals cover conditional test-row variability. They do not include training variation or search incompleteness. A bootstrap maximum over many witnesses is a descriptive interval when the maximizing witness is unstable or tied.
- Discrepancy can change when the reference changes. The expanded class at its own optimum can exclude the linear reference. The shared-reference contrast is available at the common cap, where both references are feasible. The cap is set by the linear training optimum and changes across draws and data conditions.
- The sampled coverage results characterize uniform proposals drawn before filtering. A risk-guided or witness-directed search could perform differently. A narrow conditional test interval around a sample estimate gives no guarantee about unsampled models.

The main finite-class comparison clears the pilot decision criteria. Finer-grid sensitivity is the priority for the final paper. [Decision and paper outline](multiplicity_decision.md)
