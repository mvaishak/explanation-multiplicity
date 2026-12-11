# Technical-core checkpoint

December 2, 2026. This is the single intermediate review requested after Pass 1. The abstract, introduction, related work, discussion, and conclusion are clearly marked placeholders. No experiment, new dataset, new model family, new attribution method, or new sensitivity analysis was run for this checkpoint.

## Deliverables

| Item | Path |
|---|---|
| LaTeX technical core | `paper/main.tex` |
| Compiled technical-core PDF | `paper/main.pdf` |
| ICML 2024 style and bibliography | `paper/icml2024.sty`, `paper/icml2024.bst`, `paper/forloop.sty`, `paper/references.bib` (the existing TeX dependencies remain in `paper/`) |
| Main-text and appendix tables | Embedded in `paper/main.tex` and `paper/main.pdf` (Tables 1–6) |
| Re-laid feature-space figure | `paper/artifacts/seed31001_feature_space_2x2.pdf`; plot source `paper/plot_technical_figure.py` |
| Claim-to-evidence map with core page/line locations | `docs/multiplicity_phase3_stop5b_claims.md` |
| Main-text number checklist | `docs/manuscript_core_number_checklist.md` |
| Technical citation checklist | `docs/manuscript_core_citation_checklist.md` |
| One-page student explanation | `docs/manuscript_core_student_explanation.md` and `.pdf` |

## Verification

- `latexmk -g -pdf -interaction=nonstopmode -halt-on-error main.tex` completed with the ICML 2024 style and named author. The PDF has 6 pages. Pages 1–5 contain the technical main text and feature-space figure; references and appendix share page 6. Framing placeholders occupy space on pages 1 and 6. Page 4 has substantial unused space because the full-width figure starts page 5. The final pass should reflow this layout when the framing sections are written.
- Every PDF page was rendered and visually inspected. Text, equations, tables, and figure are legible; no clipping or overlapping labels were found. The build log has no overfull boxes, undefined references, or LaTeX errors. The separate student explanation renders as 1 readable page.
- The figure reads the existing archived NPZ data. It asserts panel size, matched count, ambiguity and unanimity counts, and representative IDs against `selection_and_checks.json`. The plotted selected IDs are 36076, 36041, and 38624. The Bayes boundary and analytic-factor curves use the already documented generator and model coefficients; no new zero-crossing analysis was performed.
- All quantitative claims in the technical main text were checked against the sources named in the number checklist. The appendix's additional Phase 2 boundary, noise, strength, and search values were checked against the corresponding CSV records and added to the claim map.
- The frozen config SHA-256 is `66bc17373a0cfd45a5657d9b18f465966b77cac0fdb55cb473819fe06bcb9382`. All 239 scientific files in `results/multiplicity_phase3_confirm/` match the frozen path-by-path SHA-256 manifest. All three files in `results/multiplicity_phase2/protocol.sha256` passed. These checks passed before manuscript edits and again at this checkpoint. `.DS_Store` exists separately as filesystem metadata and is excluded from the 239 scientific files. Its checkpoint SHA-256 is `9c05c89aa1314311e6c9cefc39a32faa2394f4d41cc4da6f32f25afb2b1918f5`; changes to this metadata file are not scientific-output mismatches.

## Issues for the student's review

There is no unresolved numerical or mathematical discrepancy in the technical core. The Credit feature-pair selection rationale cannot be recovered. Estimated population-risk membership has numerical integration uncertainty; one precision check passed narrowly. The separate verifier was implemented by the same agent, so it is not external validation. The half-step check is exploratory and applies to two finite grids. The citation checklist covers the three references cited in the core; framing citations and Ewald's final bibliographic record belong to Pass 2. The student should review the paper's definitions, source numbers, and cited passages before approving Pass 2.
