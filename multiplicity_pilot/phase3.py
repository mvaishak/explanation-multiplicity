"""Finite-grid Phase 3 explanation measurements. No confirmatory runner is invoked on import."""

from __future__ import annotations

import numpy as np

from .core import score_grid


def candidate_grids(radius: int = 8) -> dict[str, np.ndarray]:
    linear, augmented = score_grid(range(-radius, radius + 1))
    return {"linear": linear, "interaction": augmented, "nuisance": augmented.copy()}


def nuisance_draw(seed: int, n: int, rho: float, stream: int = 0) -> np.ndarray:
    rng = np.random.default_rng(np.random.SeedSequence([seed, stream, 3]))
    pair = rng.standard_normal((n, 2))
    pair[:, 1] = rho * pair[:, 0] + np.sqrt(1 - rho * rho) * pair[:, 1]
    return pair[:, 0] * pair[:, 1]


def design(x: np.ndarray, family: str, z: np.ndarray | None) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    if family == "linear":
        return np.column_stack((np.ones(len(x)), x))
    if family == "interaction":
        return np.column_stack((np.ones(len(x)), x, x[:, 0] * x[:, 1]))
    if family == "nuisance":
        if z is None or len(z) != len(x):
            raise ValueError("Nuisance scores require one z per point")
        return np.column_stack((np.ones(len(x)), x, z))
    raise ValueError(f"Unknown family: {family}")


def scores(weights: np.ndarray, family: str, x: np.ndarray,
           z: np.ndarray | None) -> np.ndarray:
    return np.asarray(weights, dtype=np.float64) @ design(x, family, z).T


def attributions(weights: np.ndarray, family: str, x: np.ndarray,
                 z: np.ndarray | None, baseline: np.ndarray,
                 baseline_z: float | None) -> np.ndarray:
    w = np.asarray(weights, dtype=np.float64)
    delta = np.asarray(x, dtype=np.float64) - baseline
    a1 = w[:, 1, None] * delta[None, :, 0]
    a2 = w[:, 2, None] * delta[None, :, 1]
    if family == "interaction":
        a1 = a1 + w[:, 3, None] * delta[None, :, 0] * (x[None, :, 1] + baseline[1]) / 2
        a2 = a2 + w[:, 3, None] * delta[None, :, 1] * (x[None, :, 0] + baseline[0]) / 2
    if family == "nuisance":
        if z is None or baseline_z is None:
            raise ValueError("Nuisance IG requires z and baseline_z")
        az = w[:, 3, None] * (z[None, :] - baseline_z)
        return np.stack((a1, a2, az), axis=2)
    if family not in ("linear", "interaction"):
        raise ValueError(f"Unknown family: {family}")
    return np.stack((a1, a2), axis=2)


def score_scale(weights: np.ndarray, family: str, train_x: np.ndarray,
                train_z: np.ndarray | None, batch: int = 256) -> np.ndarray:
    result = np.empty(len(weights), dtype=np.float64)
    for start in range(0, len(weights), batch):
        block = scores(weights[start:start + batch], family, train_x, train_z)
        sd = block.std(axis=1, ddof=0)
        rms = np.sqrt(np.mean(block * block, axis=1))
        constant = np.all(np.asarray(weights[start:start + batch])[:, 1:] == 0, axis=1)
        bad = ~constant & (sd <= 1e-12 * np.maximum(1, rms))
        if np.any(bad):
            raise ArithmeticError("Nonconstant score has degenerate training SD")
        sd[constant] = 0
        result[start:start + batch] = sd
    return result


def completeness(weights: np.ndarray, family: str, x: np.ndarray,
                 z: np.ndarray | None, baseline: np.ndarray,
                 baseline_z: float | None, scale: np.ndarray) -> None:
    a = attributions(weights, family, x, z, baseline, baseline_z).sum(axis=2)
    bx = np.asarray(baseline, dtype=np.float64)[None, :]
    bz = None if family != "nuisance" else np.asarray([baseline_z])
    expected = scores(weights, family, x, z) - scores(weights, family, bx, bz)
    raw_tol = 1e-10 * np.maximum(1, np.maximum(np.abs(scores(weights, family, x, z)),
                                               np.abs(scores(weights, family, bx, bz))))
    if np.any(np.abs(a - expected) > raw_tol):
        raise AssertionError("Raw IG completeness failed")
    safe = np.where(scale == 0, 1.0, scale)
    normalized_a = a / safe[:, None]
    normalized_expected = expected / safe[:, None]
    norm_tol = raw_tol / safe[:, None]
    if np.any(np.abs(normalized_a - normalized_expected) > norm_tol):
        raise AssertionError("Normalized IG completeness failed")
    if np.any((scale == 0)[:, None] & (normalized_a != 0)):
        raise AssertionError("Constant score has nonzero attribution")


