# Final copyedit and submission check

December 4, 2026.

Deliverables: `paper/main.tex` and `paper/main.pdf`. The pre-copyedit source and PDF are preserved in `paper/versions/pre-final-copyedit-2026-12-04/`.

## Exact changes

- Abstract: defined 6.651% as the average probability that two independently sampled eligible Interaction models assign opposite signs to an original feature. Stated sampling with replacement, conditioning on the selected reference label, and equal aggregation over original features, matched points and runs. The value is not described as a percentage of evaluation points.
- Section 3.3: removed the second expansion of IG within the section. Identified completeness as a property of raw IG, whose attributions sum to f(x)−f(b). Stated that normalization by training-score standard deviation occurs before sign comparison. The normalized tolerance remains unchanged.
- Section 5.2: stated that Linear and Nuisance raw original-feature IG multiplies the coefficient by the displacement from baseline. Explained how Interaction's dependence on the other feature and its baseline can make the attribution factor negative despite a positive main coefficient.
- Sections 5.3 and 6, and Appendix E: replaced the narrow-pass shorthand with “passed by a small margin.” Explained that agreement between Monte Carlo panels supports numerical stability without establishing exact population-risk eligibility. Retained the precise recorded margin.
- Local language: replaced the compressed conditioned-disagreement phrase, explained matched-point coverage in plain language, stated that disagreement occurs without a generator interaction, and clarified that the generator comparison does not isolate the role of an informative interaction. Replaced “unrecovered selection rationale” with a direct statement that the feature-selection rationale could not be recovered.
- Expanded contractions throughout, including captions. First-person singular, title, section structure, figures, tables, mathematical definitions and scientific conclusions were preserved.

The `write-like-me` skill and its complete referenced profile were reloaded before editing. The user's current formal-register instruction takes precedence over the profile's preference for contractions.

## Verification outcomes

The ordered numeric-token list is identical before and after copyediting. Citation keys, section structure and source line count also match. The revised probability language follows the existing 2p₊p₋ definition and aggregation rules. The raw/normalized distinction and mechanism language follow the unchanged IG equations and eligible-pair calculation. No new citation claim was introduced. The numerical checklist, citation checklist, quantitative location ledger and claim map were updated.

All 400 existing files in the four result/diagnostic roots match their before-copyedit SHA-256 hashes. The three Phase 2 protocol checks passed. No experiment was run or experimental artifact modified.

`latexmk -cd -pdf -interaction=nonstopmode -halt-on-error paper/main.tex` completed successfully. The PDF remains nine pages. Every page was rendered and visually inspected: pages 1–3 contain the abstract, introduction, literature, methods and design; page 4 contains the spatial figure and mechanism; page 5 contains the primary tables and sensitivity/discussion text; page 6 contains the conclusion and references; pages 7–8 contain the supporting appendix; page 9 contains the original detailed figure. Figures, equations, tables, citations and cross-references are legible and intact. No clipping, overlaps, overfull boxes, missing citations or undefined references were found.

## Submission requirements still unverified

The project files contain no authenticated official submission brief. A connected Gmail search for DSC 291/DSC291 project or syllabus messages since September 1, 2026 returned no messages. Public searches located the [official HDSI course-offerings page](https://datascience.ucsd.edu/graduate/graduate-courses/course-offerings/), which lists Interpretable & Explainable ML, but it does not provide the final project submission requirements. Results for other DSC/CSE 291 courses were not treated as applicable instructions.

The following remain unverified against an official brief: main-text page limit and reference treatment; appendix permission and length; required template release or other formatting details; whether code/data must be submitted and in what form; and any required AI-use disclosure or accompanying documentation. ICML 2024, named author and absence of a disclosure section retain the student's explicit prior instructions. No requirement was inferred from another course or from general conference policy.
