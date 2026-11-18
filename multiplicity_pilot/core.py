from dataclasses import dataclass
from itertools import product

import numpy as np
from scipy.optimize import brentq
from scipy.special import expit
from scipy.stats import t


@dataclass
class Audit:
    status: str
    ambiguity: float | None = None
    discrepancy: float | None = None
    mask: np.ndarray | None = None


def error_counts(predictions, labels):
    return np.count_nonzero(predictions != labels, axis=1)


def membership(errors, n, base_errors, epsilon_bp):
    return np.flatnonzero(10_000 * (errors - base_errors) <= epsilon_bp * n)


def reference(train_errors, validation_predictions, validation_labels):
    tied = np.flatnonzero(train_errors == train_errors.min())
    return int(tied[error_counts(validation_predictions[tied], validation_labels).argmin()])


def audit(predictions, ref, ids, *, complete):
    if len(ids) == 0:
        return Audit("infeasible" if complete else "unknown")
    if ref not in ids:
        raise ValueError("Eligible models must include the fixed reference")
    disagreements = predictions[ids] != predictions[ref]
    mask = disagreements.any(axis=0)
    return Audit("exact" if complete else "sampled", float(mask.mean()),
                 float(disagreements.mean(axis=1).max()), mask)


def unique_patterns(predictions):
    return len(np.unique(np.packbits(predictions, axis=1), axis=0))


def score_grid(weights_twice):
    def canonical_grid(dimension):
        grid = np.asarray(list(product(weights_twice, repeat=dimension)), dtype=np.int32)
        divisors = np.gcd.reduce(np.abs(grid), axis=1)
        canonical = grid // np.maximum(divisors[:, None], 1)
        # Both the zero score and the positive constant always predict 1.
        canonical[~canonical.any(axis=1), 0] = 1
        return np.unique(canonical, axis=0)

    return canonical_grid(3), canonical_grid(4)


def score_predictions(weights, x):
    x1, x2 = x.T
    # Integer weights represent the original half-step grid up to a positive scale.
    score = weights[:, :1] + weights[:, 1:2] * x1 + weights[:, 2:3] * x2
    if weights.shape[1] == 4:
        score += weights[:, 3:4] * (x1 * x2)
    return score >= 0


def tree_predictions(trees, x):
    rules, thresholds, leaves = trees
    splits = (x.T[:, None, :] >= thresholds[None, :, None]).reshape(-1, len(x))
    root, left, right, leaf_id = rules.T
    idx = 2 * splits[root].astype(np.uint8) + np.where(splits[root], splits[right], splits[left])
    return leaves[leaf_id[:, None], idx]


def tree_grid(thresholds):
    thresholds = np.asarray(thresholds)
    rules = np.asarray(list(product(range(2 * len(thresholds)), repeat=3)))
    full = np.column_stack((np.repeat(rules, 16, axis=0), np.tile(np.arange(16), len(rules))))
    leaves = np.asarray(list(product((False, True), repeat=4)))
    cells = np.asarray(list(product(np.r_[thresholds[0] - 1, thresholds], repeat=2)))
    signatures = tree_predictions((full, thresholds, leaves), cells)
    _, first = np.unique(np.packbits(signatures, axis=1), axis=0, return_index=True)
    return full[np.sort(first)], thresholds, leaves


def synthetic_draw(seed, n, rho, stream=0):
    x_rng, y_rng, flip_rng = [
        np.random.default_rng(s) for s in np.random.SeedSequence([seed, stream]).spawn(3)
    ]
    x = x_rng.standard_normal((n, 2))
    x[:, 1] = rho * x[:, 0] + np.sqrt(1 - rho**2) * x[:, 1]
    return x, y_rng.random(n), flip_rng.random(n)


def probabilities(x, gamma, intercept, signal):
    x1, x2 = x.T
    return expit(intercept + signal[0] * x1 + signal[1] * x2 + gamma * x1 * x2)


def calibrated_intercept(gamma, rho, prevalence, signal):
    nodes, weights = np.polynomial.hermite.hermgauss(64)
    x1, x2 = np.meshgrid(np.sqrt(2) * nodes, np.sqrt(2) * nodes)
    x = np.column_stack((x1.ravel(), (rho * x1 + np.sqrt(1 - rho**2) * x2).ravel()))
    mass = np.outer(weights, weights).ravel() / np.pi
    return float(brentq(lambda b: mass @ probabilities(x, gamma, b, signal) - prevalence,
                         -40, 40))


def corrupt(labels, uniform, rate):
    return np.logical_xor(labels, uniform < rate)


def stratified_split(labels, seed):
    rng = np.random.default_rng(seed)
    partitions = []
    for label in (False, True):
        ids = rng.permutation(np.flatnonzero(labels == label))
        partitions.append(np.split(ids, [round(.6 * len(ids)), round(.8 * len(ids))]))
    return tuple(np.sort(np.concatenate(parts)) for parts in zip(*partitions))


def interval(values):
    values = np.asarray(values, dtype=float)
    n = len(values)
    mean = values.mean()
    sd = values.std(ddof=1)
    radius = t.ppf(.975, n - 1) * sd / np.sqrt(n)
    return {"n": n, "mean": float(mean), "sd": float(sd), "lo": float(mean - radius),
            "hi": float(mean + radius)}
