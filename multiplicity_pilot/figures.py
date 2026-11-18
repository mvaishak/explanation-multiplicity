from itertools import product

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import PercentFormatter
import numpy as np

from .core import interval
from .run import EXPANDED, LINEAR, MODELS, TREE


COLORS = {LINEAR: "#205780", EXPANDED: "#a04720", TREE: "#377354"}


def draw_figures(out, cfg, synthetic, spatial, real):
    out = out / "figures"
    out.mkdir()
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "figure.dpi": 140, "axes.titleweight": "bold", "svg.hashsalt": "dsc291"})
    eps = cfg["main_epsilon_basis_points"]
    selected = [r for r in synthetic if r["epsilon_bp"] == eps]
    rates, strengths = cfg["noise_rates"], cfg["interaction_strengths"]

    def values(metric, model, noise=0, gamma=0, cap_type="relative"):
        rows = [r[metric] for r in selected if (r["model"], r["noise"], r["gamma"], r["cap_type"])
                == (model, noise, gamma, cap_type)]
        return interval(rows)

    def series(ax, x, records, label, color, *, linestyle="-", marker="o"):
        mean = np.asarray([r["mean"] for r in records])
        yerr = [[r["mean"] - r["lo"] for r in records], [r["hi"] - r["mean"] for r in records]]
        ax.errorbar(x, mean, yerr=yerr, label=label, color=color,
                    capsize=3, linewidth=1.4, marker=marker, linestyle=linestyle)
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.grid(axis="y", alpha=.19)

    def finish(fig, name):
        for ext in ("png", "svg"):
            fig.savefig(out / f"{name}.{ext}", bbox_inches="tight",
                        metadata={"Date": None} if ext == "svg" else {})
        plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.4), layout="constrained")
    for ax, metric in zip(axes, ("ambiguity", "discrepancy")):
        for model in MODELS:
            series(ax, rates, [values(metric, model, noise=q) for q in rates], model, COLORS[model])
        ax.set(title=metric.capitalize(), xlabel="Training-label flip probability", xticks=rates)
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    axes[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Label noise and disagreement · γ = 0 · ε = 2 pp")
    finish(fig, "01_label_noise")

    fig, axes = plt.subplots(1, 3, figsize=(9.7, 3.6), layout="constrained")
    for ax, metric in zip(axes, ("ambiguity", "discrepancy", "accuracy")):
        for i, model in enumerate(MODELS):
            series(ax, [i], [values(metric, model, gamma=2)], "Class-relative", COLORS[model])
            if model != TREE and metric != "accuracy":
                series(ax, [i + .20], [values(metric, model, gamma=2, cap_type="common")],
                       "Common cap", COLORS[model], marker="s")
        ax.set(title=metric.capitalize(), xticks=range(3),
               xticklabels=["Linear", "+ product", "Tree"], xlim=(-.35, 2.4))
    axes[0].legend(handles=[Line2D([], [], color=".3", marker=m, ls="", label=l)
                            for m, l in [("o", "Class-relative"), ("s", "Common cap")]],
                   frameon=False, fontsize=8)
    fig.suptitle("Flexibility and clean-test performance · γ = 2 · no injected noise · ε = 2 pp")
    finish(fig, "02_flexibility")

    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.4), sharey=True, layout="constrained")
    for ax, cap, title in zip(axes, ("relative", "common"), ("Class-relative caps", "Common cap")):
        for model in MODELS if cap == "relative" else (LINEAR, EXPANDED):
            series(ax, strengths, [values("ambiguity", model, gamma=g, cap_type=cap) for g in strengths],
                   model, COLORS[model])
        ax.set(title=title, xlabel="True interaction strength (γ)", xticks=strengths)
    axes[0].set_ylabel("Test ambiguity")
    axes[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Interaction strength and ambiguity · no injected noise · ε = 2 pp")
    finish(fig, "03_interaction")

    fig, axes = plt.subplots(1, 3, figsize=(9.8, 3.7), sharex=True, sharey=True, layout="constrained")
    axis = spatial["axis"]
    for ax, (model, cap, title) in zip(axes, [
        (LINEAR, "relative", "Linear"),
        (EXPANDED, "relative", "+ product · relative cap"),
        (EXPANDED, "common", "+ product · common cap"),
    ]):
        ax.contourf(axis, axis, spatial[f"{model}|{cap}"], levels=[-.5, .5, 1.5],
                    colors=["#f1eee8", "#e3a45f"])
        ax.contour(axis, axis, spatial["bayes_probability"], levels=[.5], colors=["#273848"],
                   linewidths=1.2)
        ax.set(title=title, xlabel="x₁", aspect="equal", xticks=[-3, 0, 3], yticks=[-3, 0, 3])
    axes[0].set_ylabel("x₂")
    fig.legend(handles=[Patch(facecolor="#e3a45f", label="Both predictions attainable"),
                        Line2D([], [], color="#273848", label="Bayes boundary")],
               loc="outside lower center", ncols=2, frameon=False, fontsize=9)
    fig.suptitle("Spatial disagreement · seed 29101 · γ = 2 · no injected noise · ε = 2 pp")
    finish(fig, "04_spatial")

    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.6), layout="constrained")
    tolerances = cfg["epsilon_basis_points"]
    for ax, metric in zip(axes, ("ambiguity", "discrepancy", "accuracy")):
        for model, status in product((LINEAR, EXPANDED), ("exact", "sampled")):
            if metric == "accuracy" and (model, status) != (LINEAR, "exact"):
                continue
            intervals = [
                next(r for r in real if (r["model"], r["status"], r["metric"], r["epsilon_bp"],
                                        r["cap_type"]) == (model, status, metric, bp, "relative"))
                for bp in tolerances
            ]
            x = np.asarray(tolerances) / 10_000
            color = "#414752" if metric == "accuracy" else COLORS[model]
            ax.vlines(x, [r["lo"] for r in intervals], [r["hi"] for r in intervals],
                      color=color, alpha=.65)
            ax.plot(x, [r["point"] for r in intervals], label=f"{model} · {status}",
                    color=color, linestyle="--" if status == "sampled" else "-",
                    marker="x" if status == "sampled" else "o")
        title = "Accuracy · both classes" if metric == "accuracy" else metric.capitalize()
        ax.set(title=title, xlabel="Training-error tolerance", xticks=np.asarray(tolerances)/10_000)
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=1 if metric == "accuracy" else 0))
        ax.grid(axis="y", alpha=.19)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=2,
               frameon=False, fontsize=8)
    fig.suptitle("UCI Credit Default · sampled budget of 100 plus the reference")
    finish(fig, "05_credit_default")
