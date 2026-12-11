# Paper reproduction

**Feature Interactions and Attribution Disagreement in Finite Classifier Families**

[Compiled paper](main.pdf) | [LaTeX source](main.tex) | [Bibliography](references.bib)

## Build the paper

The current source uses the included ICML 2024 style files and two figure PDFs under `artifacts/`. Install a LaTeX distribution providing pdfLaTeX, BibTeX, and latexmk, then run:

```sh
cd paper
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```

The December 10 manuscript is 10 pages. Earlier review reports describe earlier snapshots; their page counts and editorial findings don't certify the current manuscript. Course submission requirements remain unverified.

## Experiment environment

From the repository root:

```sh
uv venv --python 3.13.7
uv pip install -r multiplicity_pilot/requirements.txt
.venv/bin/python -m pytest -q tests/test_multiplicity.py tests/test_multiplicity_phase2.py tests/test_multiplicity_phase3.py
```

Synthetic data are generated locally. Credit uses the public UCI Credit Default archive, downloaded by the runner into `data_cache/multiplicity/uci-credit.zip` and checked against a pinned SHA-256. The cache is excluded from Git.

## Saved evidence

The current results live in `results/multiplicity_phase3_confirm/`, `results/multiplicity_phase3_stop4b_diagnostics/`, and `results/multiplicity_phase3_p2/`. The confirmatory archive contains per-seed arrays and JSONL records, Credit splits, risk estimates, and validation summaries. Diagnostic and P2 folders include before/after SHA-256 manifests, independent checks, sensitivity results, and figure data.

The [Phase 3 protocol](../docs/plans/multiplicity_phase3.md), [configuration](../multiplicity_pilot/phase3_config.json), and [results report](../docs/multiplicity_phase3_results.md) define the run. Historical Phase 2 evidence remains in `results/multiplicity_phase2/`. Historical review documents and manuscript versions retain their original dates and scope.

## Regenerate the displayed figures

From the repository root, using the environment above:

```sh
.venv/bin/python paper/plot_readable_figure.py
.venv/bin/python paper/plot_technical_figure.py
```

Both scripts read the committed `results/multiplicity_phase3_p2/figure/` data and selection metadata.

## Repeat experiments

The CLI exposes `risk`, `synthetic`, and `credit` subcommands:

```sh
.venv/bin/python -m multiplicity_pilot.phase3_cli --help
```

Use separate output directories to preserve the archived results. Confirmatory risk integration uses 400,000 observations per panel; synthetic runs use 100 replicates and the frozen settings. Rerunning the study can take substantial CPU time. The earlier `build_artifacts.py` generates historical Phase 2 exhibits; the current main figures use the plotting scripts above.
