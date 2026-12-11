"""Population classification risk from conditional probabilities on shared integration rows."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from .phase3 import scores


def estimate_risks(weights: np.ndarray, family: str, x: np.ndarray,
                   z: np.ndarray | None, eta: np.ndarray, batch: int = 256,
                   point_batch: int = 4096) -> np.ndarray:
    return estimate_risks_multi(weights, family, x, z, {0: eta}, batch, point_batch)[0]


def estimate_risks_multi(weights: np.ndarray, family: str, x: np.ndarray,
                         z: np.ndarray | None, eta_by_condition: dict,
                         batch: int = 256, point_batch: int = 4096) -> dict:
    if any(len(eta) != len(x) for eta in eta_by_condition.values()):
        raise ValueError("One conditional probability is required per point and condition")
    result = {key: np.zeros(len(weights), dtype=np.float64) for key in eta_by_condition}
    for row_start in range(0, len(x), point_batch):
        stop = row_start + point_batch
        block_x = x[row_start:stop]
        block_z = None if z is None else z[row_start:stop]
        for start in range(0, len(weights), batch):
            prediction = scores(weights[start:start + batch], family, block_x, block_z) >= 0
            for key, eta in eta_by_condition.items():
                p = eta[row_start:stop]
                result[key][start:start + batch] += np.where(prediction, 1 - p, p).sum(axis=1)
    return {key: risk / len(x) for key, risk in result.items()}


def risk_precision(first: np.ndarray, second: np.ndarray, epsilon: float = 0.02) -> dict:
    if first.shape != second.shape or not np.all(np.isfinite(first)) or not np.all(np.isfinite(second)):
        raise ValueError("Risk panels must have matching finite vectors")
    a, b = float(first.min()), float(second.min())
    set_a, set_b = first <= a + epsilon, second <= b + epsilon
    union = np.count_nonzero(set_a | set_b)
    difference = int(np.count_nonzero(set_a ^ set_b))
    average = (first + second) / 2
    threshold = float(average.min() + epsilon)
    near = np.abs(average - threshold) <= 0.002
    values = np.abs(first - second)
    return {"optimum_difference": abs(a - b),
            "risk_diff_p99": float(np.quantile(values, .99, method="linear")),
            "risk_diff_max": float(values.max()),
            "membership_symmetric_difference": difference,
            "membership_difference_fraction": float(difference / union) if union else 0.0,
            "near_threshold_count": int(near.sum()),
            "near_threshold_switches": int(np.count_nonzero(near & (set_a ^ set_b))),
            "combined_optimum": float(average.min()),
            "combined_eligible": int(np.count_nonzero(average <= threshold)),
            "passed": bool(abs(a - b) <= .001 and
                           np.quantile(values, .99, method="linear") <= .002 and
                           (difference / union if union else 0.0) <= .05)}


def cache_key(metadata: dict, weights: np.ndarray) -> str:
    payload = dict(metadata, candidate_sha256=hashlib.sha256(np.ascontiguousarray(weights).tobytes()).hexdigest())
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def save_risk_cache(path: Path, key: str, first: np.ndarray, second: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, key=np.asarray(key), first=first, second=second)


def load_risk_cache(path: Path, key: str) -> tuple[np.ndarray, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive:
        if str(archive["key"]) != key:
            raise ValueError("Population-risk cache key mismatch")
        return archive["first"], archive["second"]
