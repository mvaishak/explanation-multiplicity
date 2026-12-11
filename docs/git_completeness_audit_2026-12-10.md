# Git completeness audit, December 10, 2026

The initial push included the current manuscript, figures, build dependencies, and Phase 3 source, but omitted its saved result archives and review records. This follow-up adds all 4 Phase 3 result folders, manuscript checklists and snapshots, the frozen Phase 3 protocol, and updated project and paper READMEs.

## Checks

- 48 tests passed across `test_multiplicity.py`, `test_multiplicity_phase2.py`, and `test_multiplicity_phase3.py` using Python 3.13.7 and the pinned multiplicity requirements.
- All 239 scientific files in the P2 before-manifest matched the local confirmatory archive by SHA-256. The historical manifest also contains a `.DS_Store` entry; its Finder metadata hash differs. The P2 archive comparison now excludes Finder metadata from both sides while preserving the historical manifests.
- A clean export of the staged files built `paper/main.tex` successfully with latexmk. Existing layout and duplicate destination warnings remain outside this audit's changes.
- Each added file is below 100 MiB.

The archived results were preserved without rerunning experiments. Earlier CBM and rare-rule pilots, downloaded course readings, caches, Finder metadata, and LaTeX intermediate files remain local. The current multiplicity study has its source, pinned requirements, tests, saved evidence, protocol, paper assets, and manuscript history in Git. Historical manuscript reviews retain their original scope and dates.
