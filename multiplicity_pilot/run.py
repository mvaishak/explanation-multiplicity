"""Run the frozen pilot in a new output directory."""

import argparse
import csv
import gzip
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import platform
from time import perf_counter
from urllib.request import urlopen
from zipfile import ZipFile

import numpy as np
import scipy
import xlrd

from .core import (
    audit, calibrated_intercept, corrupt, error_counts, interval, membership, probabilities,
    reference, score_grid, score_predictions, stratified_split, synthetic_draw, tree_grid,
    tree_predictions, unique_patterns,
)
from .verify import brute_force_toy

CONFIG = Path(__file__).with_name("config.json")
LINEAR = "Linear"
EXPANDED = "Linear + product"
TREE = "Depth-2 tree"
MODELS = (LINEAR, EXPANDED, TREE)


def save_json(path, payload):
    path.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n")


def save_csv(path, rows):
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def save_memberships(path, payload):
    path.write_bytes(gzip.compress(json.dumps(payload, separators=(",", ":")).encode(), mtime=0))


def verify_subset(sample, exact):
    if (np.any(sample.mask & ~exact.mask)
            or sample.ambiguity > exact.ambiguity or sample.discrepancy > exact.discrepancy):
        raise AssertionError("Sample exceeds the complete audit under a fixed cap and reference")


def toy_phase(out, config):
    predictions = np.asarray(list(product((False, True), repeat=4)))
    reports = {}
    for n, cap, expected in [(3, 0, (.25, .25)), (4, 1, (1., .25))]:
        errors = error_counts(predictions[:, :n], np.zeros(n, dtype=bool))
        ids = membership(errors, n, cap, 0)
        measured = audit(predictions, 0, ids, complete=True)
        primary = {
            "best_training_errors": int(errors.min()), "training_errors": errors.tolist(),
            "ids": ids.tolist(), "mask": measured.mask.tolist(),
            "pairwise_error_counts": np.count_nonzero(
                predictions[ids, None] != predictions[ids], axis=2
            ).tolist(),
            "ambiguity": measured.ambiguity, "discrepancy": measured.discrepancy,
        }
        assert primary == brute_force_toy(n, cap)
        assert (measured.ambiguity, measured.discrepancy) == expected
        reports[f"train_{n}_cap_{cap}"] = primary
    save_json(out / "toy_exact.json", reports)

    full_ids = np.asarray(reports["train_4_cap_1"]["ids"])
    exact = audit(predictions, 0, full_ids, complete=True)
    errors = error_counts(predictions, np.zeros(4, dtype=bool))
    distances = np.count_nonzero(predictions[:, None] != predictions, axis=2)
    rng = np.random.default_rng(config["evaluation_seed"])
    rows = []
    for trial in range(config["sampling_replicates"]):
        random_order = rng.permutation(np.arange(1, 16)).tolist()
        diverse_order = [0]
        remaining = random_order.copy()
        while remaining:
            farthest = np.argmax(distances[np.ix_(remaining, diverse_order)].min(axis=1))
            diverse_order.append(remaining.pop(farthest))
        for method, order in [("uniform", [0] + random_order), ("farthest-first", diverse_order)]:
            for budget in config["toy_budgets"]:
                ids = np.asarray(order[:budget])
                sampled = audit(predictions, 0, ids[errors[ids] <= 1], complete=budget == 16)
                verify_subset(sampled, exact)
                rows.append(dict(trial=trial, method=method, budget=budget,
                                 eligible=int((errors[ids] <= 1).sum()), status=sampled.status,
                                 ambiguity=sampled.ambiguity, discrepancy=sampled.discrepancy,
                                 ambiguity_gap=exact.ambiguity - sampled.ambiguity,
                                 discrepancy_gap=exact.discrepancy - sampled.discrepancy))
    save_csv(out / "toy_sampling.csv", rows)


