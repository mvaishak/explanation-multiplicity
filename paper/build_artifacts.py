"""Build final-paper exhibits from the frozen Phase 2 outputs."""
import csv
import gzip
import json
from collections import Counter, defaultdict
from math import isclose, sqrt
from pathlib import Path
from shutil import copyfile
from statistics import mean, stdev

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.patheffects import withStroke
from scipy.special import expit, logit
from scipy.stats import t

PAPER = Path(__file__).resolve().parent
DATA = PAPER.parent / "results" / "multiplicity_phase2"
OUT = PAPER / "artifacts"


def summarize(values, *, synthetic):
    n = len(values)
    assert n == 20
    center, sd = mean(values), stdev(values)
    if synthetic:
        half = t.ppf(.975, n - 1) * sd / sqrt(n)
        lo, hi = center - half, center + half
    else:
        lo, hi = min(values), max(values)
    return {"mean": float(center), "lo": float(lo), "hi": float(hi), "sd": float(sd),
            "positive": sum(v > 0 for v in values), "n": n}


def synth_row(cells):
    linear = cells["linear", "relative"]
    relative = cells["product", "relative"]
    common = cells["product", "common"]
    n, n_train = int(linear["n_test"]), int(linear["n_train"])
    a_l, a_r, a_c = [int(row["a"]) for row in (linear, relative, common)]
    d_l, d_r, d_c = [int(row["d"]) for row in (linear, relative, common)]
    assert common["ref"] == relative["ref"]
    assert int(relative["cap_errors"]) <= int(common["cap_errors"])
    assert a_c >= max(a_l, a_r)
    assert a_c - a_l == (a_c - a_r) + (a_r - a_l)
    result = dict(
        accuracy=(int(linear["test_error"]) - int(relative["test_error"])) / n,
        accuracy_linear=1 - int(linear["test_error"]) / n,
        accuracy_product=1 - int(relative["test_error"]) / n,
        gain=(a_c - a_l) / n, tightening=(a_c - a_r) / n, relative=(a_r - a_l) / n,
        linear=a_l / n, product_relative=a_r / n, product_common=a_c / n,
        optimum_gain=(int(linear["optimum"]) - int(relative["optimum"])) / n_train,
        d_relative=(d_r - d_l) / n, d_common=(d_c - d_l) / n,
        d_shared=(int(common["shared_d"]) - d_l) / n,
        linear_patterns=int(linear["patterns"]), relative_patterns=int(relative["patterns"]),
        common_patterns=int(common["patterns"]),
        kept=int(relative["eligible"]) / int(common["eligible"]),
        linear_kept=int(relative["linear_retained"]) / int(linear["eligible"]),
    )
    if linear["low_n"]:
        low_n = int(linear["low_n"])
        low_l, low_r, low_c = [int(row["low_a"]) for row in (linear, relative, common)]
        result.update(expected_accuracy=float(relative["expected_accuracy"]) -
                      float(linear["expected_accuracy"]),
                      low_linear=low_l / low_n, low_relative=low_r / low_n, low_common=low_c / low_n,
                      far_linear=(a_l - low_l) / (n - low_n),
                      far_relative=(a_r - low_r) / (n - low_n),
                      far_common=(a_c - low_c) / (n - low_n),
                      far_share=(1 - (low_c - low_r) / (a_c - a_r) if a_c != a_r else None),
                      low_n=low_n)
    return result


def exact_statistics():
    with (DATA / "exact.csv").open() as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 9856
    grouped = defaultdict(dict)
    for row in rows:
        if row["cohort"] == "new":
            key = tuple(row[k] for k in ("suite", "grid", "panel", "gamma", "epsilon_bp",
                                         "noise", "mask", "seed"))
            grouped[key][row["model"], row["cap"]] = row
    clean = defaultdict(list)
    noise_groups = defaultdict(list)
    base = {}
    for (suite, grid, panel, gamma, eps, noise, mask, seed), cells in grouped.items():
        if float(noise) == 0:
            clean[suite, grid, panel, gamma, eps].append(synth_row(cells))
            base[grid, panel, gamma, eps, seed] = cells
    for (suite, grid, panel, gamma, eps, noise, mask, seed), cells in grouped.items():
        if suite != "synthetic" or float(noise) != .30 or eps != "200":
            continue
        for model in ("linear", "product"):
            ref = base[grid, panel, gamma, eps, seed][model, "relative"]
            n = int(ref["n_test"])
            for cap in ("relative", "scaled"):
                cell = cells[model, cap]
                noise_groups[gamma, model, cap, seed].append((int(cell["a"]) - int(ref["a"])) / n)
    noise_stats = defaultdict(list)
    for (gamma, model, cap, seed), values in noise_groups.items():
        assert len(values) == 2
        noise_stats[gamma, model, cap].append(mean(values))
    summaries = {}
    for key, results in clean.items():
        summaries["/".join(key)] = {
            field: (summarize(values, synthetic=key[0] == "synthetic") if len(values) == 20
                    else {"mean": mean(values), "n": len(values)})
            for field in results[0] if (values := [r[field] for r in results if r[field] is not None])
        }
    return (rows, summaries, {"/".join(k): summarize(v, synthetic=True)
                              for k, v in noise_stats.items()})


