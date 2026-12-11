"""Post-confirmatory Stage 5A half-step and feature-space diagnostics."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from .core import calibrated_intercept, probabilities, synthetic_draw
from .phase3 import candidate_grids, matched_points, nuisance_draw, reduce_family, score_scale, scores, summarize_reduction
from .phase3_cli import frozen_config, write_replicate
from .phase3_run import measure_synthetic_replicate


ROOT = Path(__file__).resolve().parents[1]
CONFIRM = ROOT / "results/multiplicity_phase3_confirm"
OUT = ROOT / "results/multiplicity_phase3_p2"


def archive_hashes() -> dict[str, str]:
    return {str(p.relative_to(CONFIRM)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(CONFIRM.rglob("*")) if p.is_file() and p.name != ".DS_Store"}


def assert_archive_unchanged() -> None:
    before = json.loads((OUT / "confirmatory_before_sha256.json").read_text())
    # Finder metadata is outside the scientific archive. Keep historical manifests intact.
    before = {name: digest for name, digest in before.items()
              if Path(name).name != ".DS_Store"}
    current = archive_hashes()
    if before != current:
        raise AssertionError("Confirmatory archive differs from before manifest")


def half_step() -> None:
    config, digest = frozen_config()
    if digest != "66bc17373a0cfd45a5657d9b18f465966b77cac0fdb55cb473819fe06bcb9382":
        raise AssertionError("Frozen configuration hash mismatch")
    p = config["confirmatory"]
    assert p["grid_radius"] == 8 and p["coefficient_step"] == .25
    grids = candidate_grids(4)
    raw = {"linear": 9**3, "interaction": 9**4, "nuisance": 9**4}
    canonical = {family: len(w) for family, w in grids.items()}
    if canonical["linear"] != 578 or canonical["interaction"] != 5856:
        raise AssertionError(f"Phase 2 half-step counts disagree: {canonical}")
    if canonical["nuisance"] != canonical["interaction"] or not np.array_equal(grids["nuisance"], grids["interaction"]):
        raise AssertionError("Nuisance grid does not match Interaction grid")
    out = OUT / "half_step"
    out.mkdir(parents=True, exist_ok=True)
    records = []
    for seed in range(*[p["synthetic_training_seeds_inclusive"][0], p["synthetic_training_seeds_inclusive"][1] + 1]):
        assert_archive_unchanged()
        result = measure_synthetic_replicate(seed, p["evaluation_seed"], 2, radius=4,
            n_train=p["train_n"], n_validation=p["validation_n"], n_eval=p["evaluation_n"],
            rho=p["rho"], signal=tuple(p["linear_signal"]), prevalence=p["prevalence"],
            epsilon_bp=p["epsilon_bp"], tau=p["tau_normalized"])
        record = write_replicate(out, result, {"stage": "post_confirmatory_exploratory",
            "configuration_sha256": digest, "coefficient_step": .5, "grid_radius": 4})
        records.append(record)
        print(f"half-step seed {seed}", flush=True)
    (out / "replicates.jsonl").write_text("".join(json.dumps(r, allow_nan=False) + "\n" for r in records))
    (out / "metadata.json").write_text(json.dumps({"stage": "post_confirmatory_exploratory",
        "configuration_sha256": digest, "coefficient_step": .5, "grid_radius": 4,
        "raw_candidate_counts": raw, "canonical_candidate_counts": canonical,
        "evaluation_seed": p["evaluation_seed"], "evaluation_n": p["evaluation_n"],
        "seeds": [p["synthetic_training_seeds_inclusive"][0], p["synthetic_training_seeds_inclusive"][1]],
        "population_integration": False}, indent=2) + "\n")
    assert_archive_unchanged()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["half-step"])
    args = parser.parse_args()
    if args.command == "half-step":
        half_step()


if __name__ == "__main__":
    main()
