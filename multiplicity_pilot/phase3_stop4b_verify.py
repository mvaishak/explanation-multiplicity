"""Separately implemented verification of Phase 3 seed 31001, gamma 2.

FROZEN AGREEMENT TOLERANCES (set before any numerical comparison):
* All integer counts, candidate vectors and ordering, candidate IDs, error
  counts, eligible membership, reference ID, binary predictions available in
  the archive, matched membership, and sign counts: exact equality.
* Aggregate proportions, paired mean contrasts and t-interval endpoints:
  absolute difference <= 1e-9 in proportion units.
* Continuous scores, training SDs, baselines, and raw/normalized IG values:
  absolute difference <= 1e-10 * max(1, absolute expected value). The same
  scale-aware rule applies to raw and normalized IG completeness residuals.
* The scientific strict sign threshold stays 1e-6 normalized units. It is
  unrelated to the verification agreement tolerances.

Only the approved deterministic original and nuisance data generators are
imported from production. Enumeration, canonicalization, scores, fitting,
reference tie-breaking, IG, conditioning, metrics and aggregation below are
implemented separately. No production result is written or changed.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.special import expit
from scipy.stats import t

from multiplicity_pilot.core import synthetic_draw
from multiplicity_pilot.phase3 import nuisance_draw


ROOT = Path("results/multiplicity_phase3_confirm")
OUT = Path("results/multiplicity_phase3_stop4b_diagnostics")
PROPORTION_ATOL = 1e-9
CONTINUOUS_ATOL = 1e-10
SIGN_TAU = 1e-6


def close(actual, expected, label, observed):
    if actual is None or expected is None:
        if actual is not None or expected is not None:
            raise AssertionError(f"{label}: expected {expected}, recomputed {actual}")
        return
    difference = abs(float(actual) - float(expected))
    observed[label] = max(observed.get(label, 0.0), difference)
    if difference > PROPORTION_ATOL:
        raise AssertionError(f"{label}: expected {expected}, recomputed {actual}, delta {difference}")


def continuous_close(actual, expected, label, observed):
    actual = np.asarray(actual)
    expected = np.asarray(expected)
    if actual.shape != expected.shape:
        raise AssertionError(f"{label}: shape expected {expected.shape}, recomputed {actual.shape}")
    difference = np.abs(actual - expected)
    maximum = float(np.max(difference)) if difference.size else 0.0
    observed[label] = max(observed.get(label, 0.0), maximum)
    if np.any(difference > CONTINUOUS_ATOL * np.maximum(1, np.abs(expected))):
        raise AssertionError(f"{label}: max continuous delta {maximum}")


def universe(dimension):
    raw_count = 0
    unique = set()
    for vector in itertools.product(range(-8, 9), repeat=dimension):
        raw_count += 1
        divisor = math.gcd(*vector)
        canonical = tuple(value // (divisor or 1) for value in vector)
        if not any(canonical):
            canonical = (1,) + (0,) * (dimension - 1)
        unique.add(canonical)
    ordered = np.asarray(sorted(unique), dtype=np.int32)
    return raw_count, ordered


def calibrate(gamma, rho, signal, prevalence):
    nodes, weights = np.polynomial.hermite.hermgauss(64)
    first, independent = np.meshgrid(np.sqrt(2) * nodes, np.sqrt(2) * nodes)
    second = rho * first + np.sqrt(1 - rho * rho) * independent
    mass = np.outer(weights, weights).ravel() / np.pi
    linear = signal[0] * first.ravel() + signal[1] * second.ravel()
    product_term = gamma * first.ravel() * second.ravel()
    return float(brentq(lambda b: np.dot(mass, expit(b + linear + product_term)) - prevalence,
                        -40, 40))


def scores(vectors, family, x, z):
    values = vectors[:, 0, None] + vectors[:, 1, None] * x[None, :, 0]
    values = values + vectors[:, 2, None] * x[None, :, 1]
    if family == "interaction":
        values = values + vectors[:, 3, None] * (x[:, 0] * x[:, 1])[None, :]
    if family == "nuisance":
        values = values + vectors[:, 3, None] * z[None, :]
    return values


def fit(vectors, family, train_x, train_z, train_y, val_x, val_z, val_y):
    errors = np.empty(len(vectors), dtype=np.int32)
    scales = np.empty(len(vectors), dtype=float)
    for begin in range(0, len(vectors), 128):
        end = min(begin + 128, len(vectors))
        batch = scores(vectors[begin:end], family, train_x, train_z)
        errors[begin:end] = np.sum((batch >= 0) != train_y[None, :], axis=1)
        scales[begin:end] = np.std(batch, axis=1, ddof=0)
    constant = np.all(vectors[:, 1:] == 0, axis=1)
    scales[constant] = 0.0
    optimum = int(errors.min())
    cap = optimum + 8
    eligible = np.flatnonzero(errors <= cap)
    ties = np.flatnonzero(errors == optimum)
    tie_errors = np.empty(len(ties), dtype=np.int32)
    for begin in range(0, len(ties), 128):
        chosen = ties[begin:begin + 128]
        tie_errors[begin:begin + 128] = np.sum(
            (scores(vectors[chosen], family, val_x, val_z) >= 0) != val_y[None, :], axis=1)
    reference = int(ties[np.argmin(tie_errors)])
    return {"errors": errors, "scales": scales, "optimum": optimum,
            "cap": cap, "eligible": eligible, "reference": reference}


def raw_ig(vector, family, x, z, baseline, baseline_z):
    dx = x - baseline
    first = vector[1] * dx[:, 0]
    second = vector[2] * dx[:, 1]
    if family == "interaction":
        first = first + vector[3] * dx[:, 0] * (x[:, 1] + baseline[1]) / 2
        second = second + vector[3] * dx[:, 1] * (x[:, 0] + baseline[0]) / 2
    if family == "nuisance":
        return np.column_stack((first, second, vector[3] * (z - baseline_z)))
    return np.column_stack((first, second))


def reduce_direct(vectors, family, ids, x, z, anchor, baseline, baseline_z, scales, observed):
    n = len(x)
    width = 3 if family == "nuisance" else 2
    full_pos = np.zeros((n, width), dtype=np.int32)
    full_neg = np.zeros((n, width), dtype=np.int32)
    full_zero = np.zeros((n, width), dtype=np.int32)
    cond_pos = np.zeros((n, width), dtype=np.int32)
    cond_neg = np.zeros((n, width), dtype=np.int32)
    cond_zero = np.zeros((n, width), dtype=np.int32)
    cond_n = np.zeros(n, dtype=np.int32)
    pred_pos = np.zeros(n, dtype=np.int32)
    for candidate_id in ids:
        vector = vectors[candidate_id]
        score = scores(vector[None, :], family, x, z)[0]
        prediction = score >= 0
        keep = prediction == anchor
        pred_pos += prediction
        cond_n += keep
        raw = raw_ig(vector, family, x, z, baseline, baseline_z)
        baseline_x = baseline[None, :]
        baseline_z_array = np.asarray([baseline_z]) if family == "nuisance" else None
        baseline_score = scores(vector[None, :], family, baseline_x, baseline_z_array)[0, 0]
        residual = raw.sum(axis=1) - (score - baseline_score)
        if np.any(np.abs(residual) > CONTINUOUS_ATOL * np.maximum(1, np.abs(score - baseline_score))):
            raise AssertionError(f"raw IG completeness: {family} candidate {candidate_id}")
        observed["raw_ig_completeness"] = max(observed.get("raw_ig_completeness", 0),
                                                float(np.max(np.abs(residual))))
        normalized = raw / (scales[candidate_id] if scales[candidate_id] else 1)
        normalized_residual = normalized.sum(axis=1) - (score - baseline_score) / (
            scales[candidate_id] if scales[candidate_id] else 1)
        if np.any(np.abs(normalized_residual) > CONTINUOUS_ATOL * np.maximum(
                1, np.abs((score - baseline_score) / (scales[candidate_id] if scales[candidate_id] else 1)))):
            raise AssertionError(f"normalized IG completeness: {family} candidate {candidate_id}")
        observed["normalized_ig_completeness"] = max(observed.get("normalized_ig_completeness", 0),
                                                       float(np.max(np.abs(normalized_residual))))
        positive = normalized > SIGN_TAU
        negative = normalized < -SIGN_TAU
        near_zero = np.abs(normalized) <= SIGN_TAU
        full_pos += positive
        full_neg += negative
        full_zero += near_zero
        cond_pos += positive * keep[:, None]
        cond_neg += negative * keep[:, None]
        cond_zero += near_zero * keep[:, None]
    return {"full_pos": full_pos, "full_neg": full_neg, "full_zero": full_zero,
            "cond_pos": cond_pos, "cond_neg": cond_neg, "cond_zero": cond_zero,
            "cond_n": cond_n, "pred_pos": pred_pos, "full_n": len(ids)}


def aggregate(counts, matched, report, family, observed):
    full_n = counts["full_n"]
    cond_n = counts["cond_n"]
    if not np.array_equal((cond_n > 0)[matched], np.ones(int(matched.sum()), dtype=bool)):
        raise AssertionError("matched membership includes an empty conditioned set")
    if int(np.sum(cond_n == 0)) != report["empty_count"]:
        raise AssertionError(f"{family} empty count mismatch")
    if int(np.sum(cond_n == 1)) != report["singleton_count"]:
        raise AssertionError(f"{family} singleton count mismatch")
    ambiguity = np.mean((counts["pred_pos"] > 0) & (counts["pred_pos"] < full_n))
    close(ambiguity, report["predictive_ambiguity_full"], f"{family}.predictive_ambiguity_full", observed)
    unanimous = (counts["pred_pos"] == 0) | (counts["pred_pos"] == full_n)
    if int(unanimous.sum()) != report["unanimous_count"]:
        raise AssertionError(f"{family} unanimous count mismatch")
    for mode, selected, prefix, denominator in (
        ("unconditional_full", np.ones(len(matched), dtype=bool), "full", np.full(len(matched), full_n)),
        ("unconditional_matched", matched, "full", np.full(len(matched), full_n)),
        ("conditioned_matched", matched, "cond", cond_n),
    ):
        denom = denominator[selected, None]
        for metric, values in (
            ("pair", 2 * counts[prefix + "_pos"][selected, :2] * counts[prefix + "_neg"][selected, :2] / denom**2),
            ("existential", ((counts[prefix + "_pos"][selected, :2] > 0) &
                              (counts[prefix + "_neg"][selected, :2] > 0)).astype(float)),
            ("zero", counts[prefix + "_zero"][selected, :2] / denom),
        ):
            feature_means = values.mean(axis=0)
            for j in range(2):
                close(feature_means[j], report[f"{mode}_{metric}_features"][j],
                      f"{family}.{mode}_{metric}_feature{j+1}", observed)
            close(feature_means.mean(), report[f"{mode}_{metric}"],
                  f"{family}.{mode}_{metric}", observed)
    full_pair = 2 * counts["full_pos"][:, :2] * counts["full_neg"][:, :2] / full_n**2
    full_exist = ((counts["full_pos"][:, :2] > 0) & (counts["full_neg"][:, :2] > 0)).astype(float)
    close(full_pair[unanimous].mean(axis=1).mean(), report["unanimous_pair"],
          f"{family}.unanimous_pair", observed)
    close(full_exist[unanimous].mean(axis=1).mean(), report["unanimous_existential"],
          f"{family}.unanimous_existential", observed)
    if family == "nuisance":
        z_pair_full = 2 * counts["full_pos"][:, 2] * counts["full_neg"][:, 2] / full_n**2
        z_zero_full = counts["full_zero"][:, 2] / full_n
        z_pair_cond = 2 * counts["cond_pos"][matched, 2] * counts["cond_neg"][matched, 2] / cond_n[matched]**2
        z_zero_cond = counts["cond_zero"][matched, 2] / cond_n[matched]
        for name, value in (("nuisance_full_pair", z_pair_full.mean()),
                            ("nuisance_full_zero", z_zero_full.mean()),
                            ("nuisance_conditioned_matched_pair", z_pair_cond.mean()),
                            ("nuisance_conditioned_matched_zero", z_zero_cond.mean())):
            close(value, report[name], f"{family}.{name}", observed)


def verify() -> dict:
    observed = {}
    manifest = json.loads((ROOT / "risk/manifest.json").read_text())
    record = next(json.loads(line) for line in (ROOT / "synthetic/replicates.jsonl").read_text().splitlines()
                  if json.loads(line)["seed"] == 31001 and json.loads(line)["gamma"] == 2)
    arrays = np.load(ROOT / "synthetic" / record["arrays_path"], allow_pickle=False)
    raw_l, linear = universe(3)
    raw_a, augmented = universe(4)
    if (raw_l, raw_a, len(linear), len(augmented)) != (4913, 83521, 4034, 76256):
        raise AssertionError("independent candidate universe counts differ")
    if len({tuple(x) for x in linear}) != len(linear) or len({tuple(x) for x in augmented}) != len(augmented):
        raise AssertionError("duplicate canonical candidate")
    if tuple(linear[np.where(np.all(linear == (1, 0, 0), axis=1))[0][0]]) != (1, 0, 0):
        raise AssertionError("positive constant convention differs")
    embedded = {(a, b, c, 0) for a, b, c in linear.tolist()}
    if not embedded.issubset({tuple(x) for x in augmented}):
        raise AssertionError("linear embedding differs")
    universes = {"linear": linear, "interaction": augmented, "nuisance": augmented}
    identities = {}
    for family, vectors in universes.items():
        entry = manifest["conditions"]["2"][family]
        candidate_hash = hashlib.sha256(np.ascontiguousarray(vectors).tobytes()).hexdigest()
        payload = dict(entry["metadata"], candidate_sha256=candidate_hash)
        calculated_key = hashlib.sha256(json.dumps(payload, sort_keys=True,
                              separators=(",", ":")).encode()).hexdigest()
        if calculated_key != entry["key"]:
            raise AssertionError(f"{family} candidate identity or ordering differs from archive")
        identities[family] = candidate_hash
    rho = .25
    signal = (1.5, 1.0)
    intercept = calibrate(2, rho, signal, .5)
    train_x, train_u, _ = synthetic_draw(31001, 400, rho, stream=0)
    val_x, val_u, _ = synthetic_draw(31001, 400, rho, stream=1)
    eval_x, _, _ = synthetic_draw(31101, 8000, rho, stream=0)
    train_z = nuisance_draw(31001, 400, rho, stream=0)
    val_z = nuisance_draw(31001, 400, rho, stream=1)
    eval_z = nuisance_draw(31101, 8000, rho, stream=0)
    eta_train = expit(intercept + signal[0] * train_x[:, 0] + signal[1] * train_x[:, 1]
                      + 2 * train_x[:, 0] * train_x[:, 1])
    eta_val = expit(intercept + signal[0] * val_x[:, 0] + signal[1] * val_x[:, 1]
                    + 2 * val_x[:, 0] * val_x[:, 1])
    train_y = train_u < eta_train
    val_y = val_u < eta_val
    baseline = train_x.mean(axis=0)
    baseline_z = float(train_z.mean())
    continuous_close(baseline, arrays["baseline"], "baseline", observed)
    continuous_close(baseline_z, arrays["baseline_z"], "baseline_z", observed)
    fits = {}
    for family, vectors in universes.items():
        fitted = fit(vectors, family, train_x, train_z if family == "nuisance" else None,
                     train_y, val_x, val_z if family == "nuisance" else None, val_y)
        stored = record["fits"][family]
        if (fitted["optimum"], fitted["cap"], fitted["reference"], len(fitted["eligible"])) != (
                stored["optimum"], stored["cap_errors"], stored["reference"], stored["eligible_count"]):
            raise AssertionError(f"{family} fit summary differs: {fitted} vs {stored}")
        np.testing.assert_array_equal(fitted["errors"], arrays[f"{family}_errors"])
        np.testing.assert_array_equal(fitted["eligible"], arrays[f"{family}_eligible"])
        continuous_close(fitted["scales"], arrays[f"{family}_scale"],
                         f"{family}.score_sd", observed)
        fits[family] = fitted
    anchor = scores(linear[fits["linear"]["reference"]:fits["linear"]["reference"] + 1],
                    "linear", eval_x, None)[0] >= 0
    np.testing.assert_array_equal(anchor, arrays["anchor"])
    reduced = {}
    for family, vectors in universes.items():
        reduced[family] = reduce_direct(vectors, family, fits[family]["eligible"],
                                        eval_x, eval_z if family == "nuisance" else None,
                                        anchor, baseline, baseline_z if family == "nuisance" else None,
                                        fits[family]["scales"], observed)
    matched = np.logical_and.reduce([reduced[f]["cond_n"] > 0 for f in universes])
    if int(matched.sum()) != record["reports"]["relative"]["coverage_count"]:
        raise AssertionError("matched evaluation membership count differs")
    close(matched.mean(), record["reports"]["relative"]["coverage_fraction"],
          "matched_coverage", observed)
    for family in universes:
        aggregate(reduced[family], matched, record["reports"]["relative"][family],
                  family, observed)
    for comparison, family in (("interaction_minus_linear", "linear"),
                               ("interaction_minus_nuisance", "nuisance")):
        difference = (record["reports"]["relative"]["interaction"]["conditioned_matched_pair"]
                      - record["reports"]["relative"][family]["conditioned_matched_pair"])
        close(difference, record["contrasts"][comparison], comparison, observed)
    rows = [json.loads(line) for line in (ROOT / "synthetic/replicates.jsonl").read_text().splitlines()]
    validation = json.loads((ROOT / "validation_summary.json").read_text())["primary"]
    aggregate_primary = {}
    for comparison in ("interaction_minus_linear", "interaction_minus_nuisance"):
        chosen = [r for r in rows if r["gamma"] == 2]
        if len(chosen) != 100 or {r["seed"] for r in chosen} != set(range(31001, 31101)):
            raise AssertionError("primary seeds incomplete or duplicated")
        values = np.asarray([r["contrasts"][comparison] for r in sorted(chosen, key=lambda r:r["seed"])])
        average = float(sum(values) / len(values))
        sd = float(np.sqrt(sum((value - average)**2 for value in values) / 99))
        critical = float(t.ppf(.975, 99))
        interval = [average - critical * sd / 10, average + critical * sd / 10]
        saved = validation[comparison]
        close(average, saved["difference_percentage_points"]["mean"] / 100,
              f"{comparison}.mean", observed)
        for j, endpoint in enumerate(interval):
            close(endpoint, saved["ci95_percentage_points"][j] / 100,
                  f"{comparison}.interval{j}", observed)
        aggregate_primary[comparison] = {"mean": average, "sd_ddof1": sd,
                                         "t_critical": critical, "ci95": interval}
    return {"status": "VERIFIED", "seed": 31001, "gamma": 2,
            "candidate_counts": {"raw": {"linear": raw_l, "interaction": raw_a, "nuisance": raw_a},
                                 "canonical": {f:len(w) for f,w in universes.items()}},
            "candidate_sha256": identities,
            "fits": {f:{"optimum":fit["optimum"], "cap":fit["cap"],
                        "eligible":len(fit["eligible"]), "reference":fit["reference"]}
                     for f,fit in fits.items()},
            "matched_count": int(matched.sum()), "maximum_observed_differences": observed,
            "aggregate_primary": aggregate_primary}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    result = verify()
    (OUT / "separate_verification.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
