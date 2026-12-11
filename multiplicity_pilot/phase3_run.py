"""Phase 3 experiment orchestration. Importing this module never starts a run."""

from __future__ import annotations

import numpy as np

from .core import calibrated_intercept, probabilities, stratified_split, synthetic_draw
from .phase3 import (candidate_grids, fit_family, matched_points, nuisance_draw,
                     reduce_family, score_scale, scores, summarize_reduction)


def _mean_metric(values: np.ndarray, selected: np.ndarray) -> float:
    return float(np.mean(values[selected])) if np.any(selected) else float("nan")


def _aggregate(reduction: dict, matched: np.ndarray) -> dict:
    summary = summarize_reduction(reduction, matched)
    out = {"coverage_count": summary["coverage_count"],
           "coverage_fraction": summary["coverage_fraction"],
           "empty_count": summary["empty_count"],
           "singleton_count": summary["singleton_count"],
           "predictive_ambiguity_full": summary["predictive_ambiguity_full"],
           "eligible_count": reduction["full_n"]}
    nonempty = reduction["conditioned_n"][reduction["conditioned_n"] > 0]
    out["conditioned_subset_mean"] = float(nonempty.mean()) if len(nonempty) else None
    out["conditioned_subset_min"] = int(nonempty.min()) if len(nonempty) else None
    out["conditioned_subset_max"] = int(nonempty.max()) if len(nonempty) else None
    unanimous = ((reduction["full_pred_pos"] == 0) |
                 (reduction["full_pred_pos"] == reduction["full_n"])) & (reduction["full_n"] > 0)
    out["unanimous_count"] = int(unanimous.sum())
    out["unanimous_fraction"] = float(unanimous.mean())
    out["unanimous_pair"] = _mean_metric(summary["unconditional_full_pair"].mean(axis=1),
                                          unanimous)
    out["unanimous_existential"] = _mean_metric(
        summary["unconditional_full_existential"].mean(axis=1), unanimous)
    for source, selected in (("unconditional_full", np.ones(len(matched), dtype=bool)),
                             ("unconditional_matched", matched),
                             ("conditioned_matched", matched)):
        for metric in ("pair", "existential", "zero"):
            summary_key = ("conditioned_" + metric if source == "conditioned_matched"
                           else source + "_" + metric)
            value = summary[summary_key]
            out[source + "_" + metric] = _mean_metric(value.mean(axis=1), selected)
            out[source + "_" + metric + "_features"] = [
                _mean_metric(value[:, j], selected) for j in range(2)]
    if "nuisance_full_pos" in reduction:
        for prefix, denominator, selected, label in (
            ("nuisance_full_", np.full(len(matched), reduction["full_n"]),
             np.ones(len(matched), dtype=bool), "nuisance_full"),
            ("nuisance_cond_", reduction["conditioned_n"], matched,
             "nuisance_conditioned_matched"),
        ):
            p = np.divide(reduction[prefix + "pos"], denominator,
                          out=np.full(len(matched), np.nan), where=denominator > 0)
            m = np.divide(reduction[prefix + "neg"], denominator,
                          out=np.full(len(matched), np.nan), where=denominator > 0)
            z = np.divide(reduction[prefix + "zero"], denominator,
                          out=np.full(len(matched), np.nan), where=denominator > 0)
            out[label + "_pair"] = _mean_metric(2 * p * m, selected)
            out[label + "_zero"] = _mean_metric(z, selected)
    return out


def compare_sets(weights: dict[str, np.ndarray], x: np.ndarray, z: np.ndarray,
                 eligible_by_policy: dict[str, dict[str, np.ndarray]],
                 anchor: np.ndarray, baseline: np.ndarray, baseline_z: float,
                 scales: dict[str, np.ndarray], tau: float = 1e-6) -> dict:
    reduced = {}
    output = {}
    for policy, family_sets in eligible_by_policy.items():
        reduced[policy] = {}
        for family, w in weights.items():
            reduced[policy][family] = reduce_family(
                w, family, x, z if family == "nuisance" else None,
                family_sets[family], baseline, baseline_z if family == "nuisance" else None,
                scales[family], anchor, tau=tau)
        matched = matched_points(list(reduced[policy].values()))
        output[policy] = {"coverage_count": int(matched.sum()),
                          "coverage_fraction": float(matched.mean())}
        for family, value in reduced[policy].items():
            output[policy][family] = _aggregate(value, matched)
    direct_policies = [name for name in ("relative", "training", "population", "intersection")
                       if name in reduced]
    if len(direct_policies) > 1:
        all_matched = matched_points([v for name in direct_policies
                                     for v in reduced[name].values()])
        output["all_definitions"] = {"coverage_count": int(all_matched.sum()),
                                     "coverage_fraction": float(all_matched.mean())}
        for policy in direct_policies:
            families = reduced[policy]
            output["all_definitions"][policy] = {
                name: _aggregate(value, all_matched) for name, value in families.items()}
    return output


