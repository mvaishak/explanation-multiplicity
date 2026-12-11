"""Post-confirmatory feature-space figure for frozen seed 31001 and panel."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np

from .core import calibrated_intercept, synthetic_draw
from .phase3 import candidate_grids, nuisance_draw, reduce_family, summarize_reduction
from .phase3_cli import frozen_config
from .phase3_p2 import OUT, assert_archive_unchanged


def main() -> None:
    assert_archive_unchanged()
    config, digest = frozen_config()
    p = config["confirmatory"]
    seed, gamma = 31001, 2
    x, _, _ = synthetic_draw(p["evaluation_seed"], p["evaluation_n"], p["rho"])
    z = nuisance_draw(p["evaluation_seed"], p["evaluation_n"], p["rho"])
    archive = Path("results/multiplicity_phase3_confirm/synthetic/seed31001_gamma2.npz")
    with np.load(archive) as d:
        baseline, baseline_z, anchor = d["baseline"], float(d["baseline_z"]), d["anchor"]
        weights = candidate_grids(8)
        reductions = {family: reduce_family(weights[family], family, x,
            z if family == "nuisance" else None, d[f"{family}_eligible"], baseline,
            baseline_z if family == "nuisance" else None, d[f"{family}_scale"],
            anchor, tau=p["tau_normalized"])
            for family in weights}
        eligible = d["interaction_eligible"].copy()
    matched = np.logical_and.reduce([r["conditioned_n"] > 0 for r in reductions.values()])
    interaction = reductions["interaction"]
    metrics = summarize_reduction(interaction, matched)
    record = next(r for r in map(json.loads, Path("results/multiplicity_phase3_confirm/synthetic/replicates.jsonl").open())
                  if r["seed"] == seed and r["gamma"] == gamma)
    expected = record["reports"]["relative"]["interaction"]["conditioned_matched_pair"]
    observed = float(np.nanmean(metrics["conditioned_pair"].mean(axis=1)))
    if abs(expected - observed) > 1e-9 or matched.sum() != record["reports"]["relative"]["coverage_count"]:
        raise AssertionError("Figure reducer disagrees with frozen seed result")
    ambiguity = ((interaction["full_pred_pos"] > 0) &
                 (interaction["full_pred_pos"] < interaction["full_n"]))
    unanimous = ~ambiguity
    # Rank eligible models by beta3/beta2; beta2=0 has undefined ratio.
    candidates = [(int(i), float(weights["interaction"][i, 3] / weights["interaction"][i, 2]))
                  for i in eligible if weights["interaction"][i, 2] != 0]
    candidates.sort(key=lambda item: (item[1], item[0]))
    ranks = [round(q * (len(candidates) - 1)) for q in (.1, .5, .9)]
    chosen = [candidates[i] for i in ranks]
    out = OUT / "figure"
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / "seed31001_feature_space_data.npz", x=x, anchor=anchor,
        matched=matched, conditioned_n=interaction["conditioned_n"], ambiguity=ambiguity,
        unanimous=unanimous, pair_x1=metrics["conditioned_pair"][:, 0],
        pair_x2=metrics["conditioned_pair"][:, 1], baseline=baseline,
        chosen_ids=np.array([i for i, _ in chosen]))
    plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8,
                         "xtick.labelsize": 7, "ytick.labelsize": 7})
    fig, axes = plt.subplots(4, 1, figsize=(3.5, 10.2), sharex=True, sharey=True,
                             layout="constrained")
    axes = axes.ravel()
    extent = [-3.5, 3.5]
    intercept = calibrated_intercept(gamma, p["rho"], p["prevalence"], tuple(p["linear_signal"]))
    grid = np.linspace(*extent, 250)
    xx, yy = np.meshgrid(grid, grid)
    boundary = intercept + p["linear_signal"][0] * xx + p["linear_signal"][1] * yy + gamma * xx * yy
    for ax in axes:
        ax.contour(xx, yy, boundary, levels=[0], colors="black", linewidths=.8, linestyles="--")
        ax.set_xlim(extent); ax.set_ylim(extent)
        ax.set_xlabel("x₁ (standard normal units)")
        ax.set_ylabel("x₂ (standard normal units)")
    binary_cmap = ListedColormap(("#d8dce0", "#263d58"))
    axes[0].scatter(x[:, 0], x[:, 1], c=ambiguity.astype(float), cmap=binary_cmap,
                    vmin=0, vmax=1, s=1.2, rasterized=True)
    axes[0].set_title("Predictive ambiguity (dark = yes)")
    axes[3].scatter(x[:, 0], x[:, 1], c=unanimous.astype(float), cmap=binary_cmap,
                    vmin=0, vmax=1, s=1.2, rasterized=True)
    axes[3].set_title("Unanimous prediction (dark = yes)")
    colors = ("#c94f36", "#357f9e", "#8f64a7")
    for j, ax in enumerate(axes[1:3]):
        defined = interaction["conditioned_n"] > 0
        vals = metrics["conditioned_pair"][:, j]
        sc = ax.scatter(x[defined, 0], x[defined, 1], c=vals[defined],
                        cmap="viridis", vmin=0, vmax=.5, s=1.2, rasterized=True)
        ax.scatter(x[~defined, 0], x[~defined, 1], marker="x", c="#df3b2f",
                   s=9, linewidths=.5, label="Undefined subset", rasterized=True)
        for (idx, ratio), color, q in zip(chosen, colors, (10, 50, 90)):
            w = weights["interaction"][idx]
            if w[3] != 0:
                crossing = -2 * w[j + 1] / w[3] - baseline[1 - j]
                if j == 0:
                    ax.axhline(crossing, color=color, lw=1.05, label=f"β₃/β₂ q{q}, ID {idx}")
                else:
                    ax.axvline(crossing, color=color, lw=1.05, label=f"β₃/β₂ q{q}, ID {idx}")
        ax.set_title(f"Conditioned pairwise IG sign disagreement: x{j + 1}")
        fig.colorbar(sc, ax=ax, label="Pair probability", shrink=.7)
    axes[1].legend(loc="lower left", fontsize=5, framealpha=.9)
    fig.suptitle("Seed 31001; γ = 2; quarter-step; n = 8,000", fontsize=8)
    fig.savefig(out / "seed31001_feature_space.pdf", dpi=250)
    fig.savefig(out / "seed31001_feature_space.png", dpi=250)
    plt.close(fig)
    (out / "selection_and_checks.json").write_text(json.dumps({
        "stage": "post_confirmatory_exploratory", "configuration_sha256": digest,
        "seed": seed, "gamma": gamma, "evaluation_seed": p["evaluation_seed"],
        "evaluation_n": len(x), "matched_count": int(matched.sum()),
        "interaction_conditioned_undefined_count": int(np.count_nonzero(interaction["conditioned_n"] == 0)),
        "interaction_ambiguity_count": int(ambiguity.sum()),
        "interaction_unanimous_count": int(unanimous.sum()),
        "conditioned_pair_mean": observed, "archive_conditioned_pair_mean": expected,
        "selection_rule": "Sort eligible Interaction models with beta2 != 0 by beta3/beta2, break ties by canonical ID; nearest ranks at 10%, 50%, 90%.",
        "eligible_count": len(eligible), "ratio_defined_count": len(candidates),
        "chosen": [{"quantile": q, "model_id": i, "beta3_over_beta2": ratio,
                    "canonical_coefficients": weights["interaction"][i].tolist()}
                   for q, (i, ratio) in zip((10, 50, 90), chosen)]
    }, indent=2) + "\n")
    assert_archive_unchanged()


if __name__ == "__main__":
    main()
