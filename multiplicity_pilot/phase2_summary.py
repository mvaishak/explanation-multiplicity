"""Paired estimands, coverage summaries and figures for frozen Phase 2 outputs."""
import argparse
import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .core import calibrated_intercept, interval, probabilities
from .run import save_csv

CONTEXT = ("suite", "cohort", "grid", "seed", "gamma", "noise", "mask", "panel")
DESIGN = ("suite", "grid", "gamma", "noise", "panel", "epsilon_bp")
INTS = ("cell", "seed", "mask", "epsilon_bp", "n_train", "n_test", "optimum", "test_error",
        "eligible", "patterns", "a", "d", "low_a", "low_n", "shared_d", "linear_retained")


def read_exact(out):
    with (out / "exact.csv").open() as f:
        return [
            {key: (int(value) if key in INTS else float(value)
                   if key in {"noise", "expected_accuracy", "clean_jaccard"} else value)
             if value != "" else None for key, value in row.items()}
            for row in csv.DictReader(f)
        ]


def mean_interval(values, synthetic=True):
    values = np.asarray(values, dtype=float)
    stats = dict(n=len(values), mean=float(values.mean()), sd=float(values.std(ddof=1)),
                 p05=float(np.quantile(values, .05)), p95=float(np.quantile(values, .95)),
                 minimum=float(values.min()), maximum=float(values.max()))
    if synthetic:
        limits = interval(values)
        stats.update(lo=limits["lo"], hi=limits["hi"])
    else:
        stats.update(lo=None, hi=None)
    return stats


def summarize_rows(rows, dimensions, measures):
    by_draw = defaultdict(list)
    for row in rows:
        for field in measures:
            if row.get(field) is not None:
                key = tuple(row[k] for k in dimensions), field, row["seed"]
                by_draw[key].append(row[field])
    groups = defaultdict(list)
    for (key, field, _), values in by_draw.items():
        groups[key, field].append(np.mean(values))
    return [dict(zip(dimensions, key), metric=field,
                 **mean_interval(values, synthetic=key[0] == "synthetic"))
            for (key, field), values in groups.items()]


def contrast_rows(exact, archive):
    groups = defaultdict(dict)
    for row in exact:
        if row["cohort"] == "new":
            key = tuple(row[k] for k in (*CONTEXT, "epsilon_bp"))
            groups[key][row["model"], row["cap"]] = row
    contrasts = []
    for key, cells in groups.items():
        l = cells["linear", "relative"]
        r = cells["product", "relative"]
        c = cells["product", "common"]
        n = l["n_test"]
        fields = dict(zip((*CONTEXT, "epsilon_bp"), key))
        row = dict(
            **fields,
            optimum_gain=(l["optimum"] - r["optimum"]) / l["n_train"],
            optima_equal=int(l["optimum"] == r["optimum"]),
            accuracy_gain=(l["test_error"] - r["test_error"]) / n,
            expected_accuracy_gain=(r["expected_accuracy"] - l["expected_accuracy"]
                                    if r["expected_accuracy"] is not None else None),
            linear_eligible=l["eligible"], relative_eligible=r["eligible"],
            common_eligible=c["eligible"], linear_patterns=l["patterns"],
            relative_patterns=r["patterns"], common_patterns=c["patterns"],
            coefficient_retention=r["eligible"] / c["eligible"],
            pattern_retention=r["patterns"] / c["patterns"],
            linear_retention=r["linear_retained"] / l["eligible"],
            d_shared_common_gain=(c["shared_d"] - l["d"]) / n,
        )
        for metric in ("a", "d"):
            row.update({
                f"{metric}_linear": l[metric] / n, f"{metric}_relative": r[metric] / n,
                f"{metric}_common": c[metric] / n,
                f"{metric}_common_gain": (c[metric] - l[metric]) / n,
                f"{metric}_relative_gain": (r[metric] - l[metric]) / n,
                f"{metric}_tightening": (c[metric] - r[metric]) / n,
            })
        m_l = archive[f'{l["cell"]}_mask']
        m_r = archive[f'{r["cell"]}_mask']
        row["a_relative_added"] = int(np.bitwise_count(m_r & ~m_l).sum()) / n
        row["a_relative_lost"] = int(np.bitwise_count(m_l & ~m_r).sum()) / n
        if l["low_n"] is not None:
            low, high = l["low_n"], n - l["low_n"]
            for label, entry in (("linear", l), ("relative", r), ("common", c)):
                row[f"near_{label}"] = entry["low_a"] / low
                row[f"far_{label}"] = (entry["a"] - entry["low_a"]) / high
            for region in ("near", "far"):
                row[f"{region}_relative_gain"] = row[f"{region}_relative"] - row[f"{region}_linear"]
                row[f"{region}_tightening"] = row[f"{region}_common"] - row[f"{region}_relative"]
            removed = c["a"] - r["a"]
            row["removed_far_share"] = (removed - c["low_a"] + r["low_a"]) / removed if removed else None
        contrasts.append(row)
    # CSV exposes a fixed schema even for Credit rows with no Bayes margin.
    columns = list(dict.fromkeys(k for row in contrasts for k in row))
    return [{k: row.get(k) for k in columns} for row in contrasts]