def fit_family(weights: np.ndarray, family: str, train_x: np.ndarray,
               train_z: np.ndarray | None, train_y: np.ndarray,
               val_x: np.ndarray, val_z: np.ndarray | None, val_y: np.ndarray,
               epsilon_bp: int = 200, common_optimum: int | None = None,
               batch: int = 256) -> dict:
    errors = np.empty(len(weights), dtype=np.int32)
    for start in range(0, len(weights), batch):
        pred = scores(weights[start:start + batch], family, train_x, train_z) >= 0
        errors[start:start + batch] = np.count_nonzero(pred != train_y, axis=1)
    minimum = int(errors.min())
    ties = np.flatnonzero(errors == minimum)
    val_errors = np.empty(len(ties), dtype=np.int32)
    for start in range(0, len(ties), batch):
        ids = ties[start:start + batch]
        pred = scores(weights[ids], family, val_x, val_z) >= 0
        val_errors[start:start + batch] = np.count_nonzero(pred != val_y, axis=1)
    ref = int(ties[np.argmin(val_errors)])
    base = minimum if common_optimum is None else common_optimum
    cap_errors = base + epsilon_bp * len(train_y) // 10000
    eligible = np.flatnonzero(errors <= cap_errors)
    return {"errors": errors, "optimum": minimum, "reference": ref,
            "cap_errors": cap_errors, "eligible": eligible}


def reduce_family(weights: np.ndarray, family: str, x: np.ndarray,
                  z: np.ndarray | None, ids: np.ndarray, baseline: np.ndarray,
                  baseline_z: float | None, scales: np.ndarray,
                  anchor: np.ndarray, tau: float = 1e-6, batch: int = 256) -> dict:
    n = len(x)
    result = {name: np.zeros((n, 2), dtype=np.int64) for name in
              ("full_pos", "full_neg", "full_zero", "cond_pos", "cond_neg", "cond_zero")}
    result["conditioned_n"] = np.zeros(n, dtype=np.int64)
    result["full_n"] = len(ids)
    result["full_pred_pos"] = np.zeros(n, dtype=np.int64)
    if family == "nuisance":
        for key in ("nuisance_full_pos", "nuisance_full_neg", "nuisance_full_zero",
                    "nuisance_cond_pos", "nuisance_cond_neg", "nuisance_cond_zero"):
            result[key] = np.zeros(n, dtype=np.int64)
    ids = np.asarray(ids, dtype=np.int64)
    for start in range(0, len(ids), batch):
        selected = ids[start:start + batch]
        pred = scores(weights[selected], family, x, z) >= 0
        attr_all = attributions(weights[selected], family, x, z, baseline, baseline_z)
        safe = np.where(scales[selected] == 0, 1.0, scales[selected])
        attr_all = attr_all / safe[:, None, None]
        attr = attr_all[:, :, :2]
        keep = pred == anchor[None, :]
        result["conditioned_n"] += keep.sum(axis=0)
        result["full_pred_pos"] += pred.sum(axis=0)
        for label, mask in (("pos", attr > tau), ("neg", attr < -tau),
                            ("zero", np.abs(attr) <= tau)):
            result["full_" + label] += mask.sum(axis=0)
            result["cond_" + label] += (mask & keep[:, :, None]).sum(axis=0)
        if family == "nuisance":
            az = attr_all[:, :, 2]
            for label, mask in (("pos", az > tau), ("neg", az < -tau),
                                ("zero", np.abs(az) <= tau)):
                result["nuisance_full_" + label] += mask.sum(axis=0)
                result["nuisance_cond_" + label] += (mask & keep).sum(axis=0)
    return result


def matched_points(reductions: list[dict]) -> np.ndarray:
    return np.logical_and.reduce([r["conditioned_n"] > 0 for r in reductions])


def summarize_reduction(reduction: dict, matched: np.ndarray) -> dict:
    def measures(prefix: str, denominator: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        denom = denominator[:, None]
        pos = np.divide(reduction[prefix + "pos"], denom, out=np.full_like(
            reduction[prefix + "pos"], np.nan, dtype=float), where=denom > 0)
        neg = np.divide(reduction[prefix + "neg"], denom, out=np.full_like(
            reduction[prefix + "neg"], np.nan, dtype=float), where=denom > 0)
        zero = np.divide(reduction[prefix + "zero"], denom, out=np.full_like(
            reduction[prefix + "zero"], np.nan, dtype=float), where=denom > 0)
        existential = np.where(denom > 0, ((pos > 0) & (neg > 0)).astype(float), np.nan)
        return 2 * pos * neg, existential, zero

    n = len(matched)
    full = measures("full_", np.full(n, reduction["full_n"]))
    cond = measures("cond_", reduction["conditioned_n"])
    result = {}
    for suffix, values in zip(("pair", "existential", "zero"), full):
        result["unconditional_full_" + suffix] = values
        result["unconditional_matched_" + suffix] = np.where(matched[:, None], values, np.nan)
    for suffix, values in zip(("pair", "existential", "zero"), cond):
        result["conditioned_" + suffix] = np.where(matched[:, None], values, np.nan)
    result["coverage_count"] = int(matched.sum())
    result["coverage_fraction"] = float(matched.mean())
    result["empty_count"] = int(np.count_nonzero(reduction["conditioned_n"] == 0))
    result["singleton_count"] = int(np.count_nonzero(reduction["conditioned_n"] == 1))
    result["predictive_ambiguity_full"] = (float(np.mean((reduction["full_pred_pos"] > 0) &
                                                          (reduction["full_pred_pos"] < reduction["full_n"])))
                                           if reduction["full_n"] else float("nan"))
    return result