def credit_search(rows):
    cells = {row["cell"]: row for row in rows}
    data = defaultdict(list)
    full = 0
    with gzip.open(DATA / "sampling.csv.gz", "rt") as file:
        for row in csv.DictReader(file):
            linear = cells[row["linear_cell"]]
            product = cells[row["product_cell"]]
            la, pa = int(row["linear_a"]), int(row["product_a"])
            lm, pm = int(linear["a"]), int(product["a"])
            for key in ("a", "d", "eligible"):
                assert int(row[f"linear_{key}"]) <= int(linear[key])
                assert int(row[f"product_{key}"]) <= int(product[key])
                if row["budget_type"] == "fraction" and row["budget"] == "1.0":
                    assert int(row[f"linear_{key}"]) == int(linear[key])
                    assert int(row[f"product_{key}"]) == int(product[key])
            if row["budget_type"] == "fraction" and row["budget"] == "1.0":
                full += 1
            if [row[k] for k in ("suite", "grid", "epsilon_bp", "cap")] != [
                "credit", "quarter", "200", "relative",
            ]:
                continue
            assert pm > lm
            data[row["budget_type"], float(row["budget"])].append((
                int(row["seed"]), int(row["trial"]), la, pa, lm, pm,
                int(row["linear_proposals"]), int(row["product_proposals"]),
                int(row["linear_eligible"]), int(row["product_eligible"]),
                int(linear["eligible"]), int(product["eligible"]),
            ))
    assert full == 25600
    result = {}
    for (kind, budget), items in sorted(data.items()):
        n = len(items)
        assert n == len({x[:2] for x in items}) == 800
        coverage = (items[0][6] / 4033, items[0][7] / 76255)
        result[f"{kind}/{budget:g}"] = dict(
            proposal_linear=items[0][6], proposal_product=items[0][7],
            coverage_linear=coverage[0], coverage_product=coverage[1],
            linear=mean(x[2] for x in items) / 60,
            product=mean(x[3] for x in items) / 60,
            exact_linear=mean(x[4] for x in items) / 60,
            exact_product=mean(x[5] for x in items) / 60,
            recall_linear=mean(x[8] / x[10] for x in items),
            recall_product=mean(x[9] / x[11] for x in items),
            eligible_linear=mean(x[8] for x in items), eligible_product=mean(x[9] for x in items),
            exact_eligible_linear=mean(x[10] for x in items),
            exact_eligible_product=mean(x[11] for x in items),
            reverse=sum(x[3] < x[2] for x in items),
            missed=sum(x[3] == x[2] for x in items), n=n,
        )
    assert [result[f"count/{b}"]["reverse"] for b in (100, 400, 1600)] == [453, 579, 702]
    return result


def pp(value):
    return f"{100 * value:.2f}"


def stats_text(entry):
    return f'{pp(entry["mean"])} [{pp(entry["lo"])}, {pp(entry["hi"])}]'


def write_tables(stats, noise, search):
    primary = stats["synthetic/quarter/primary/2/200"]
    credit = stats["credit/quarter/primary//200"]
    synthetic_entries = [
        ("Clean accuracy gain", primary["accuracy"]),
        ("Ambiguity gain, common cap", primary["gain"]),
        ("Ambiguity removed by tightening", primary["tightening"]),
        ("Ambiguity gain, relative caps", primary["relative"]),
    ]
    credit_entries = [
        ("Ambiguity gain, either cap", credit["relative"]),
        ("Discrepancy gain, either cap", credit["d_relative"]),
    ]
    end = " " + chr(92) * 2 + "\n"

    def table(name, rows):
        (OUT / name).write_text("".join(rows) + r"\bottomrule" + "\n")

    main_rows = [r"\textbf{Synthetic} & & \textbf{Paired 95\% \(t\) CI}" + end]
    main_rows.extend(f" & {label} & {stats_text(value)}{end}"
                     for label, value in synthetic_entries)
    main_rows.append(r"\addlinespace" + "\n")
    main_rows.append(r"\textbf{Credit} & & \textbf{Observed split range}" + end)
    main_rows.extend(f" & {label} & {stats_text(value)}{end}"
                     for label, value in credit_entries)
    table("main_table.tex", main_rows)
    grids = [("Half-step", "half/primary"), ("Quarter-step", "quarter/primary"),
             ("Eighth-step", "eighth/primary"), ("Quarter-step, second panel", "quarter/secondary")]
    table("grid_table.tex", (
        " & ".join([label] + [stats_text(stats[f"synthetic/{scenario}/2/200"][m])
                              for m in ("accuracy", "gain", "tightening", "relative")]) + end
        for label, scenario in grids
    ))
    table("noise_table.tex", (
        " & ".join([f"$\\gamma={gamma}$, {model}"] +
                   [stats_text(noise[f"{gamma}/{model}/{cap}"]) for cap in ("relative", "scaled")]) + end
        for gamma in (0, 2) for model in ("linear", "product")
    ))
    table("search_table.tex", (
        " & ".join((key.replace("count/", "").replace("fraction/", "Fraction "), 
                    f'{r["proposal_linear"]:,} / {r["proposal_product"]:,}',
                    f'{r["linear"]:.2f} / {r["product"]:.2f}',
                    f'{r["reverse"]}/{r["n"]}', f'{r["missed"]}/{r["n"]}')) + end
        for key, r in sorted(search.items(), key=lambda kv: (kv[0].split("/")[0], float(kv[0].split("/")[1])))
    ))