def noise_rows(exact, archive):
    groups = defaultdict(dict)
    for row in exact:
        if (row["suite"] == "synthetic" and row["grid"] == "quarter"
                and row["panel"] == "primary" and row["gamma"] in ("0", "2")):
            key = row["seed"], row["gamma"], row["model"], row["epsilon_bp"], row["cap"]
            groups[key][row["noise"], row["mask"]] = row
    result = []
    for (seed, gamma, model, eps, cap), cells in groups.items():
        base = cells[0, 0]
        n = base["n_test"]
        rates = sorted({rate for rate, _ in cells})
        for rate, prior in zip(rates, [0.0, *rates[:-1]]):
            current = [row for (r, _), row in cells.items() if r == rate]
            previous = [row for (r, _), row in cells.items() if r == prior]
            for cell in current:
                other = cells.get((rate, 2 if cell["mask"] == 0 else 0))
                disagreement = 0.0
                if other is not None:
                    def ref_array(row):
                        path = "_".join(str(row[k]) if k != "noise" or row[k] != 0 else "0"
                                        for k in CONTEXT)
                        return archive[f"{path}_{model}_ref"]
                    disagreement = int(np.bitwise_count(ref_array(cell) ^ ref_array(other)).sum()) / n
                result.append(dict(
                    suite="synthetic", grid="quarter", panel="primary", seed=seed, gamma=gamma,
                    model=model, epsilon_bp=eps, cap=cap, noise=rate, mask=cell["mask"],
                    ambiguity=cell["a"] / n, discrepancy=cell["d"] / n,
                    accuracy=1 - cell["test_error"] / n,
                    optimum=cell["optimum"] / cell["n_train"], clean_jaccard=cell["clean_jaccard"],
                    actual_flips=int(cell["actual_flips"]) / cell["n_train"],
                    reference_mask_disagreement=disagreement,
                    delta_a=(cell["a"] - base["a"]) / n, delta_d=(cell["d"] - base["d"]) / n,
                    adjacent_a=(cell["a"] - np.mean([r["a"] for r in previous])) / n,
                    adjacent_d=(cell["d"] - np.mean([r["d"] for r in previous])) / n,
                ))
    return result


