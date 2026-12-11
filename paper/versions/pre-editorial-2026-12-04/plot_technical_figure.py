"""Relayout the archived seed-31001 feature-space display without recomputation."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, Normalize
from matplotlib.lines import Line2D
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results/multiplicity_phase3_p2/figure/seed31001_feature_space_data.npz"
SELECTION = ROOT / "results/multiplicity_phase3_p2/figure/selection_and_checks.json"
OUT = ROOT / "paper/artifacts/seed31001_feature_space_2x2.pdf"


def main():
    info = json.loads(SELECTION.read_text())
    with np.load(DATA) as d:
        x, baseline = d["x"], d["baseline"]
        ambiguity, unanimous = d["ambiguity"], d["unanimous"]
        conditioned_n = d["conditioned_n"]
        pair = [d["pair_x1"], d["pair_x2"]]
        ids = d["chosen_ids"].tolist()
    assert len(x) == info["evaluation_n"] == 8000
    assert int((conditioned_n > 0).sum()) == info["matched_count"]
    assert ids == [v["model_id"] for v in info["chosen"]]
    assert int(ambiguity.sum()) == info["interaction_ambiguity_count"]
    assert int(unanimous.sum()) == info["interaction_unanimous_count"]

    cfg = json.loads((ROOT / "multiplicity_pilot/phase3_config.json").read_text())["confirmatory"]
    # Use the documented calibrated intercept for the existing generator.
    from sys import path
    path.insert(0, str(ROOT))
    from multiplicity_pilot.core import calibrated_intercept
    b = calibrated_intercept(2, cfg["rho"], cfg["prevalence"], tuple(cfg["linear_signal"]))
    grid = np.linspace(-3.5, 3.5, 250)
    xx, yy = np.meshgrid(grid, grid)
    bayes = b + 1.5 * xx + yy + 2 * xx * yy

    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8})
    fig, ax = plt.subplots(2, 2, figsize=(7.1, 6.5), sharex=True, sharey=True)
    fig.subplots_adjust(left=.09, right=.82, bottom=.20, top=.94, wspace=.12, hspace=.22)
    binary = ListedColormap(["#d8dce0", "#263d58"])
    ax[0, 0].scatter(x[:, 0], x[:, 1], c=ambiguity.astype(int), cmap=binary,
                     vmin=0, vmax=1, s=1.1, rasterized=True)
    ax[1, 1].scatter(x[:, 0], x[:, 1], c=unanimous.astype(int), cmap=binary,
                     vmin=0, vmax=1, s=1.1, rasterized=True)
    norm = Normalize(0, .5)
    colors = ("#c94f36", "#357f9e", "#8f64a7")
    for j, a in enumerate((ax[0, 1], ax[1, 0])):
        defined = conditioned_n > 0
        a.scatter(x[defined, 0], x[defined, 1], c=pair[j][defined], cmap="viridis",
                  norm=norm, s=1.1, rasterized=True)
        a.scatter(x[~defined, 0], x[~defined, 1], marker="x", c="#e1493b",
                  s=9, linewidths=.5, rasterized=True)
        for item, color in zip(info["chosen"], colors):
            w = item["canonical_coefficients"]
            crossing = -2 * w[j + 1] / w[3] - baseline[1 - j]
            if j == 0:
                a.axhline(crossing, color=color, lw=1)
            else:
                a.axvline(crossing, color=color, lw=1)
    titles = ["(a) Predictive ambiguity", "(b) IG₁ sign disagreement",
              "(c) IG₂ sign disagreement", "(d) Unanimous prediction"]
    for a, title in zip(ax.ravel(), titles):
        a.contour(xx, yy, bayes, levels=[0], colors="black", linewidths=.8, linestyles="--")
        a.set_title(title)
        a.set_xlim(-3.5, 3.5); a.set_ylim(-3.5, 3.5)
    for a in ax[1]: a.set_xlabel("$x_1$ (standard normal units)")
    for a in ax[:, 0]: a.set_ylabel("$x_2$ (standard normal units)")
    cax = fig.add_axes([.845, .36, .018, .36])
    fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap="viridis"), cax=cax,
                 label="Pairwise probability")
    legend = [Line2D([], [], color="black", ls="--", label="Bayes boundary"),
              Line2D([], [], color="#e1493b", marker="x", ls="", label="Undefined subset")]
    legend += [Line2D([], [], color=c, label=f"$\\beta_3/\\beta_2$ rank {q}%")
               for c, q in zip(colors, (10, 50, 90))]
    fig.legend(handles=legend, loc="lower center", bbox_to_anchor=(.48, .035),
               ncol=3, frameon=False, fontsize=7)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=250)
    plt.close(fig)


if __name__ == "__main__":
    main()
