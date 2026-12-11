# Final claim-to-evidence map

December 4, 2026. Source lines refer to `paper/main.tex`; pages refer to `paper/main.pdf`. The full number-to-field mapping is in `manuscript_final_number_checklist.md`. The complete quantitative location ledger is `manuscript_final_location_ledger.md`. The original full-precision evidence map remains `multiplicity_phase3_stop5b_claims.md`; its old manuscript locations are superseded here.

| Claim | PDF page; source line | Evidence |
|---|---|---|
| Abstract's primary, unanimous and nuisance-feature findings | 1; 18 | Confirmatory `validation_summary.json:primary`; `analysis_summary.json:synthetic.2.relative`; STOP 4B `diagnostic_summary.json:nuisance_feature.2.relative` |
| Actual pair in introduction and Table 2 | 1, 3, 5, 7; 23, 82–83, 130 | `results/multiplicity_phase3_stop4b_diagnostics/actual_eligible_model_example.json` |
| Prior literature and restricted consensus comparison | 1–2, 7; 29–36, 125–126 | Final citation checklist; original full-text source sections |
| Families, candidate grid, weighting and canonicalization | 2, 7; 38–48, 127–128 | `multiplicity_pilot/phase3.py:design,fit_family`; `core.py:score_grid`; frozen config |
| IG formulas and disagreement measures | 2–3; 51–65 | `phase3.py:attributions,reduce_family,summarize_reduction`; analytic integration |
| Synthetic, Credit, risk and grid protocols | 3; 67–74 | Frozen config; confirmatory synthetic/Credit/risk metadata; `phase3_p2.py` |
| Simplified one-run display | 4; 76 | P2 figure `seed31001_feature_space_data.npz`, `selection_and_checks.json`; `paper/plot_readable_figure.py` |
| Primary table and two identical planned contrasts | 3, 5; 79–80 | Confirmatory `validation_summary.json:primary`; `analysis_summary.json:synthetic.2.relative.families` |
| Within-Interaction unanimous-prediction result | 3; 82 | Confirmatory `analysis_summary.json:synthetic.2.relative.families.interaction.unanimous_pair`; STOP 4B `diagnostic_summary.json:unanimous` |
| Credit feature result | 3, 7; 85, 132 | STOP 4B `diagnostic_summary.json:credit.linear` |
| Nuisance predictive ambiguity and separate IGz result | 3, 5; 87–89 | STOP 4B `diagnostic_summary.json:nuisance_predictive_ambiguity,nuisance_feature.2.relative`; P2 `part_a_summary.json` |
| Positive-main restriction and Nuisance exception | 3–4, 7; 91, 132 | STOP 4B `positive_main_restriction_summary.json`; confirmatory synthetic seed 31080, gamma=0 |
| Generator comparison | 4; 96 | STOP 4B `diagnostic_summary.json:gamma_paired`; confirmatory `analysis_summary.json:synthetic.0.relative` |
| Eligibility and estimated population results | 4, 7; 98, 134–136 | Confirmatory `analysis_summary.json:synthetic.2.all_definitions`; STOP 4B `diagnostic_summary.json:risk_precision_margin` |
| Exploratory half-step and fixed-reference comparisons | 5, 7; 100, 137–139 | P2 `part_a_summary.json`; `part_b_reporting_clarifications.json` |
| Formula interpretation and limitations | 5–6; 105–116 | Verified formulas and evidence above; STOP 4B report and final citation checklist |
| Conclusion | 6; 118–119 | Restricted synthesis of primary, nuisance and sensitivity findings |
| Mean eligible counts | 7; 133 | Confirmatory `analysis_summary.json:synthetic.2.relative.families.*.eligible_count.mean` |
| Earlier decomposition and boundary localization | 7–8; 140–147 | Phase 2 `paired_summary.csv`, `paired_draws.csv:removed_far_share`, `bayes_panels.csv:near_n,n` |
| Separate implementation and its limits | 5, 8; 116, 152–153 | `docs/multiplicity_phase3_stop4_diagnostics.md`, P0 verification; `phase3_stop4b_verify.py`; stored `separate_verification.json` |
| Earlier noise, strength and search checks | 8; 154–157 | Phase 2 `noise_summary.csv`, `paired_draws.csv`, `sampling_summary.csv`, `exact.csv` |
| Original detailed spatial display | 9; 160–161 | Original unchanged `paper/artifacts/seed31001_feature_space_2x2.pdf` and original script |

## Final PDF inspection

All 9 pages were rendered and inspected. Page 1: title, abstract and introduction are legible. Page 2: related work and methodology, including equations, fit the columns. Page 3: design and primary findings are legible. Page 4: simplified spatial figure has visible feature titles, scale and undefined markers. Page 5: primary table, worked pair, nuisance table, sensitivity results and discussion fit. Page 6: conclusion and bibliography fit. Page 7: appendix definitions, calculations, counts and grid tables fit. Page 8: earlier diagnostics and verification are legible. Page 9: original detailed figure is legible on its own appendix page. No clipped text, overlapping elements, overfull boxes, unresolved cross-references or missing citations were found. The final log has no LaTeX warnings. Main text ends on page 6; references share page 6; appendix occupies pages 7–9.

## Integrity

All 400 pre-existing files in the four results/diagnostics roots matched the before-edit SHA-256 snapshot. The frozen Phase 3 configuration hash and all three Phase 2 protocol files matched. No experiments were run. See `manuscript_editorial_revision_report.md` for scope, unresolved course-specific requirements and preserved backup location.

Final copyedit: source line numbers and section/figure/table labels remain unchanged. The mechanism paragraph continues onto page 4; the expanded Monte Carlo wording is on page 5, with its exact margin on page 7. Every page of the final nine-page PDF was re-rendered and visually inspected. The log has no overfull-box, missing-citation or undefined-reference warnings. The full ordered numeric-token list and citation-key list match the preserved pre-copyedit source.