def metrics(train, validation, test, ref, ids, y_train, y_validation, y_test,
            base, eps, *, low_margin=None):
    result = audit(test, ref, ids, complete=True)
    train_result = audit(train, ref, ids, complete=True)
    row = {
        "status": result.status,
        "cap": base / len(y_train) + eps / 10_000,
        "cap_base_errors": base,
        "effective_epsilon_bp": eps,
        "ref_id": ref,
        "ref_train_error": float((train[ref] != y_train).mean()),
        "ref_validation_accuracy": float((validation[ref] == y_validation).mean()),
        "accuracy": float((test[ref] == y_test).mean()),
        "class_size": len(train),
        "eligible_count": len(ids),
        "distinct_patterns": unique_patterns(np.column_stack((train[ids], validation[ids], test[ids]))),
        "train_ambiguity": train_result.ambiguity,
        "train_discrepancy": train_result.discrepancy,
        "ambiguity": result.ambiguity,
        "discrepancy": result.discrepancy,
    }
    if low_margin is not None:
        row["low_margin_ambiguity"] = float(result.mask[low_margin].mean())
        row["high_margin_ambiguity"] = float(result.mask[~low_margin].mean())
    return row


def risk_inputs(predictors, xs):
    return {name: tuple(predict(x) for x in xs) for name, predict in predictors.items()}


def get_references(predictions, observed, y_validation):
    errors = {name: error_counts(p[0], observed) for name, p in predictions.items()}
    refs = {name: reference(counts, predictions[name][1], y_validation)
            for name, counts in errors.items()}
    return errors, refs


def model_caps(name, errors, refs, linear_in_expanded, epsilon, noise_bp=None):
    own = int(errors[name][refs[name]])
    yield "relative", own, epsilon, refs[name]
    if name != TREE:
        common = int(errors[LINEAR][refs[LINEAR]])
        yield "common", common, epsilon, refs[name]
    if name == EXPANDED:
        yield "common_shared_ref", common, epsilon, linear_in_expanded[refs[LINEAR]]
    if noise_bp is not None:
        corrected = epsilon * (10_000 - 2 * noise_bp) // 10_000
        yield "noise_scaled", own, corrected, refs[name]


