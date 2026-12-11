# Final claim-to-evidence and layout record

December 2, 2026. PDF: `paper/main.pdf`, seven letter-size pages. Source lines refer to `paper/main.tex`; these are stable revision locators. The detailed value-to-field mapping is [the final number checklist](manuscript_final_number_checklist.md). The sentence-level literature audit is [the final citation checklist](manuscript_final_citation_checklist.md). The earlier [Stage 5B evidence map](multiplicity_phase3_stop5b_claims.md) supplies full precision and design qualifications. Its technical-core page map is superseded by this final map.

| Final claim or display | PDF page; source line | Owning evidence |
|---|---|---|
| Abstract contrast, unanimity, Nuisance own feature | p. 1; 17–19 | `results/multiplicity_phase3_confirm/validation_summary.json:primary`; `analysis_summary.json:synthetic.2.relative`; `results/multiplicity_phase3_stop4b_diagnostics/diagnostic_summary.json:nuisance_feature.2.relative` |
| Three research questions and scope | p. 1; 20–25 | `docs/multiplicity_phase3_stop5b_outline.md`, approved Stage 5B research questions; frozen design records |
| Related-work distinctions | pp. 1–2; 27–34 | Original sources and sentence-level final citation checklist |
| Finite score families, canonical grids and eligibility | p. 2; 36–47 | `multiplicity_pilot/phase3.py:design,fit_family`; `multiplicity_pilot/core.py:score_grid`; `multiplicity_pilot/phase3_config.json`; `results/multiplicity_phase2/exact.csv` |
| IG derivation, Shapley marginal averages, sign and pair definitions | pp. 2–3; 49–58 | `multiplicity_pilot/phase3.py:attributions,reduce_family,summarize_reduction`; analytic calculation for fixed baseline |
| Synthetic, Credit, risk and half-step designs | p. 3; 60–67 | Confirmatory config and synthetic/Credit/risk metadata; `multiplicity_pilot/phase3_p2.py`; UCI record |
| Selected feature-space map, exact (a)/(d) complements | p. 4; 69 | `results/multiplicity_phase3_p2/figure/seed31001_feature_space_data.npz`, `selection_and_checks.json`; plotted by `paper/plot_technical_figure.py` without data changes |
| Primary Table 1 and matched coverage | pp. 3, 5; 71–73 | `validation_summary.json:primary`; `analysis_summary.json:synthetic.2.relative.families.*.predictive_ambiguity_full` |
| Within-Interaction unanimity and worked pair, Table 2 | pp. 3, 5, 7; 75–76, 115–116 | `analysis_summary.json:synthetic.2.relative.families.interaction.unanimous_pair`; STOP 4B `diagnostic_summary.json:unanimous`; `actual_eligible_model_example.json` |
| Credit Linear feature result | pp. 3, 7; 78, 118 | STOP 4B `diagnostic_summary.json:credit.linear`; Credit metadata |
| Predictive versus original-feature Nuisance and IGz, Table 3 | pp. 3, 5; 80–84 | STOP 4B `diagnostic_summary.json:nuisance_predictive_ambiguity,nuisance_feature.2.relative`; `results/multiplicity_phase3_p2/part_a_summary.json` |
| Positive-main restriction and Nuisance exception | pp. 3, 5, 7; 84, 118 | STOP 4B `positive_main_restriction_summary.json`, `diagnostic_summary.json:coefficient_signs`; confirmatory synthetic replicate seed 31080 |
| Earlier cap decomposition and Bayes band, Table 4 | pp. 4–5; 86–88 | `results/multiplicity_phase2/paired_summary.csv`, `paired_draws.csv:removed_far_share`, `bayes_panels.csv:near_n,n` |
| Gamma, cap, estimated population and grid sensitivity | pp. 4–5, 7; 92–96, 120–125 | `analysis_summary.json:synthetic.{0,2}`; STOP 4B `diagnostic_summary.json:gamma_paired,risk_precision_margin`; P2 `part_a_summary.json`, `part_b_reporting_clarifications.json` |
| Discussion and limitations | pp. 5–6; 101–108 | Equations, finite-set comparisons and qualifications in the Stage 5B evidence map; paper-specific literature source sections in citation checklist |
| Conclusion | p. 6; 110–111 | Restricted synthesis of verified primary, Nuisance and sensitivity rows |
| Mean eligible family counts, Table 5 | p. 7; 119 | `analysis_summary.json:synthetic.2.relative.families.{linear,interaction,nuisance}.eligible_count.mean` = 79.80, 192.02, 259.07 |
| Nine-set Table 6 and risk precision | p. 7; 120–122 | `analysis_summary.json:synthetic.2.all_definitions`; STOP 4B `diagnostic_summary.json:risk_precision_margin` |
| Grid Table 7, matching and IGz sensitivity | p. 7; 123–125 | P2 `part_a_summary.json`, `part_b_reporting_clarifications.json` |
| Earlier noise, strength and Credit search checks | p. 7; 126–129 | Phase 2 `noise_summary.csv`, `paired_draws.csv`, `sampling_summary.csv`, `exact.csv` |

## Visual inspection

Rendered each PDF page to an image and inspected the seven-page contact sheet after the final compile. Page 1: title, author, abstract, introduction and related-work start are visible. Page 2: related work, finite families and equations are legible. Page 3: methods and results start are legible. Page 4: all four figure panels, legend and caption are visible; results continue below. Page 5: Tables 1–4 and results text are visible, with discussion beginning at the bottom. Page 6: discussion, conclusion and references are visible. Page 7: references finish, appendix sections and Tables 5–7 are visible. No clipped figure, table, caption, or text was observed. The final LaTeX log has no overfull or undefined-reference warnings.

The manuscript has six main-text pages through conclusion, with references beginning on page 6 and appendix beginning on page 7. This is an approximate main-text count because references share page 6. Total PDF length is seven pages. The student explanation PDF is one page.

## Archive and build checks

Before and after manuscript editing, all 239 frozen scientific files listed in `results/multiplicity_phase3_stop4b_diagnostics/confirmatory_after_p0p1_sha256.json` matched SHA-256 path by path. The frozen `multiplicity_pilot/phase3_config.json` SHA-256 was `66bc17373a0cfd45a5657d9b18f465966b77cac0fdb55cb473819fe06bcb9382`. `shasum -a 256 -c results/multiplicity_phase2/protocol.sha256` passed for all three Phase 2 frozen files. No experiment was run. The LaTeX PDF was rebuilt with `latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex`; the final log has no overfull or undefined-reference warnings.