def sampling_summary(out, exact, practical_margin):
    by_cell = {row["cell"]: row for row in exact}
    keys = ("suite", "grid", "gamma", "epsilon_bp", "cap", "budget_type", "budget")
    bucket = defaultdict(list)
    with gzip.open(out / "sampling.csv.gz", "rt", newline="") as f:
        for row in csv.DictReader(f):
            l = by_cell[int(row["linear_cell"])]
            p = by_cell[int(row["product_cell"])]
            n = l["n_test"]
            for metric in ("a", "d"):
                dl, dp = int(row[f"linear_{metric}"]), int(row[f"product_{metric}"])
                target, estimate = p[metric] - l[metric], dp - dl
                bucket[tuple(row[k] for k in keys), metric].append((
                    l["seed"], (l[metric] - dl) / n, (p[metric] - dp) / n,
                    abs(target - estimate) / n, target, estimate,
                    int(row["linear_eligible"]) / l["eligible"],
                    int(row["product_eligible"]) / p["eligible"], n,
                    int(row["linear_proposals"]), int(row["product_proposals"]),
                ))
    output = []
    for (key, metric), values in bucket.items():
        array = np.asarray(values)
        seed, l_gap, p_gap, delta_error, truth, sample, l_recall, p_recall, n, lb, pb = array.T
        truth_sign, sample_sign = np.sign(truth), np.sign(sample)
        practical_truth = truth_sign * (np.abs(truth) > practical_margin * n)
        practical_sample = sample_sign * (np.abs(sample) > practical_margin * n)
        strict = truth_sign * sample_sign == -1
        missed = (truth_sign != 0) & (sample_sign == 0)
        false = (truth_sign == 0) & (sample_sign != 0)
        practical_strict = practical_truth * practical_sample == -1
        practical_missed = (practical_truth != 0) & (practical_sample == 0)
        practical_false = (practical_truth == 0) & (practical_sample != 0)
        identified = truth_sign != 0
        practical_identified = practical_truth != 0
        draws = np.unique(seed)
        seed_rate = [strict[seed == s].mean() for s in draws]
        seed_with_order = [strict[(seed == s) & identified].mean()
                           for s in draws if np.any((seed == s) & identified)]
        variability = mean_interval(seed_rate, synthetic=key[0] == "synthetic")
        n_order = identified.sum()
        p_order = practical_identified.sum()
        output.append(dict(
            zip(keys, key), metric=metric, rows=len(values), draws=len(draws),
            linear_proposals=int(lb[0]), product_proposals=int(pb[0]),
            linear_mean_gap=float(l_gap.mean()), product_mean_gap=float(p_gap.mean()),
            linear_p90_gap=float(np.quantile(l_gap, .9)), product_p90_gap=float(np.quantile(p_gap, .9)),
            linear_recall=float(l_recall.mean()), product_recall=float(p_recall.mean()),
            mean_class_diff_error=float(delta_error.mean()), exact_order_trials=int(n_order),
            exact_tie_trials=int((~identified).sum()), reversals=int(strict.sum()),
            misses=int(missed.sum()), false_orders=int(false.sum()),
            reversal_rate_per_draw=variability["mean"], reversal_rate_draw_sd=variability["sd"],
            reversal_rate_draw_lo=variability["lo"], reversal_rate_draw_hi=variability["hi"],
            reversal_rate_given_order=(float(np.mean(seed_with_order)) if n_order else None),
            practical_order_trials=int(p_order), practical_tie_trials=int((~practical_identified).sum()),
            practical_reversals=int(practical_strict.sum()), practical_misses=int(practical_missed.sum()),
            practical_false_orders=int(practical_false.sum()),
        ))
    return output


def plotted_interval(ax, x, values, label, **options):
    mean = np.array([r["mean"] for r in values]) * 100
    lo = np.array([r["lo"] for r in values]) * 100
    hi = np.array([r["hi"] for r in values]) * 100
    ax.errorbar(x, mean, yerr=[mean - lo, hi - mean], marker="o", capsize=3, label=label, **options)