def synthetic_phase(out, cfg, predictors, linear_in_expanded):
    x_test, test_u, _ = synthetic_draw(cfg["evaluation_seed"], cfg["n_test"], cfg["rho"])
    test_predictions = {name: predict(x_test) for name, predict in predictors.items()}
    strengths = cfg["interaction_strengths"]
    signal = cfg["linear_signal"]
    intercepts = {g: calibrated_intercept(g, cfg["rho"], cfg["prevalence"], signal)
                  for g in strengths}
    test_probs = {g: probabilities(x_test, g, intercepts[g], signal) for g in strengths}
    test_labels = {g: test_u < test_probs[g] for g in strengths}
    rows, masks, records, reference_predictions = [], [], {}, {}
    membership_log = {}
    instability = []
    axis = np.linspace(-3, 3, cfg["spatial_points_per_axis"])
    xx, yy = np.meshgrid(axis, axis)
    xy = np.column_stack((xx.ravel(), yy.ravel()))
    spatial = {"axis": axis, "bayes_probability": probabilities(
        xy, strengths[-1], intercepts[strengths[-1]], signal
    ).reshape(xx.shape)}

    for seed in cfg["synthetic_seeds"]:
        x_train, train_u, primary_flip = synthetic_draw(seed, cfg["n_train"], cfg["rho"])
        x_val, val_u, _ = synthetic_draw(seed, cfg["n_validation"], cfg["rho"], stream=1)
        other_flips = [synthetic_draw(seed, len(x_train), cfg["rho"], stream=2 + i)[2]
                       for i in range(cfg["noise_mask_replicates"] - 1)]
        predictions = risk_inputs(predictors, (x_train, x_val))
        for gamma in strengths:
            clean = train_u < probabilities(x_train, gamma, intercepts[gamma], signal)
            y_val = val_u < probabilities(x_val, gamma, intercepts[gamma], signal)
            y_test = test_labels[gamma]
            low = np.abs(test_probs[gamma] - .5) <= cfg["bayes_probability_margin"]
            for rate in cfg["noise_rates"]:
                observed = corrupt(clean, primary_flip, rate)
                errors, refs = get_references(predictions, observed, y_val)
                alt_refs = [get_references(predictions, corrupt(clean, flip, rate), y_val)[1]
                            for flip in other_flips]
                for name in MODELS:
                    train, validation = predictions[name]
                    test = test_predictions[name]
                    key = (seed, gamma, rate, name)
                    reference_predictions[key] = test[refs[name]]
                    for i, alt in enumerate(alt_refs, start=2):
                        instability.append(dict(seed_a=seed, seed_b=seed, gamma=gamma, noise=rate,
                                                model=name, source="noise_mask", mask_b=i,
                                                disagreement=float((test[refs[name]] != test[alt[name]]).mean())))
                    for epsilon in cfg["epsilon_basis_points"]:
                        for kind, base, effective, ref in model_caps(
                            name, errors, refs, linear_in_expanded, epsilon, round(rate * 10_000)
                        ):
                            ids = membership(errors[name], len(clean), base, effective)
                            row_key = (*key, epsilon, kind)
                            membership_log["|".join(map(str, row_key))] = ids.tolist()
                            if rate == 0:
                                records[row_key] = ids
                            baseline = records[(seed, gamma, 0, name, epsilon, kind)]
                            jaccard = np.intersect1d(ids, baseline).size / np.union1d(ids, baseline).size
                            stats = metrics(train, validation, test, ref, ids, observed, y_val, y_test,
                                            base, effective, low_margin=low)
                            rows.append(dict(seed=seed, gamma=gamma, noise=rate, model=name,
                                             epsilon_bp=epsilon, cap_type=kind,
                                             actual_noise=float((clean != observed).mean()),
                                             clean_train_prevalence=float(clean.mean()),
                                             observed_train_prevalence=float(observed.mean()),
                                             test_prevalence=float(y_test.mean()),
                                             eligibility_jaccard=float(jaccard), **stats))
                            if (seed == cfg["synthetic_seeds"][0] and gamma == strengths[-1]
                                    and rate == 0 and epsilon == cfg["main_epsilon_basis_points"]
                                    and kind in ("relative", "common")):
                                mask = audit(predictors[name](xy), ref, ids, complete=True).mask
                                spatial[f"{name}|{kind}"] = mask.reshape(xx.shape)
                masks.append(dict(seed=seed, gamma=gamma, noise=rate,
                                  flipped=np.flatnonzero(clean != observed).tolist()))
    for gamma, rate, name in product(strengths, cfg["noise_rates"], MODELS):
        for a, b in combinations(cfg["synthetic_seeds"], 2):
            first = reference_predictions[(a, gamma, rate, name)]
            second = reference_predictions[(b, gamma, rate, name)]
            instability.append(dict(seed_a=a, seed_b=b, gamma=gamma, noise=rate, model=name,
                                    source="training_draw", mask_b=1,
                                    disagreement=float((first != second).mean())))
    save_csv(out / "synthetic_cells.csv", rows)
    save_csv(out / "reference_instability.csv", instability)
    save_memberships(out / "synthetic_memberships.json.gz", membership_log)
    save_json(out / "synthetic_generator.json", {
        "intercepts": intercepts, "flip_ids_first_mask": masks,
        "bayes_expected_accuracy": {
            gamma: float(np.maximum(p, 1 - p).mean()) for gamma, p in test_probs.items()
        },
        "low_margin_test_rows": {gamma: int((np.abs(p - .5) <= cfg["bayes_probability_margin"]).sum())
                                 for gamma, p in test_probs.items()},
    })
    np.savez_compressed(out / "spatial.npz", **spatial)
    summarize_synthetic(out, rows, cfg)
    return rows, spatial