def spatial_figure(rows):
    phase2 = json.loads((PAPER.parent / "multiplicity_pilot/phase2_config.json").read_text())
    pilot = json.loads((PAPER.parent / phase2["pilot_config"]).read_text())
    signal1, signal2 = pilot["linear_signal"]
    gamma = 2
    margin = pilot["bayes_probability_margin"]
    bins = np.linspace(-2.8, 2.8, 29)
    points = np.linspace(bins[0], bins[-1], 160)
    xx, yy = np.meshgrid(points, points)

    missing_color = "#DEDEDE"
    boundary_color = "#50E0EC"
    boundary_stroke = [withStroke(linewidth=2.2, foreground="#15566A")]
    margin_stroke = [withStroke(linewidth=1.6, foreground="#15566A")]
    fig, axes = plt.subplots(1, 3, figsize=(7.25, 2.95), layout="constrained",
                             sharex=True, sharey=True)
    cmap = matplotlib.colormaps["magma"].with_extremes(bad=missing_color)
    with np.load(DATA / "exact_arrays.npz", allow_pickle=False) as archive:
        x1, x2 = archive["evaluation_primary_x"].T
        archived_p = archive[f"evaluation_primary_p_{gamma}"]
        scores = signal1 * x1 + signal2 * x2 + gamma * x1 * x2
        # Recover the known intercept from the archived probabilities at moderate scores.
        interior = np.abs(archived_p - .5) <= margin
        intercept = np.median(logit(archived_p[interior]) - scores[interior])
        np.testing.assert_allclose(expit(intercept + scores), archived_p, rtol=0, atol=1e-12)
        probabilities = expit(intercept + signal1 * xx + signal2 * yy + gamma * xx * yy)
        counts, *_ = np.histogram2d(x1, x2, bins=[bins, bins])

        for ax, model, cap, label in zip(
            axes, ("linear", "product", "product"), ("relative", "relative", "common"),
            ("Linear", "Product, relative cap", "Product, common cap"),
        ):
            cells = [r for r in rows if
                     (r["suite"], r["cohort"], r["grid"], r["gamma"], r["panel"],
                      r["epsilon_bp"], float(r["noise"]), r["model"], r["cap"]) ==
                     ("synthetic", "new", "quarter", str(gamma), "primary", "200", 0, model, cap)]
            assert len(cells) == len({r["seed"] for r in cells}) == 20
            masks = np.array([np.unpackbits(archive[f'{r["cell"]}_mask'], count=len(x1))
                              for r in cells])
            np.testing.assert_array_equal(masks.sum(axis=1), [int(r["a"]) for r in cells])
            weights, *_ = np.histogram2d(x1, x2, bins=[bins, bins], weights=masks.mean(axis=0))
            cell_mean = np.divide(weights, counts, out=np.full_like(weights, np.nan), where=counts >= 3)
            heatmap = ax.pcolormesh(bins, bins, 100 * cell_mean.T, vmin=0, vmax=100, cmap=cmap)
            band = ax.contour(xx, yy, probabilities, levels=[.5 - margin, .5 + margin],
                              colors=[boundary_color], linestyles="--", linewidths=.9)
            bayes = ax.contour(xx, yy, probabilities, levels=[.5],
                               colors=[boundary_color], linewidths=1.35)
            band.set_path_effects(margin_stroke)
            bayes.set_path_effects(boundary_stroke)
            ax.set(title=label, xlabel="Feature 1", aspect="equal")
    axes[0].set_ylabel("Feature 2")
    fig.colorbar(heatmap, ax=axes, label="Ambiguity frequency (%)", ticks=[0, 25, 50, 75, 100],
                 shrink=.83, pad=.02)
    fig.legend(handles=[
        Line2D([], [], color=boundary_color, linewidth=1.35, path_effects=boundary_stroke,
               label="Bayes boundary ($p=0.5$)"),
        Line2D([], [], color=boundary_color, linestyle="--", linewidth=.9, path_effects=margin_stroke,
               label=r"Low-margin edges ($p=0.4,\,0.6$)"),
        Patch(facecolor=missing_color, label="Fewer than 3 inputs"),
    ], frameon=False, loc="outside lower center", ncols=3, fontsize=9)
    fig.savefig(OUT / "disagreement_regions.png", dpi=300)
    plt.close(fig)


