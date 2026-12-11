# Feature interactions and attribution disagreement

DSC 291 course project: exact enumeration of finite Linear, Interaction, and Nuisance classifier families, with prediction and Integrated Gradients sign disagreement measured across eligible models.

Start with the [paper](paper/main.pdf), [source](paper/main.tex), and [reproduction guide](paper/README.md). The current manuscript includes later edits than the December 4 review reports.

## Code and evidence

- `multiplicity_pilot/`: experiment runners, frozen configurations, summaries, and independent verification.
- `tests/test_multiplicity*.py`: tests for the predictive multiplicity study and Phase 3 attribution calculations.
- `results/multiplicity_phase3_confirm/`: 100-seed synthetic results, 20 Credit splits, risk estimates, and validation summaries.
- `results/multiplicity_phase3_stop4b_diagnostics/`: independent verification and mechanism diagnostics.
- `results/multiplicity_phase3_p2/`: grid sensitivity, summary results, and spatial figure data.
- `docs/plans/multiplicity_phase3.md`: frozen Phase 3 protocol; `docs/multiplicity_phase3*` records the subsequent analysis.
- `docs/manuscript*`: manuscript checkpoints and review records, dated at the time of each review.

Earlier predictive multiplicity analyses remain in `results/multiplicity/` and `results/multiplicity_phase2/`. Manuscript snapshots are preserved under `paper/versions/`.
