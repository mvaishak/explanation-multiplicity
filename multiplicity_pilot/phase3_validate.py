"""Independent checks and descriptive summaries for the frozen Phase 3 output."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import t

from .core import synthetic_draw
from .phase3 import candidate_grids, nuisance_draw, reduce_family


ROOT = Path("results/multiplicity_phase3_confirm")
CONFIG = Path("multiplicity_pilot/phase3_config.json")
FAMILIES = ("linear", "interaction", "nuisance")


def records(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines()]


def mean(values) -> float:
    return float(np.mean(values))


def summary(values) -> dict:
    values = np.asarray(values, dtype=float)
    interval = t.ppf(.975, len(values) - 1) * values.std(ddof=1) / np.sqrt(len(values))
    return {"n": len(values), "mean": mean(values),
            "ci95": [mean(values) - interval, mean(values) + interval],
            "min": float(values.min()), "q25": float(np.quantile(values, .25)),
            "median": float(np.median(values)), "q75": float(np.quantile(values, .75)),
            "max": float(values.max()), "negative": int(np.sum(values < 0)),
            "zero": int(np.sum(values == 0)), "positive": int(np.sum(values > 0))}


def validate() -> dict:
    config_raw = CONFIG.read_bytes()
    config_hash = hashlib.sha256(config_raw).hexdigest()
    config = json.loads(config_raw)["confirmatory"]
    manifest_path = ROOT / "risk/manifest.json"
    manifest_raw = manifest_path.read_bytes()
    manifest = json.loads(manifest_raw)
    assert manifest["stage"] == "confirm"
    assert manifest["configuration_sha256"] == config_hash
    assert manifest["seeds"] == config["integration_seeds"]
    assert manifest["n"] == config["integration_n_per_panel"]
    assert manifest["radius"] == config["grid_radius"]
    assert set(manifest["conditions"]) == {"0", "2"}
    risk_summary = {}
    combined_risks = {}
    for gamma, entries in manifest["conditions"].items():
        assert set(entries) == set(FAMILIES)
        risk_summary[gamma] = {}
        combined_risks[gamma] = {}
        for family, entry in entries.items():
            path = ROOT / "risk" / entry["path"]
            assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["file_sha256"]
            with np.load(path, allow_pickle=False) as archive:
                assert str(archive["key"]) == entry["key"]
                a, b = archive["first"], archive["second"]
            assert len(a) == len(b) == (4034 if family == "linear" else 76256)
            assert np.isfinite(a).all() and np.isfinite(b).all()
            difference = np.abs(a - b)
            optimum_a, optimum_b = float(a.min()), float(b.min())
            set_a = a <= optimum_a + .02
            set_b = b <= optimum_b + .02
            sym = int(np.count_nonzero(set_a ^ set_b))
            union = int(np.count_nonzero(set_a | set_b))
            average = (a + b) / 2
            threshold = float(average.min() + .02)
            near = np.abs(average - threshold) <= .002
            check = entry["precision"]
            assert np.isclose(check["optimum_difference"], abs(optimum_a - optimum_b))
            assert np.isclose(check["risk_diff_p99"], np.quantile(difference, .99))
            assert np.isclose(check["risk_diff_max"], difference.max())
            assert check["membership_symmetric_difference"] == sym
            assert np.isclose(check["membership_difference_fraction"], sym / union)
            assert check["near_threshold_count"] == int(near.sum())
            assert check["near_threshold_switches"] == int(np.count_nonzero(near & (set_a ^ set_b)))
            assert check["combined_eligible"] == int(np.count_nonzero(average <= threshold))
            assert np.isclose(check["combined_optimum"], average.min())
            assert abs(optimum_a - optimum_b) <= .001
            assert np.quantile(difference, .99) <= .002
            assert sym / union <= .05
            assert check["passed"]
            risk_summary[gamma][family] = {
                "panel_optima": [optimum_a, optimum_b],
                "panel_thresholds": [optimum_a + .02, optimum_b + .02],
                "combined_threshold": threshold,
                "eligible_panel_counts": [int(set_a.sum()), int(set_b.sum())],
                **check,
            }
            combined_risks[gamma][family] = average
    assert manifest["all_precision_passed"]

    for line in Path("results/multiplicity_phase2/protocol.sha256").read_text().splitlines():
        digest, path = line.split(maxsplit=1)
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest

    synthetic = records(ROOT / "synthetic/replicates.jsonl")
    credit = records(ROOT / "credit/replicates.jsonl")
    assert len(synthetic) == 200 and len(credit) == 20
    assert {(r["seed"], r["gamma"]) for r in synthetic} == {
        (seed, gamma) for seed in range(31001, 31101) for gamma in (0, 2)}
    assert {r["seed"] for r in credit} == set(range(29401, 29421))
    assert all(r["gamma"] is None for r in credit)
    risk_manifest_hash = hashlib.sha256(manifest_raw).hexdigest()
    for name, rows in (("synthetic", synthetic), ("credit", credit)):
        meta = json.loads((ROOT / name / "metadata.json").read_text())
        assert meta["records"] == len(rows)
        assert meta["configuration_sha256"] == config_hash
        if name == "synthetic":
            assert meta["configuration"]["evaluation_seed"] == 31101
            assert meta["configuration"]["evaluation_n"] == 8000
            assert meta["provenance"]["population_cache_manifest_sha256"] == risk_manifest_hash
        for row in rows:
            assert row["provenance"]["configuration_sha256"] == config_hash
            if name == "synthetic":
                assert row["provenance"]["population_cache_manifest_sha256"] == risk_manifest_hash
                assert row["provenance"]["population_cache_keys"][str(row["gamma"])] == {
                    family: entry["key"] for family, entry in manifest["conditions"][str(row["gamma"])].items()}
            arrays = np.load(ROOT / name / row["arrays_path"], allow_pickle=False)
            n_eval = 8000 if name == "synthetic" else 6000
            assert len(arrays["anchor"]) == n_eval
            assert len(arrays["baseline"]) == 2
            if name == "credit":
                assert all(f"split_{i}_source_ids" in arrays for i in range(3))
                assert sum(len(arrays[f"split_{i}_source_ids"]) for i in range(3)) == 30000
                assert row["source_sha256"] == "56c885f84457f6680f8438f02bfcdac9579323d8a94465ee5f26e32baa727602"
            for family, fit in row["fits"].items():
                errors = arrays[f"{family}_errors"]
                ids = arrays[f"{family}_eligible"]
                assert len(errors) == fit["candidate_count"] == (4034 if family == "linear" else 76256)
                assert len(ids) == fit["eligible_count"]
                assert fit["optimum"] == int(errors.min())
                assert fit["cap_errors"] == fit["optimum"] + 8 if name == "synthetic" else fit["cap_errors"] >= fit["optimum"]
                np.testing.assert_array_equal(ids, np.flatnonzero(errors <= fit["cap_errors"]))
                assert fit["reference"] in ids
                assert len(arrays[f"{family}_scale"]) == len(errors)
            policies = row["reports"]
            assert set(policies) == ({"relative", "common", "population", "intersection", "all_definitions"}
                                     if name == "synthetic" else {"relative", "common"})
            for policy in ("relative", "common", "population", "intersection"):
                if policy not in policies:
                    continue
                report = policies[policy]
                matched = report["coverage_count"]
                assert 0 <= matched <= n_eval
                assert np.isclose(report["coverage_fraction"], matched / n_eval)
                for family in row["fits"]:
                    f = report[family]
                    assert f["coverage_count"] == matched
                    assert np.isclose(f["coverage_fraction"], matched / n_eval)
                    assert 0 <= f["empty_count"] <= n_eval
                    assert 0 <= f["singleton_count"] <= n_eval - f["empty_count"]
                    if policy == "relative":
                        assert f["eligible_count"] == row["fits"][family]["eligible_count"]
                    if policy == "population":
                        risks = combined_risks[str(row["gamma"])][family]
                        assert f["eligible_count"] == int(np.sum(risks <= risks.min() + .02))
                    if policy == "intersection":
                        risks = combined_risks[str(row["gamma"])][family]
                        pop = np.flatnonzero(risks <= risks.min() + .02)
                        assert f["eligible_count"] == len(np.intersect1d(pop, arrays[f"{family}_eligible"]))
                    for prefix in ("unconditional_full", "unconditional_matched", "conditioned_matched"):
                        for metric, upper in (("pair", .5), ("existential", 1), ("zero", 1)):
                            key = f"{prefix}_{metric}"
                            value = f[key]
                            features = f[key + "_features"]
                            if value is None:
                                assert all(v is None for v in features)
                            else:
                                assert -1e-12 <= value <= upper + 1e-12
                                assert np.isclose(value, (features[0] + features[1]) / 2)
                                assert all(-1e-12 <= v <= upper + 1e-12 for v in features)
            if name == "synthetic":
                assert policies["all_definitions"]["coverage_count"] <= min(
                    policies[p]["coverage_count"] for p in ("relative", "population", "intersection"))
                for policy in ("relative", "population", "intersection"):
                    for family in FAMILIES:
                        f = policies["all_definitions"][policy][family]
                        assert f["coverage_count"] == policies["all_definitions"]["coverage_count"]
                        assert np.isclose(f["coverage_fraction"], f["coverage_count"] / n_eval)
                for family in FAMILIES:
                    rel = policies["relative"][family]["predictive_ambiguity_full"]
                    common = policies["common"][family]["predictive_ambiguity_full"]
                    assert 0 <= rel <= 1 and 0 <= common <= 1
                    if family != "linear":
                        linear = policies["common"]["linear"]["predictive_ambiguity_full"]
                        assert common + 1e-12 >= linear
                        assert np.isclose(common - linear, (common - rel) + (rel - linear))
                rel = policies["relative"]
                if rel["coverage_count"]:
                    for family, label in (("linear", "interaction_minus_linear"),
                                          ("nuisance", "interaction_minus_nuisance")):
                        want = rel["interaction"]["conditioned_matched_pair"] - rel[family]["conditioned_matched_pair"]
                        assert np.isclose(row["contrasts"][label], want)

    # Recompute selected optimized point reductions with direct per-model loops.
    grids = candidate_grids(8)
    reference_cases = []
    for gamma in (0, 2):
        row = next(r for r in synthetic if r["seed"] == 31001 and r["gamma"] == gamma)
        with np.load(ROOT / "synthetic" / row["arrays_path"], allow_pickle=False) as arrays:
            x, _, _ = synthetic_draw(31101, 30, .25)
            z = nuisance_draw(31101, 30, .25)
            anchor = arrays["anchor"][:30]
            baseline = arrays["baseline"]
            baseline_z = float(arrays["baseline_z"])
            for family in FAMILIES:
                ids = arrays[f"{family}_eligible"][:20]
                weights = grids[family]
                scale = arrays[f"{family}_scale"]
                reduction = reduce_family(weights, family, x, z if family == "nuisance" else None,
                                          ids, baseline, baseline_z if family == "nuisance" else None,
                                          scale, anchor)
                for i, point in enumerate(x):
                    accepted = []
                    pos = np.zeros(2, dtype=int)
                    neg = np.zeros(2, dtype=int)
                    zero = np.zeros(2, dtype=int)
                    for k in ids:
                        w = weights[k]
                        score = w[0] + w[1] * point[0] + w[2] * point[1]
                        if family == "interaction":
                            score += w[3] * point[0] * point[1]
                        if family == "nuisance":
                            score += w[3] * z[i]
                        if (score >= 0) != anchor[i]:
                            continue
                        accepted.append(k)
                        a1 = w[1] * (point[0] - baseline[0])
                        a2 = w[2] * (point[1] - baseline[1])
                        if family == "interaction":
                            a1 += w[3] * (point[0] - baseline[0]) * (point[1] + baseline[1]) / 2
                            a2 += w[3] * (point[1] - baseline[1]) * (point[0] + baseline[0]) / 2
                        divisor = scale[k] if scale[k] else 1.0
                        a = np.array([a1, a2]) / divisor
                        pos += a > 1e-6
                        neg += a < -1e-6
                        zero += np.abs(a) <= 1e-6
                    assert reduction["conditioned_n"][i] == len(accepted)
                    np.testing.assert_array_equal(reduction["cond_pos"][i], pos)
                    np.testing.assert_array_equal(reduction["cond_neg"][i], neg)
                    np.testing.assert_array_equal(reduction["cond_zero"][i], zero)
                reference_cases.append({"seed": 31001, "gamma": gamma, "family": family,
                                        "candidate_count": len(ids), "point_count": 30})

    primary = {}
    for label, family in (("interaction_minus_linear", "linear"),
                          ("interaction_minus_nuisance", "nuisance")):
        rows = [r for r in synthetic if r["gamma"] == 2]
        values = [r["contrasts"][label] for r in rows]
        assert all(v is not None and np.isfinite(v) for v in values)
        primary[label] = {
            "difference_percentage_points": {k: (100 * v if isinstance(v, float) or k == "ci95" else v)
                                             for k, v in summary(values).items() if k != "ci95"},
            "ci95_percentage_points": [100 * v for v in summary(values)["ci95"]],
            "interaction_mean": mean([r["reports"]["relative"]["interaction"]["conditioned_matched_pair"] for r in rows]),
            "comparison_mean": mean([r["reports"]["relative"][family]["conditioned_matched_pair"] for r in rows]),
            "coverage": summary([r["reports"]["relative"]["coverage_fraction"] for r in rows]),
            "matched_count": summary([r["reports"]["relative"]["coverage_count"] for r in rows]),
            "empty_counts": {f: sum(r["reports"]["relative"][f]["empty_count"] for r in rows)
                             for f in FAMILIES},
            "singleton_counts": {f: sum(r["reports"]["relative"][f]["singleton_count"] for r in rows)
                                 for f in FAMILIES},
            "near_zero": {f: mean([r["reports"]["relative"][f]["conditioned_matched_zero"] for r in rows])
                          for f in FAMILIES},
        }
    return {"status": "passed", "configuration_sha256": config_hash,
            "risk_manifest_sha256": risk_manifest_hash,
            "counts": {"synthetic": len(synthetic), "credit": len(credit)},
            "risk": risk_summary, "primary": primary,
            "reference_cases": reference_cases,
            "runtime": {name: {k: json.loads((ROOT / name / "metadata.json").read_text())[k]
                               for k in ("seconds", "peak_rss_mb")}
                        for name in ("synthetic", "credit")}}


if __name__ == "__main__":
    output = validate()
    path = ROOT / "validation_summary.json"
    path.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({"status": output["status"], "counts": output["counts"],
                      "primary": output["primary"]}))