def figures(rows, stats, search):
    colors = ("#1D6095", "#B23A28", "#137956")
    eps = [0, 1, 2, 4]
    with plt.rc_context({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42, "savefig.transparent": False}):
        fig, ax = plt.subplots(figsize=(4.65, 3.0), layout="constrained")
        for key, label, marker, color in zip(
            ("linear", "product_common", "product_relative"),
            ("Linear", "Product, common cap", "Product, relative cap"), ("o", "s", "^"), colors,
        ):
            y = [stats[f"synthetic/quarter/primary/2/{100 * e}"][key]["mean"] * 100 for e in eps]
            ax.plot(eps, y, color=color, marker=marker, label=label)
        ax.set(xlabel="Excess training-error tolerance (pp)", ylabel="Mean ambiguity (%)", ylim=(0, 100))
        ax.set_xticks(eps)
        ax.legend(frameon=False)
        fig.savefig(OUT / "cap_policy.pdf")
        plt.close(fig)

        budgets = [20, 100, 400, 1600]
        points = [search[f"count/{b}"] for b in budgets]
        fig, (ax, rank) = plt.subplots(1, 2, figsize=(7.1, 3.15), layout="constrained")
        for name, color, marker in zip(("linear", "product"), colors, ("o", "s")):
            ax.plot(budgets, [r[name] for r in points], color=color, marker=marker,
                    label=f"{name.capitalize()}, sampled")
            ax.axhline(points[0][f"exact_{name}"], color=color, ls="--",
                       label=f"{name.capitalize()}, exact")
        rank.plot(budgets, [100 * r["reverse"] / r["n"] for r in points], color="#582B68", marker="D",
                  label="Strict reversal")
        rank.plot(budgets, [100 * r["missed"] / r["n"] for r in points], color="#53565A", marker="v",
                  label="Sampled tie")
        for panel in (ax, rank):
            panel.set(xscale="log", xlabel="Additional proposals per class", ylim=(0, None))
            panel.set_xticks(budgets, [f"{b:,}" for b in budgets])
        ax.set(ylabel="Mean ambiguity (%)")
        rank.set(ylabel="Share of paired searches (%)", ylim=(0, 100))
        ax.legend(frameon=False, fontsize=8, ncols=2, loc="upper left", bbox_to_anchor=(0, 1.24))
        rank.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0, 1.16))
        coverage = search["count/400"]
        fig.supxlabel(
            f'Coverage at 400 proposals per class   '
            f'Linear {pp(coverage["coverage_linear"])}%   ·   Product {pp(coverage["coverage_product"])}%',
            fontsize=9,
        )
        fig.savefig(OUT / "sampling_reliability.pdf")
        plt.close(fig)
        spatial_figure(rows)
    copyfile(DATA / "interaction_and_noise.png", OUT / "interaction_and_noise.png")


def main():
    OUT.mkdir(exist_ok=True)
    rows, stats, noise = exact_statistics()
    search = credit_search(rows)
    primary = stats["synthetic/quarter/primary/2/200"]
    expected = dict(accuracy=(3.12, 2.59, 3.65), gain=(42.31, 39.59, 45.03),
                    tightening=(31.30, 26.02, 36.58), relative=(11.01, 5.06, 16.96))
    for metric, target in expected.items():
        assert tuple(round(100 * primary[metric][field], 2) for field in ("mean", "lo", "hi")) == target
    assert all(stats[f"credit/{grid}/primary//200"]["relative"]["positive"] == 20
               and stats[f"credit/{grid}/primary//200"]["accuracy"]["sd"] == 0
               and stats[f"credit/{grid}/primary//200"]["accuracy"]["mean"] == 0
               and stats[f"credit/{grid}/primary//200"]["optimum_gain"]["positive"] == 0
               for grid in ("half", "quarter"))
    (OUT / "verified_values.json").write_text(
        json.dumps({"clean": stats, "noise": noise, "credit_search": search}, indent=2) + "\n")
    write_tables(stats, noise, search)
    figures(rows, stats, search)
    print("Verified primary paired intervals, Credit contrasts, sampling reversals and full coverage.")
    print(f"Generated paper exhibits in {OUT}")


if __name__ == "__main__":
    main()