def summarize_synthetic(out, rows, cfg):
    by_seed = {(r["seed"], r["gamma"], r["noise"], r["model"], r["epsilon_bp"], r["cap_type"]): r
               for r in rows}
    conditions = sorted({key[1:] for key in by_seed})
    fields = ("ambiguity", "discrepancy", "accuracy", "ref_train_error", "eligible_count",
              "distinct_patterns", "low_margin_ambiguity", "high_margin_ambiguity",
              "eligibility_jaccard", "train_ambiguity", "train_discrepancy")
    cell_summary, contrasts, paired = [], [], []
    for gamma, noise, model, eps, cap in conditions:
        for metric in fields:
            values = [by_seed[(s, gamma, noise, model, eps, cap)][metric] for s in cfg["synthetic_seeds"]]
            cell_summary.append(dict(gamma=gamma, noise=noise, model=model, epsilon_bp=eps,
                                     cap_type=cap, metric=metric, **interval(values)))

    def add(label, eps, terms, **metadata):
        for metric in fields:
            values = [sum(sign * by_seed[(seed, *key[:3], eps, key[3])][metric]
                          for sign, key in terms) for seed in cfg["synthetic_seeds"]]
            tags = dict(contrast=label, epsilon_bp=eps, metric=metric, **metadata)
            contrasts.append(dict(**tags, **interval(values)))
            paired.extend(dict(**tags, seed=seed, difference=value)
                          for seed, value in zip(cfg["synthetic_seeds"], values))

    for eps in cfg["epsilon_basis_points"]:
        for gamma, model, cap, noise in product(
            cfg["interaction_strengths"], MODELS, ("relative", "noise_scaled"), cfg["noise_rates"][1:]
        ):
            add("noise minus zero", eps, [(1, (gamma, noise, model, cap)),
                                         (-1, (gamma, 0, model, cap))],
                gamma=gamma, noise=noise, model=model, cap_type=cap)
        for gamma, noise, cap in product(cfg["interaction_strengths"], cfg["noise_rates"],
                                          ("relative", "common", "common_shared_ref")):
            baseline_cap = "relative" if cap == "relative" else "common"
            add("expanded minus linear", eps, [(1, (gamma, noise, EXPANDED, cap)),
                                               (-1, (gamma, noise, LINEAR, baseline_cap))],
                gamma=gamma, noise=noise, model=EXPANDED, cap_type=cap)
        for model, noise in product(MODELS, cfg["noise_rates"]):
            for gamma in cfg["interaction_strengths"][1:]:
                add("interaction minus zero", eps, [(1, (gamma, noise, model, "relative")),
                                                    (-1, (0, noise, model, "relative"))],
                    gamma=gamma, noise=noise, model=model, cap_type="relative")
        add("interaction x representation", eps, [
            (1, (2, 0, EXPANDED, "relative")), (-1, (2, 0, LINEAR, "relative")),
            (-1, (0, 0, EXPANDED, "relative")), (1, (0, 0, LINEAR, "relative")),
        ], gamma=2, noise=0, model=EXPANDED, cap_type="relative")
        for model in MODELS:
            add("noise x interaction", eps, [
                (1, (2, .30, model, "relative")), (-1, (2, 0, model, "relative")),
                (-1, (0, .30, model, "relative")), (1, (0, 0, model, "relative")),
            ], gamma=2, noise=.30, model=model, cap_type="relative")
    save_csv(out / "synthetic_summary.csv", cell_summary)
    save_csv(out / "synthetic_contrasts.csv", contrasts)
    save_csv(out / "synthetic_paired_differences.csv", paired)


def load_credit(path, url):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(url, timeout=60) as response:
            payload = response.read()
        path.write_bytes(payload)
    payload = path.read_bytes()
    with ZipFile(path) as archive:
        name, = archive.namelist()
        sheet = xlrd.open_workbook(file_contents=archive.read(name)).sheet_by_index(0)
        headers = sheet.row_values(1)
        id_col, pay, limit, label = [headers.index(col) for col in (
            "ID", "PAY_0", "LIMIT_BAL", "default payment next month"
        )]
        columns = [sheet.col_values(i, start_rowx=2) for i in (id_col, pay, limit, label)]
    ids, status, credit, raw_y = np.asarray(columns)
    assert len(ids) == len(set(ids)) == 30_000
    assert set(raw_y) == {0, 1}
    return ids.astype(int), np.column_stack((status, np.log1p(credit))), raw_y.astype(bool), sha256(payload).hexdigest()


