# DSC 291 final paper reproduction

**How Training-Error Caps Shape Predictive Multiplicity Across Nested Classifiers**

- [Compiled paper](main.pdf), [LaTeX source](main.tex), [bibliography](references.bib)
- [Pre-revision PDF](versions/pre-revision-4f54777/main.pdf), [pre-revision source](versions/pre-revision-4f54777/main.tex), [revision log](../docs/paper_revision_log.md), [final review](../docs/paper_final_review.md)
- [Scientific audit](../docs/final_scientific_audit.md), [frozen claim ledger](../docs/final_claim_ledger.md), [literature comparison](../docs/final_related_work.md), [evidence map](../docs/final_evidence_map.md)
- [Paper figures, table rows, and recalculated values](artifacts/)

## Build from the delivered assets

Use a LaTeX distribution with pdfLaTeX, latexmk, BibTeX, and the forloop package required by the ICML style. If the distribution lacks forloop.sty, install forloop through its package manager (for TeX Live, run tlmgr install forloop). The official author kit supplies the style, BibTeX style, and local algorithm and header dependencies included here.

~~~bash
cd paper
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
~~~

The paper uses the unmodified [official ICML 2026 style](https://media.icml.cc/Conferences/ICML2026/Styles/icml2026.zip) in its attributed preprint mode. The archive SHA-256 is 8b29290f5828e176debb57ea9cc00252502973d55ea561a2f18a7f0a326bfc6c. The available course brief calls for a short paper in the ICML template, due December 12, 2026. A course-specific template release, exact page limit, author list, and AI-use policy remain unverified. The paper uses one author and includes an AI assistance disclosure.

## Regenerate the exhibits

From the workspace root, with uv and Python 3.13.7:

~~~bash
shasum -a 256 -c results/multiplicity_phase2/protocol.sha256
shasum -a 256 -c paper/artifacts/claim_ledger.sha256
uv run --no-project --python 3.13.7 \
  --with-requirements multiplicity_pilot/requirements.txt \
  python paper/build_artifacts.py
~~~

The builder reads exact.csv and sampling.csv.gz from [the Phase 2 directory](../results/multiplicity_phase2/), recalculates paired effects and search comparisons, and writes the paper assets. It redraws the spatial map from the archived evaluation coordinates and verified per-draw ambiguity masks. The [evidence map](../docs/final_evidence_map.md) gives the filters and source paths for each exhibit.

## Reproduce the study in a fresh directory

The [frozen protocol](../docs/plans/multiplicity_phase2.md), [Phase 2 settings](../multiplicity_pilot/phase2_config.json), and [pilot settings](../multiplicity_pilot/config.json) define the design. Synthetic data are generated locally. The runner uses the [UCI Credit Default archive](https://archive.ics.uci.edu/dataset/350/defaultofcreditcardclients), cached at data_cache/multiplicity/uci-credit.zip. It downloads the archive if needed and verifies SHA-256 56c885f84457f6680f8438f02bfcdac9579323d8a94465ee5f26e32baa727602.

~~~bash
export OPENBLAS_NUM_THREADS=1
repeat_dir=$(mktemp -d)
uv run --no-project --python 3.13.7 \
  --with-requirements multiplicity_pilot/requirements.txt \
  python -m multiplicity_pilot.phase2 --out "$repeat_dir"
uv run --no-project --python 3.13.7 \
  --with-requirements multiplicity_pilot/requirements.txt \
  python -m multiplicity_pilot.phase2_summary "$repeat_dir"
uv run --no-project --python 3.13.7 \
  --with-requirements multiplicity_pilot/requirements.txt \
  python -m multiplicity_pilot.phase2_verify results/multiplicity_phase2 --repeat "$repeat_dir"
~~~

The verifier compares exact counts, sampled counts, splits, and unpacked archive content. It also checks membership, nesting and coverage invariants and independently replays selected development cases. [Phase 2 validation log](../results/multiplicity_phase2/validation.log) · [Summary reproduction log](../results/multiplicity_phase2/summary_reproduction.log)