def measure_partition(train_x: np.ndarray, train_z: np.ndarray,
                      train_y: np.ndarray, val_x: np.ndarray, val_z: np.ndarray,
                      val_y: np.ndarray, eval_x: np.ndarray, eval_z: np.ndarray,
                      weights: dict[str, np.ndarray],
                      population_risks: dict[str, np.ndarray] | None = None,
                      epsilon_bp: int = 200, tau: float = 1e-6) -> dict:
    baseline = train_x.mean(axis=0)
    baseline_z = float(train_z.mean()) if train_z is not None else 0.0
    scales = {family: score_scale(w, family, train_x,
                                  train_z if family == "nuisance" else None)
              for family, w in weights.items()}
    fits = {family: fit_family(w, family, train_x,
                               train_z if family == "nuisance" else None, train_y,
                               val_x, val_z if family == "nuisance" else None, val_y,
                               epsilon_bp=epsilon_bp)
            for family, w in weights.items()}
    linear_optimum = fits["linear"]["optimum"]
    if any(fits[family]["optimum"] > linear_optimum for family in weights):
        raise AssertionError("Linear embedding failed to preserve optimum ordering")
    anchor = (scores(weights["linear"][fits["linear"]["reference"]:fits["linear"]["reference"] + 1],
                     "linear", eval_x, None)[0] >= 0)
    sets = {"relative": {family: fit["eligible"] for family, fit in fits.items()},
            "common": {family: np.flatnonzero(fit["errors"] <=
                                              linear_optimum + epsilon_bp * len(train_y) // 10000)
                       for family, fit in fits.items()}}
    if population_risks is not None:
        population = {family: np.flatnonzero(risk <= risk.min() + epsilon_bp / 10000)
                      for family, risk in population_risks.items()}
        sets["population"] = population
        sets["intersection"] = {family: np.intersect1d(sets["relative"][family], ids)
                                for family, ids in population.items()}
    reports = compare_sets(weights, eval_x, eval_z, sets, anchor, baseline, baseline_z,
                           scales, tau=tau)
    r = reports["relative"]
    contrasts = {"interaction_minus_linear": r["interaction"]["conditioned_matched_pair"]
                 - r["linear"]["conditioned_matched_pair"]}
    if "nuisance" in r:
        contrasts["interaction_minus_nuisance"] = (
            r["interaction"]["conditioned_matched_pair"]
            - r["nuisance"]["conditioned_matched_pair"])
    return {"fits": fits, "reports": reports, "contrasts": contrasts,
            "baseline": baseline, "baseline_z": baseline_z,
            "scales": scales, "anchor": anchor}


def measure_synthetic_replicate(seed: int, eval_seed: int, gamma: float,
                                radius: int = 8, n_train: int = 400,
                                n_validation: int = 400, n_eval: int = 8000,
                                population_risks: dict[str, np.ndarray] | None = None,
                                rho: float = .25, signal: tuple[float, float] = (1.5, 1.0),
                                prevalence: float = .5, epsilon_bp: int = 200,
                                tau: float = 1e-6) -> dict:
    intercept = calibrated_intercept(gamma, rho, prevalence, signal)
    train_x, train_u, _ = synthetic_draw(seed, n_train, rho, stream=0)
    val_x, val_u, _ = synthetic_draw(seed, n_validation, rho, stream=1)
    eval_x, _, _ = synthetic_draw(eval_seed, n_eval, rho, stream=0)
    train_z = nuisance_draw(seed, n_train, rho, stream=0)
    val_z = nuisance_draw(seed, n_validation, rho, stream=1)
    eval_z = nuisance_draw(eval_seed, n_eval, rho, stream=0)
    train_y = train_u < probabilities(train_x, gamma, intercept, signal)
    val_y = val_u < probabilities(val_x, gamma, intercept, signal)
    weights = candidate_grids(radius)
    result = measure_partition(train_x, train_z, train_y, val_x, val_z, val_y,
                               eval_x, eval_z, weights, population_risks,
                               epsilon_bp=epsilon_bp, tau=tau)
    return {"seed": seed, "gamma": gamma, "relative": result["reports"]["relative"],
            **result}


def measure_credit_split(seed: int, source: tuple, radius: int = 8,
                         epsilon_bp: int = 200, tau: float = 1e-6) -> dict:
    """Measure an existing Credit split from (source_ids, raw_features, labels, digest)."""
    source_ids, raw_x, labels, digest = source
    if len(source_ids) != len(raw_x) or len(labels) != len(raw_x):
        raise ValueError("Credit source arrays must align")
    partitions = stratified_split(labels, seed)
    center = raw_x[partitions[0]].mean(axis=0)
    scale = raw_x[partitions[0]].std(axis=0, ddof=0)
    if np.any(scale == 0):
        raise ArithmeticError("Credit training feature SD is zero")
    train_x, val_x, eval_x = ((raw_x[part] - center) / scale for part in partitions)
    train_y, val_y = (labels[part] for part in partitions[:2])
    weights = candidate_grids(radius)
    weights.pop("nuisance")
    result = measure_partition(train_x, None, train_y, val_x, None, val_y,
                               eval_x, None, weights, epsilon_bp=epsilon_bp, tau=tau)
    result.update(seed=seed, source_sha256=digest,
                  split_source_ids=[source_ids[part] for part in partitions],
                  center=center, scale=scale)
    return result