def figures(out, summaries, noise_summary, coverage, exact, archive, pilot):
    def synthetic(grid, gamma, eps, metric):
        return next(row for row in summaries if
                    (row["suite"], row["grid"], row["gamma"], row["panel"],
                     row["epsilon_bp"], row["noise"], row["metric"]) ==
                    ("synthetic", grid, gamma, "primary", eps, 0, metric))

    with plt.rc_context({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False}):
        fig, axes = plt.subplots(1, 2, figsize=(10, 4.0), layout="constrained", sharey=True)
        labels = {"a_common_gain": "Product minus linear, common",
                  "a_tightening": "Removed by tighter cap",
                  "a_relative_gain": "Product minus linear, relative"}
        eps = [0, 100, 200, 400]
        grids = ["half", "quarter", "eighth"]
        for metric, label in labels.items():
            plotted_interval(axes[0], np.array(eps) / 100,
                             [synthetic("quarter", "2", e, metric) for e in eps], label)
            plotted_interval(axes[1], ["½", "¼", "⅛"],
                             [synthetic(g, "2", 200, metric) for g in grids], label)
        axes[0].set(xlabel="Excess error tolerance (pp)", ylabel="Ambiguity difference (pp)",
                    title="Quarter-step grid")
        axes[0].set_xticks(np.array(eps) / 100)
        axes[1].set(xlabel="Coefficient step", title="Tolerance of 2 pp")
        for ax in axes:
            ax.axhline(0, c="0.75", lw=1, zorder=0)
        handles, captions = axes[0].get_legend_handles_labels()
        fig.legend(handles, captions, frameon=False, loc="outside lower center", ncols=3)
        fig.savefig(out / "cap_and_resolution.png", dpi=180)
        plt.close(fig)

        fig, axes = plt.subplots(1, 2, figsize=(10, 3.7), layout="constrained")
        gamma = ["0", "0.5", "1", "1.5", "2"]
        for metric, label in (("optimum_gain", "Training optimum gain"),
                              ("accuracy_gain", "Clean test accuracy gain")):
            plotted_interval(axes[0], list(map(float, gamma)),
                             [synthetic("quarter", g, 200, metric) for g in gamma], label)
        rates = [0, .05, .15, .30]
        for cap, label in (("relative", "Fixed excess error"), ("scaled", "Contraction-scaled")):
            values = [next(r for r in noise_summary if
                           (r["gamma"], r["model"], r["cap"], r["epsilon_bp"], r["noise"], r["metric"])
                           == ("0", "linear", cap, 200, q, "delta_a")) for q in rates]
            plotted_interval(axes[1], np.asarray(rates) * 100, values, label)
        axes[0].set(xlabel="True interaction coefficient γ", ylabel="Product minus linear (pp)",
                    title="Representation and fit")
        axes[0].set_xticks(list(map(float, gamma)))
        axes[1].set(xlabel="Label flip probability (%)", ylabel="Change in ambiguity (pp)",
                    title="Linear class at γ=0, tolerance of 2 pp")
        for ax in axes:
            ax.legend(frameon=False, fontsize=8)
            ax.axhline(0, c="0.75", lw=1, zorder=0)
        fig.savefig(out / "interaction_and_noise.png", dpi=180)
        plt.close(fig)

        fig, axes = plt.subplots(1, 3, figsize=(10.4, 3.35), layout="constrained", sharex=True, sharey=True)
        x = archive["evaluation_primary_x"]
        bins = np.linspace(-2.8, 2.8, 29)
        points = np.linspace(-2.8, 2.8, 160)
        xx, yy = np.meshgrid(points, points)
        gamma = 2
        intercept = calibrated_intercept(gamma, pilot["rho"], pilot["prevalence"], pilot["linear_signal"])
        p = probabilities(np.column_stack((xx.ravel(), yy.ravel())), gamma,
                          intercept, pilot["linear_signal"]).reshape(xx.shape)
        for ax, model, cap, label in zip(
            axes, ("linear", "product", "product"), ("relative", "relative", "common"),
            ("Linear", "Product, relative cap", "Product, common cap"),
        ):
            masks = [np.unpackbits(archive[f'{r["cell"]}_mask'], count=len(x)) for r in exact if
                     (r["suite"], r["grid"], r["gamma"], r["panel"], r["epsilon_bp"],
                      r["noise"], r["model"], r["cap"]) ==
                     ("synthetic", "quarter", "2", "primary", 200, 0, model, cap)]
            counts, *_ = np.histogram2d(*x.T, bins=[bins, bins])
            weights, *_ = np.histogram2d(*x.T, bins=[bins, bins], weights=np.mean(masks, axis=0))
            cell_mean = np.divide(weights, counts, out=np.full_like(weights, np.nan), where=counts >= 3)
            hm = ax.pcolormesh(bins, bins, cell_mean.T, vmin=0, vmax=1, cmap="magma")
            ax.contour(xx, yy, p, levels=[.5], colors=["#53d2e5"], linewidths=1.2)
            ax.set(title=label, xlabel="Feature 1", aspect="equal")
        axes[0].set_ylabel("Feature 2")
        fig.colorbar(hm, ax=axes, label="Ambiguity frequency across draws")
        fig.savefig(out / "disagreement_regions.png", dpi=180, bbox_inches="tight", pad_inches=.12)
        plt.close(fig)

        fig, axes = plt.subplots(1, 2, figsize=(10, 3.7), layout="constrained")
        rows = [r for r in coverage if (r["suite"], r["gamma"], r["grid"], r["epsilon_bp"],
                                        r["cap"], r["metric"]) ==
                ("credit", "", "quarter", "200", "relative", "a")]
        for ax, method in zip(axes, ("count", "fraction")):
            group = sorted((r for r in rows if r["budget_type"] == method), key=lambda r: float(r["budget"]))
            x = [float(r["budget"]) * (100 if method == "fraction" else 1) for r in group]
            for name in ("linear", "product"):
                ax.plot(x, [100 * r[f"{name}_mean_gap"] for r in group], marker="o", label=name.title())
            ax.set(xscale="log", xlabel="Proposals per class" if method == "count" else "Universe searched (%)",
                   ylabel="Mean ambiguity underestimation (pp)")
            ax.set_xticks(x, [f"{v:g}" for v in x])
            ax.legend(frameon=False)
        fig.savefig(out / "credit_search_coverage.png", dpi=180)
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    out = parser.parse_args().out
    cfg = json.loads(Path("multiplicity_pilot/phase2_config.json").read_text())
    pilot = json.loads(Path(cfg["pilot_config"]).read_text())
    exact = read_exact(out)
    with np.load(out / "exact_arrays.npz") as archive:
        contrasts = contrast_rows(exact, archive)
        noise = noise_rows(exact, archive)
        measures = [k for k in contrasts[0] if k not in (*CONTEXT, "epsilon_bp")]
        summaries = summarize_rows(contrasts, DESIGN, measures)
        noise_keys = (*DESIGN, "model", "cap")
        noise_metrics = [key for key in noise[0] if key not in {*noise_keys, "seed", "mask"}]
        noise_summary = summarize_rows(noise, noise_keys, noise_metrics)
        coverage = sampling_summary(out, exact, cfg["ranking_practical_margin"])
        save_csv(out / "paired_draws.csv", contrasts)
        save_csv(out / "paired_summary.csv", summaries)
        save_csv(out / "noise_draws.csv", noise)
        save_csv(out / "noise_summary.csv", noise_summary)
        save_csv(out / "sampling_summary.csv", coverage)
        clean = {(r["seed"], r["gamma"]): r for r in contrasts if
                 (r["suite"], r["grid"], r["panel"], r["epsilon_bp"], r["noise"]) ==
                 ("synthetic", "quarter", "primary", 200, 0)}
        synthetic_by_gamma = defaultdict(list)
        for r in noise:
            synthetic_by_gamma[r["gamma"], r["seed"], r["epsilon_bp"], r["model"],
                               r["noise"], r["cap"]].append(r)
        secondary = []
        for key, group in synthetic_by_gamma.items():
            gamma, seed, eps, model, rate, cap = key
            if gamma != "2":
                continue
            zero = synthetic_by_gamma["0", *key[1:]]
            secondary.append(dict(suite="synthetic", seed=seed, epsilon_bp=eps, model=model,
                                  noise=rate, cap=cap,
                                  noise_by_interaction_a=np.mean([r["delta_a"] for r in group])
                                  - np.mean([r["delta_a"] for r in zero]),
                                  noise_by_interaction_d=np.mean([r["delta_d"] for r in group])
                                  - np.mean([r["delta_d"] for r in zero])))
        secondary_summary = summarize_rows(secondary, ("suite", "epsilon_bp", "model", "noise", "cap"),
                                           ("noise_by_interaction_a", "noise_by_interaction_d"))
        save_csv(out / "noise_interaction_summary.csv", secondary_summary)
        clean_strength = [dict(suite="synthetic", seed=seed, **{
            metric: clean[seed, "2"][metric] - clean[seed, "0"][metric]
            for metric in ("accuracy_gain", "expected_accuracy_gain", "a_relative_gain",
                           "a_common_gain", "a_tightening", "optimum_gain")
        }) for seed in sorted({key[0] for key in clean})]
        gain_metrics = [field for field in clean_strength[0] if field not in ("suite", "seed")]
        save_csv(out / "interaction_contrast.csv",
                 summarize_rows(clean_strength, ("suite",), gain_metrics))
        grid_metrics = ("optimum_gain", "accuracy_gain", "expected_accuracy_gain",
                        "a_common_gain", "a_relative_gain", "a_tightening")
        grid_pairs = defaultdict(dict)
        for row in contrasts:
            if row["noise"] == 0 and row["panel"] == "primary":
                key = row["suite"], row["seed"], row["gamma"], row["epsilon_bp"]
                grid_pairs[key][row["grid"]] = row
        grid_differences = []
        for (suite, seed, gamma, epsilon), grids in grid_pairs.items():
            for finer, coarser in (("quarter", "half"), ("eighth", "quarter")):
                if finer in grids and coarser in grids:
                    grid_differences.append(dict(
                        suite=suite, seed=seed, gamma=gamma, epsilon_bp=epsilon,
                        finer=finer, coarser=coarser, **{
                            metric: (grids[finer][metric] - grids[coarser][metric]
                                     if grids[finer][metric] is not None else None)
                            for metric in grid_metrics
                        }
                    ))
        save_csv(out / "grid_sensitivity.csv", summarize_rows(
            grid_differences, ("suite", "gamma", "epsilon_bp", "finer", "coarser"), grid_metrics
        ))
        bayes_rows = []
        for panel in ("primary", "secondary"):
            gammas = [2] if panel == "secondary" else cfg["clean_strengths"]
            for gamma in gammas:
                p = archive[f"evaluation_{panel}_p_{gamma}"]
                bayes_rows.append(dict(
                    panel=panel, gamma=gamma, n=len(p),
                    near_n=int((np.abs(p - .5) <= pilot["bayes_probability_margin"]).sum()),
                    expected_accuracy=float(np.maximum(p, 1 - p).mean()),
                ))
        save_csv(out / "bayes_panels.csv", bayes_rows)
        figures(out, summaries, noise_summary, coverage, exact, archive, pilot)


if __name__ == "__main__":
    main()