def bootstrap_vectors(predictions, ref, ids, labels):
    diffs = np.unique(predictions[ids] != predictions[ref], axis=0)
    return np.vstack((diffs.any(axis=0), predictions[ref] == labels, diffs))


def bootstrap_stats(vectors, weights):
    counts = vectors.astype(np.float32) @ weights
    return np.vstack((counts[:2], counts[2:].max(axis=0))) / weights.shape[0]


def real_phase(out, cfg, predictors, linear_in_expanded, data_path):
    ids, x, y, data_hash = load_credit(data_path, cfg["real_url"])
    split = stratified_split(y, cfg["real_seed"])
    train_idx, val_idx, test_idx = split
    y_train, y_val, y_test = (y[s] for s in split)
    center, scale = x[train_idx].mean(axis=0), x[train_idx].std(axis=0)
    predictions = risk_inputs(predictors, tuple((x[s] - center) / scale for s in split))
    errors, refs = get_references(predictions, y_train, y_val)
    save_json(out / "real_split.json", {
        "source_sha256": data_hash, "train_ids": ids[train_idx].tolist(),
        "validation_ids": ids[val_idx].tolist(), "test_ids": ids[test_idx].tolist(),
        "center": center.tolist(), "scale": scale.tolist(),
        "prevalence": [float(y[s].mean()) for s in split],
        "majority_test_accuracy": float((y_test == (y_train.mean() >= .5)).mean()),
    })
    sample_rng = np.random.default_rng(cfg["real_seed"] + 1)
    boot_rng = np.random.default_rng(cfg["real_seed"] + 2)
    n = len(y_test)
    weights = boot_rng.multinomial(n, np.full(n, 1/n), size=cfg["real_bootstrap_draws"]).T.astype(np.float32)
    rows, sample_rows, bounds, memberships = [], [], [], {}
    boot_draws = {}

    def store_intervals(model, eps, status, cap_type, test, ref, eligible, trial=None):
        vectors = bootstrap_vectors(test, ref, eligible, y_test)
        values = bootstrap_stats(vectors, weights)
        for metric, draws, point in zip(("ambiguity", "accuracy", "discrepancy"), values,
                                        (vectors[0].mean(), vectors[1].mean(), vectors[2:].mean(axis=1).max())):
            lo, hi = np.quantile(draws, [.025, .975])
            bounds.append(dict(model=model, epsilon_bp=eps, status=status, cap_type=cap_type,
                               trial=trial, metric=metric, point=float(point), lo=float(lo), hi=float(hi)))
            boot_draws[(model, eps, status, cap_type, metric)] = draws

    for name, (train, validation, test) in predictions.items():
        candidates = np.delete(np.arange(len(train)), refs[name])
        orders = [sample_rng.permutation(candidates) for _ in range(cfg["sampling_replicates"])]
        for eps in cfg["epsilon_basis_points"]:
            for kind, base, effective, ref in model_caps(name, errors, refs, linear_in_expanded, eps):
                eligible = membership(errors[name], len(y_train), base, effective)
                memberships[f"{name}|{eps}|{kind}"] = eligible.tolist()
                rows.append(dict(model=name, epsilon_bp=eps, cap_type=kind, **metrics(
                    train, validation, test, ref, eligible, y_train, y_val, y_test, base, effective
                )))
                store_intervals(name, eps, "exact", kind, test, ref, eligible)
                if kind != "relative":
                    continue
                exact = audit(test, ref, eligible, complete=True)
                for trial, order in enumerate(orders):
                    for budget in cfg["real_budgets"]:
                        sampled_ids = np.intersect1d(eligible, np.r_[ref, order[:budget]])
                        sampled = audit(test, ref, sampled_ids, complete=False)
                        verify_subset(sampled, exact)
                        sample_rows.append(dict(model=name, epsilon_bp=eps, trial=trial, budget=budget,
                                                status=sampled.status, eligible=len(sampled_ids),
                                                distinct_patterns=unique_patterns(np.column_stack(
                                                    (train[sampled_ids], validation[sampled_ids], test[sampled_ids])
                                                )),
                                                ambiguity=sampled.ambiguity, discrepancy=sampled.discrepancy,
                                                ambiguity_gap=exact.ambiguity - sampled.ambiguity,
                                                discrepancy_gap=exact.discrepancy - sampled.discrepancy))
                        if trial == 0 and budget == 100:
                            store_intervals(name, eps, "sampled", kind, test, ref, sampled_ids, trial=0)
    paired_bounds = []
    points = {(r["model"], r["epsilon_bp"], r["cap_type"]): r for r in rows}
    for eps, kind, metric in product(cfg["epsilon_basis_points"], ("relative", "common"),
                                     ("ambiguity", "discrepancy", "accuracy")):
        difference = (boot_draws[(EXPANDED, eps, "exact", kind, metric)]
                      - boot_draws[(LINEAR, eps, "exact", kind, metric)])
        lo, hi = np.quantile(difference, [.025, .975])
        paired_bounds.append(dict(epsilon_bp=eps, cap_type=kind, metric=metric, lo=float(lo), hi=float(hi),
                                  point=points[(EXPANDED, eps, kind)][metric]
                                  - points[(LINEAR, eps, kind)][metric]))
    save_csv(out / "real_cells.csv", rows)
    save_csv(out / "real_bootstrap.csv", bounds)
    save_csv(out / "real_paired_bootstrap.csv", paired_bounds)
    save_csv(out / "real_sampling.csv", sample_rows)
    save_memberships(out / "real_memberships.json.gz", memberships)
    return bounds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--data", type=Path, default=Path("data_cache/multiplicity/uci-credit.zip"))
    args = parser.parse_args()
    config = json.loads(CONFIG.read_text())
    args.out.mkdir(parents=True, exist_ok=True)
    if any(p.name != "protocol.sha256" for p in args.out.iterdir()):
        parser.error("Use a fresh output directory")
    save_json(args.out / "config.json", config)

    start = perf_counter()
    toy_phase(args.out, config)
    toy_seconds = perf_counter() - start

    start = perf_counter()
    linear, expanded = score_grid(config["score_weights_twice"])
    trees = tree_grid(config["tree_thresholds"])
    expanded_lookup = {tuple(row): i for i, row in enumerate(expanded)}
    mapping = [expanded_lookup[(*row, 0)] for row in linear]
    predictors = {LINEAR: lambda x: score_predictions(linear, x),
                  EXPANDED: lambda x: score_predictions(expanded, x),
                  TREE: lambda x: tree_predictions(trees, x)}
    np.savez_compressed(args.out / "model_grids.npz", linear=linear, expanded=expanded,
                        tree_rules=trees[0], tree_thresholds=trees[1], tree_leaves=trees[2])
    synthetic, spatial = synthetic_phase(args.out, config, predictors, mapping)
    synthetic_seconds = perf_counter() - start

    start = perf_counter()
    real = real_phase(args.out, config, {name: predictors[name] for name in (LINEAR, EXPANDED)},
                      mapping, args.data)
    real_seconds = perf_counter() - start

    start = perf_counter()
    from .figures import draw_figures
    draw_figures(args.out, config, synthetic, spatial, real)
    figures_seconds = perf_counter() - start
    save_json(args.out / "runtime.json", {
        "platform": platform.platform(), "python": platform.python_version(),
        "numpy": np.__version__, "scipy": scipy.__version__, "xlrd": xlrd.__version__,
        "toy_seconds": toy_seconds, "synthetic_seconds": synthetic_seconds,
        "real_seconds": real_seconds, "figures_seconds": figures_seconds,
    })
    print(f"Toy {toy_seconds:.2f}s · synthetic {synthetic_seconds:.2f}s · "
          f"real {real_seconds:.2f}s · figures {figures_seconds:.2f}s")


if __name__ == "__main__":
    main()
