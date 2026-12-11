"""Run Phase 3 risk integration and per-replicate measurements after checkpoint approval."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import resource
import subprocess
from pathlib import Path
from time import perf_counter

import numpy as np

from .core import calibrated_intercept, probabilities, synthetic_draw
from .phase3 import candidate_grids, nuisance_draw
from .phase3_risk import (cache_key, estimate_risks_multi, load_risk_cache,
                          risk_precision, save_risk_cache)
from .phase3_run import measure_credit_split, measure_synthetic_replicate
from .run import load_credit


CONFIG_PATH = Path(__file__).resolve().with_name("phase3_config.json")


def frozen_config() -> tuple[dict, str]:
    raw = CONFIG_PATH.read_bytes()
    config = json.loads(raw)
    expected = {
        "replicates": 100, "evaluation_n": 8000, "train_n": 400,
        "validation_n": 400, "rho": .25, "prevalence": .5,
        "linear_signal": [1.5, 1.0], "grid_radius": 8,
        "coefficient_step": .25, "epsilon_bp": 200,
        "tau_normalized": 1e-6, "score_sd_ddof": 0,
        "baseline": "training_feature_mean",
        "conditioning": "training_selected_linear_reference_label",
        "feature_weights": [.5, .5], "gammas": [0, 2], "noise": 0,
        "synthetic_training_seeds_inclusive": [31001, 31100],
        "evaluation_seed": 31101, "integration_seeds": [31201, 31301],
        "integration_n_per_panel": 400000,
        "credit_split_seeds_inclusive": [29401, 29420],
    }
    for name, value in expected.items():
        if config["confirmatory"].get(name) != value:
            raise ValueError(f"Frozen configuration mismatch: {name}")
    return config, hashlib.sha256(raw).hexdigest()


def _source_identity() -> dict:
    root = Path(__file__).resolve().parent
    names = ("core.py", "phase3.py", "phase3_risk.py", "phase3_run.py", "phase3_cli.py",
             "phase3_config.json")
    source_hashes = {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in names}
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                            text=True, check=True).stdout.strip()
    return {"commit": commit, "source_sha256": source_hashes}


def _jsonable(value):
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, np.generic):
        return _jsonable(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def build_risk_panels(out: Path, seeds: tuple[int, int], n: int, radius: int = 8,
                      strict: bool = True, stage: str = "pilot") -> dict:
    config, config_sha256 = frozen_config()
    if stage == "confirm":
        approved = config["confirmatory"]
        if list(seeds) != approved["integration_seeds"] or n != approved["integration_n_per_panel"] or radius != approved["grid_radius"]:
            raise ValueError("Confirmatory risk integration differs from frozen configuration")
    out.mkdir(parents=True, exist_ok=True)
    approved = config["confirmatory"]
    rho, signal = approved["rho"], approved["linear_signal"]
    grids = candidate_grids(radius)
    intercepts = {g: calibrated_intercept(g, rho, approved["prevalence"], signal)
                  for g in approved["gammas"]}
    risks = {}
    timings = {}
    start = perf_counter()
    for seed in seeds:
        x, _, _ = synthetic_draw(seed, n, rho)
        z = nuisance_draw(seed, n, rho)
        eta = {g: probabilities(x, g, intercepts[g], signal) for g in approved["gammas"]}
        for family, weights in grids.items():
            t = perf_counter()
            risks[seed, family] = estimate_risks_multi(
                weights, family, x, z if family == "nuisance" else None, eta)
            timings[f"{seed}_{family}"] = perf_counter() - t
    identity = _source_identity()
    conditions = {}
    for gamma in approved["gammas"]:
        condition = {}
        for family, weights in grids.items():
            metadata = {"identity": identity, "family": family, "gamma": gamma,
                        "noise": approved["noise"], "n": n, "seeds": list(seeds), "rho": rho,
                        "signal": signal, "prevalence": approved["prevalence"], "intercept": intercepts[gamma],
                        "grid_radius": radius, "tie": "score_ge_zero",
                        "nuisance_domain": 3, "estimator_version": 1}
            key = cache_key(metadata, weights)
            path = out / f"{family}_gamma{gamma}.npz"
            first, second = (risks[seed, family][gamma] for seed in seeds)
            save_risk_cache(path, key, first, second)
            check = risk_precision(first, second, approved["epsilon_bp"] / 10000)
            condition[family] = {"metadata": metadata, "key": key,
                                 "path": path.name, "bytes": path.stat().st_size,
                                 "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                                 "precision": check}
        conditions[str(gamma)] = condition
    manifest = {"stage": stage, "configuration_sha256": config_sha256,
                "n": n, "seeds": list(seeds), "radius": radius,
                "conditions": conditions, "timings_seconds": timings,
                "total_seconds": perf_counter() - start,
                "peak_rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576,
                "all_precision_passed": all(v["precision"]["passed"]
                                        for c in conditions.values() for v in c.values())}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    if strict and not manifest["all_precision_passed"]:
        raise ArithmeticError("Population-risk precision criteria failed; see manifest")
    return manifest


def load_population_risks(directory: Path, gamma: int,
                          stage: str = "pilot") -> dict[str, np.ndarray]:
    manifest = json.loads((directory / "manifest.json").read_text())
    if stage == "confirm":
        config, digest = frozen_config()
        approved = config["confirmatory"]
        if manifest.get("stage") != "confirm":
            raise ValueError("Population-risk cache stage is not confirmatory")
        if manifest.get("seeds") != approved["integration_seeds"]:
            raise ValueError("Population-risk cache integration seeds mismatch")
        if manifest.get("n") != approved["integration_n_per_panel"]:
            raise ValueError("Population-risk cache integration size mismatch")
        if manifest.get("radius") != approved["grid_radius"]:
            raise ValueError("Population-risk cache coefficient grid mismatch")
        if manifest.get("configuration_sha256") != digest:
            raise ValueError("Population-risk cache frozen configuration mismatch")
        if set(manifest.get("conditions", {})) != set(map(str, approved["gammas"])):
            raise ValueError("Population-risk cache generator conditions mismatch")
    if not manifest["all_precision_passed"]:
        raise ArithmeticError("Population-risk cache has not passed precision criteria")
    grids = candidate_grids(manifest["radius"])
    identity = _source_identity()
    result = {}
    condition = manifest["conditions"][str(gamma)]
    if set(condition) != set(grids):
        raise ValueError("Population-risk cache family set mismatch")
    for family, entry in condition.items():
        if stage == "confirm":
            expected = {"family": family, "gamma": gamma, "noise": approved["noise"],
                        "n": approved["integration_n_per_panel"],
                        "seeds": approved["integration_seeds"], "rho": approved["rho"],
                        "signal": approved["linear_signal"],
                        "prevalence": approved["prevalence"],
                        "grid_radius": approved["grid_radius"],
                        "tie": "score_ge_zero", "nuisance_domain": 3,
                        "estimator_version": 1}
            if any(entry["metadata"].get(k) != v for k, v in expected.items()):
                raise ValueError("Population-risk cache condition provenance mismatch")
            intercept = calibrated_intercept(gamma, approved["rho"],
                                             approved["prevalence"],
                                             approved["linear_signal"])
            if entry["metadata"].get("intercept") != intercept:
                raise ValueError("Population-risk cache intercept mismatch")
        if entry["metadata"]["identity"] != identity:
            raise ValueError("Population-risk cache source identity changed")
        key = cache_key(entry["metadata"], grids[family])
        if key != entry["key"]:
            raise ValueError("Population-risk cache candidate identity changed")
        if stage == "confirm" and hashlib.sha256((directory / entry["path"]).read_bytes()).hexdigest() != entry.get("file_sha256"):
            raise ValueError("Population-risk cache file identity changed")
        first, second = load_risk_cache(directory / entry["path"], key)
        if len(first) != len(grids[family]) or len(second) != len(first):
            raise ValueError("Population-risk cache candidate count mismatch")
        if stage == "confirm" and not risk_precision(first, second,
                                  approved["epsilon_bp"] / 10000)["passed"]:
            raise ArithmeticError("Population-risk cache precision criteria failed")
        result[family] = (first + second) / 2
    return result


def write_replicate(out: Path, result: dict, provenance: dict | None = None) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    seed = int(result["seed"])
    condition = str(result.get("gamma", "credit"))
    name = f"seed{seed}_gamma{condition}.npz"
    arrays = {"baseline": result["baseline"], "baseline_z": np.asarray(result["baseline_z"]),
              "anchor": result["anchor"]}
    for family, fit in result["fits"].items():
        arrays[f"{family}_errors"] = fit["errors"]
        arrays[f"{family}_eligible"] = fit["eligible"]
        arrays[f"{family}_scale"] = result["scales"][family]
    if "split_source_ids" in result:
        for i, ids in enumerate(result["split_source_ids"]):
            arrays[f"split_{i}_source_ids"] = ids
    np.savez_compressed(out / name, **arrays)
    record = {"seed": seed, "gamma": result.get("gamma"),
              "arrays_path": name, "contrasts": result["contrasts"],
              "fits": {family: {"optimum": fit["optimum"],
                                "reference": fit["reference"],
                                "cap_errors": fit["cap_errors"],
                                "eligible_count": len(fit["eligible"]),
                                "candidate_count": len(fit["errors"])}
                       for family, fit in result["fits"].items()},
              "reports": result["reports"]}
    if "source_sha256" in result:
        record["source_sha256"] = result["source_sha256"]
    if provenance is not None:
        record["provenance"] = provenance
    return _jsonable(record)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    risk = commands.add_parser("risk")
    risk.add_argument("--stage", choices=("pilot", "confirm"), required=True)
    risk.add_argument("--n", type=int, required=True)
    risk.add_argument("--out", type=Path, required=True)
    synthetic = commands.add_parser("synthetic")
    synthetic.add_argument("--stage", choices=("pilot", "confirm"), required=True)
    synthetic.add_argument("--replicates", type=int, required=True)
    synthetic.add_argument("--risk-dir", type=Path, required=True)
    synthetic.add_argument("--out", type=Path, required=True)
    credit = commands.add_parser("credit")
    credit.add_argument("--stage", choices=("pilot", "confirm"), required=True)
    credit.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    config, config_sha256 = frozen_config()
    approved = config["confirmatory"]
    if args.command == "risk":
        if args.stage == "confirm" and args.n != approved["integration_n_per_panel"]:
            parser.error("Confirmatory integration size differs from frozen configuration")
        seeds = tuple(config["pilot"]["integration_seeds"] if args.stage == "pilot"
                      else approved["integration_seeds"])
        manifest = build_risk_panels(args.out, seeds, args.n,
                                     radius=approved["grid_radius"], stage=args.stage)
        print(json.dumps({"n": args.n, "seconds": manifest["total_seconds"],
                          "precision_passed": manifest["all_precision_passed"]}))
        return
    args.out.mkdir(parents=True, exist_ok=True)
    records = []
    start = perf_counter()
    provenance = {"configuration_sha256": config_sha256}
    if args.command == "synthetic":
        allowed = range(1, 6) if args.stage == "pilot" else (approved["replicates"],)
        if args.replicates not in allowed:
            parser.error("Pilot permits 1–5 seeds; confirmation is frozen at 100")
        first_seed = (config["pilot"]["training_seeds_inclusive"][0] if args.stage == "pilot"
                      else approved["synthetic_training_seeds_inclusive"][0])
        seeds = range(first_seed, first_seed + args.replicates)
        eval_seed = (config["pilot"]["evaluation_seed"] if args.stage == "pilot"
                     else approved["evaluation_seed"])
        population_by_gamma = {gamma: load_population_risks(args.risk_dir, gamma,
                                                              stage=args.stage)
                               for gamma in approved["gammas"]}
        manifest_path = args.risk_dir / "manifest.json"
        risk_manifest = json.loads(manifest_path.read_text())
        provenance["population_cache_manifest_sha256"] = hashlib.sha256(
            manifest_path.read_bytes()).hexdigest()
        provenance["population_cache_keys"] = {
            str(gamma): {family: entry["key"] for family, entry in entries.items()}
            for gamma, entries in risk_manifest["conditions"].items()}
        for seed in seeds:
            for gamma in approved["gammas"]:
                population = population_by_gamma[gamma]
                result = measure_synthetic_replicate(seed, eval_seed, gamma,
                    radius=approved["grid_radius"], n_train=approved["train_n"],
                    n_validation=approved["validation_n"], n_eval=approved["evaluation_n"],
                    population_risks=population, rho=approved["rho"],
                    signal=tuple(approved["linear_signal"]),
                    prevalence=approved["prevalence"], epsilon_bp=approved["epsilon_bp"],
                    tau=approved["tau_normalized"])
                records.append(write_replicate(args.out, result, provenance))
    else:
        source = load_credit(Path("data_cache/multiplicity/uci-credit.zip"),
                             "https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip")
        if source[-1] != "56c885f84457f6680f8438f02bfcdac9579323d8a94465ee5f26e32baa727602":
            raise ValueError("Credit source SHA-256 mismatch")
        seeds = ((config["pilot"]["training_seeds_inclusive"][0],) if args.stage == "pilot"
                 else range(approved["credit_split_seeds_inclusive"][0],
                            approved["credit_split_seeds_inclusive"][1] + 1))
        for seed in seeds:
            records.append(write_replicate(args.out, measure_credit_split(
                seed, source, radius=approved["grid_radius"],
                epsilon_bp=approved["epsilon_bp"], tau=approved["tau_normalized"]),
                provenance))
    with (args.out / "replicates.jsonl").open("w") as stream:
        for record in records:
            stream.write(json.dumps(record, allow_nan=False) + "\n")
    metadata = {"stage": args.stage, "command": args.command, "seeds": list(seeds),
                "configuration_sha256": config_sha256, "provenance": provenance,
                "identity": _source_identity(), "seconds": perf_counter() - start,
                "peak_rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576,
                "records": len(records),
                "configuration": {"grid_radius": approved["grid_radius"],
                                  "coefficient_step": approved["coefficient_step"],
                                  "epsilon_bp": approved["epsilon_bp"],
                                  "train_n": approved["train_n"] if args.command == "synthetic" else None,
                                  "validation_n": approved["validation_n"] if args.command == "synthetic" else None,
                                  "evaluation_n": approved["evaluation_n"] if args.command == "synthetic" else 6000,
                                  "evaluation_seed": eval_seed if args.command == "synthetic" else None,
                                  "population_cache": str(args.risk_dir) if args.command == "synthetic" else None,
                                  "tau": approved["tau_normalized"],
                                  "score_sd_ddof": approved["score_sd_ddof"],
                                  "baseline": approved["baseline"],
                                  "conditioning": approved["conditioning"],
                                  "matched_rule": "all_families_nonempty",
                                  "features": ["x1", "x2"],
                                  "feature_weights": approved["feature_weights"]}}
    (args.out / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps(metadata))


if __name__ == "__main__":
    main()
