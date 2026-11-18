"""Frozen Phase 2 runner. Binary predictions are packed in batches."""
import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path
from time import perf_counter
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np

from .core import (calibrated_intercept, corrupt, membership, probabilities,
                   score_grid, score_predictions, stratified_split, synthetic_draw)
from .run import load_credit, save_csv, save_json

CONFIG = Path("multiplicity_pilot/phase2_config.json")
CREDIT = Path("data_cache/multiplicity/uci-credit.zip")
MODELS = ("linear", "product")
POLICIES = ("relative", "common")


def packed_predictions(weights, x):
    packed = np.empty((len(weights), (len(x) + 7) // 8), dtype=np.uint8)
    for start in range(0, len(weights), 256):
        stop = start + 256
        packed[start:stop] = np.packbits(score_predictions(weights[start:stop], x), axis=1)
    return packed


def packed_errors(predictions, labels):
    return np.bitwise_count(predictions ^ np.packbits(labels)).sum(axis=-1, dtype=np.int32)


def packed_reference(errors, validation, labels):
    ties = np.flatnonzero(errors == errors.min())
    return int(ties[packed_errors(validation[ties], labels).argmin()])


def measure(predictions, ref, ids):
    union = np.zeros(predictions.shape[1], dtype=np.uint8)
    maximum = 0
    for start in range(0, len(ids), 1024):
        diff = predictions[ids[start:start + 1024]] ^ predictions[ref]
        union |= np.bitwise_or.reduce(diff, axis=0)
        maximum = max(maximum, int(np.bitwise_count(diff).sum(axis=1).max()))
    return int(np.bitwise_count(union).sum()), maximum, union


def sample_counts(predictions, ref, ids, ranks, budgets):
    ordered = ids[np.argsort(ranks[ids])]
    ordered_ranks = ranks[ordered]
    union = np.zeros(predictions.shape[1], dtype=np.uint8)
    maximum, visited = 0, 0
    output = {}
    for budget in sorted(set(budgets)):
        stop = np.searchsorted(ordered_ranks, budget, side="right")
        if stop > visited:
            diff = predictions[ordered[visited:stop]] ^ predictions[ref]
            union |= np.bitwise_or.reduce(diff, axis=0)
            maximum = max(maximum, int(np.bitwise_count(diff).sum(axis=1).max()))
            visited = stop
        output[budget] = (int(np.bitwise_count(union).sum()), maximum, int(visited))
    return output


def analyze_fit(context, matrices, labels, epsilons, low_margin, test_probs, linear_ids,
                rows, archive, clean_sets=None, clean_labels=None):
    y_train, y_val, y_test = labels
    n = len(y_train)
    train_errors = {name: packed_errors(matrices[name][0], y_train) for name in MODELS}
    refs = {name: packed_reference(train_errors[name], matrices[name][1], y_val)
            for name in MODELS}
    minimum = {name: int(train_errors[name][refs[name]]) for name in MODELS}
    fits = {}
    for name, ref in refs.items():
        train, val, test = matrices[name]
        test_ref = np.unpackbits(test[ref], count=len(y_test)).astype(bool)
        val_error = int(packed_errors(val[ref], y_val).item())
        test_error = int(np.count_nonzero(test_ref != y_test))
        expected_accuracy = (float(np.where(test_ref, test_probs, 1 - test_probs).mean())
                             if test_probs is not None else None)
        for eps in epsilons:
            policies = {"relative": (minimum[name], eps), "common": (minimum["linear"], eps)}
            if clean_labels is not None:
                noise_bp = round(context["noise"] * 10_000)
                policies["scaled"] = (minimum[name], eps * (10_000 - 2 * noise_bp) // 10_000)
            for kind, (base, effective) in policies.items():
                ids = membership(train_errors[name], n, base, effective)
                assert np.any(ids == ref)
                a, d, mask = measure(test, ref, ids)
                train_a, train_d, _ = measure(train, ref, ids)
                patterns = np.column_stack((train[ids], val[ids], test[ids]))
                # Comparing fixed-width byte strings deduplicates complete joint vectors.
                patterns = np.ascontiguousarray(patterns)
                distinct = int(np.unique(patterns.view(np.dtype((np.void, patterns.shape[1])))).size)
                shared = None
                linear_retained = None
                if name == "product" and kind in POLICIES:
                    linear_eligible = fits["linear", eps, "relative"][0]
                    linear_retained = np.intersect1d(linear_ids[linear_eligible], ids).size
                    if kind == "common":
                        _, shared, _ = measure(test, linear_ids[refs["linear"]], ids)
                low_a = None
                if low_margin is not None:
                    low_a = int(np.bitwise_count(mask & low_margin).sum())
                key = (name, eps, kind)
                if clean_sets is not None and context["noise"] == 0:
                    clean_sets[key] = ids
                baseline = clean_sets[key] if clean_sets is not None else None
                overlap = (np.intersect1d(ids, baseline).size / np.union1d(ids, baseline).size
                           if baseline is not None else None)
                cell = len(rows)
                row = dict(
                    **context, cell=cell, model=name, epsilon_bp=eps, cap=kind,
                    effective_epsilon_bp=effective, n_train=n, n_validation=len(y_val),
                    n_test=len(y_test), class_size=len(train), ref=ref, optimum=minimum[name],
                    cap_errors=base + effective * n // 10_000, validation_error=val_error,
                    test_error=test_error, expected_accuracy=expected_accuracy,
                    eligible=len(ids), patterns=distinct, linear_retained=linear_retained,
                    train_a=train_a, train_d=train_d, a=a, d=d, shared_d=shared,
                    low_n=(int(np.bitwise_count(low_margin).sum()) if low_margin is not None else None),
                    low_a=low_a, clean_jaccard=overlap,
                    actual_flips=(int(np.count_nonzero(y_train != clean_labels))
                                  if clean_labels is not None else None),
                    train_positive=int(y_train.sum()), test_positive=int(y_test.sum()),
                )
                rows.append(row)
                for suffix, values in (("ids", ids.astype(np.int32)), ("mask", mask)):
                    save_array(archive, f"{cell}_{suffix}", values)
                fits[key] = (ids, row, mask)
        save_array(archive, f"{context_key(context)}_{name}_ref", test[ref])
    return refs, fits


def save_array(archive, name, values):
    buffer = io.BytesIO()
    np.save(buffer, values, allow_pickle=False)
    archive.writestr(f"{name}.npy", buffer.getbuffer())


def context_key(context):
    return "_".join(str(context[k]) for k in
                    ("suite", "cohort", "grid", "seed", "gamma", "noise", "mask", "panel"))


def sampling_audit(writer, context, cfg, matrices, refs, fits, epsilons):
    universe = {name: len(matrices[name][2]) - 1 for name in MODELS}
    settings = ([("count", b) for b in cfg["search_budgets"]] +
                [("fraction", f) for f in cfg["search_fractions"]])
    budgets = {name: [min(v, universe[name]) if kind == "count" else math.ceil(v * universe[name])
                      for kind, v in settings] for name in MODELS}
    candidates = {name: np.delete(np.arange(universe[name] + 1), refs[name]) for name in MODELS}
    for trial in range(cfg["search_replicates"]):
        ranks = {}
        for i, name in enumerate(MODELS):
            stream = [cfg["search_master_seed"], context["seed"], int(context["gamma"] or 0),
                      ("half", "quarter").index(context["grid"]), trial, i]
            order = np.random.default_rng(stream).permutation(candidates[name])
            ranks[name] = np.empty(universe[name] + 1, dtype=np.int32)
            ranks[name][refs[name]] = 0
            ranks[name][order] = np.arange(1, len(order) + 1)
        for eps in epsilons:
            for cap in POLICIES:
                results = {}
                for name in MODELS:
                    ids, row, _ = fits[name, eps, cap]
                    partial = [b for b in budgets[name] if b < universe[name]]
                    results[name] = sample_counts(matrices[name][2], refs[name], ids, ranks[name], partial)
                    results[name][universe[name]] = (row["a"], row["d"], row["eligible"])
                for j, (kind, target) in enumerate(settings):
                    row = dict(**context, epsilon_bp=eps, cap=cap, trial=trial,
                               budget_type=kind, budget=target)
                    for name in MODELS:
                        budget = budgets[name][j]
                        a, d, eligible = results[name][budget]
                        exact = fits[name, eps, cap][1]
                        row.update({f"{name}_{key}": value for key, value in dict(
                            proposals=budget, cell=exact["cell"], a=a, d=d, eligible=eligible,
                        ).items()})
                    writer.writerow(row)


def embed_linear(weights):
    linear, product = (weights[name] for name in MODELS)
    lookup = {tuple(coeff): i for i, coeff in enumerate(product[product[:, 3] == 0, :3])}
    product_linear = np.flatnonzero(product[:, 3] == 0)
    return product_linear[[lookup[tuple(coeff)] for coeff in linear]]


def synthetic(cfg, pilot, grid, weights, rows, archive, writer):
    fresh = range(cfg["new_synthetic_seeds"][0], cfg["new_synthetic_seeds"][1] + 1)
    rho, signal = pilot["rho"], pilot["linear_signal"]
    n_test = pilot["n_test"]
    strengths = cfg["clean_strengths"] if grid == "quarter" else cfg["noise_strengths"]
    epsilons = pilot["epsilon_basis_points"]
    primary_eps = pilot["main_epsilon_basis_points"]
    embedding = embed_linear(weights)
    scenarios = [("new", fresh, "primary", cfg["evaluation_seed"], strengths, epsilons)]
    if grid == "half":
        scenarios.append(("bridge", pilot["synthetic_seeds"], "primary",
                          pilot["evaluation_seed"], cfg["noise_strengths"], epsilons))
    if grid == "quarter":
        scenarios.append(("new", fresh, "secondary", cfg["secondary_evaluation_seed"],
                          [2], [primary_eps]))
    intercepts = {g: calibrated_intercept(g, rho, pilot["prevalence"], signal)
                  for g in strengths}
    for cohort, seeds, panel, eval_seed, gammas, eps in scenarios:
        x_test, u_test, _ = synthetic_draw(eval_seed, n_test, rho)
        p_test = {g: probabilities(x_test, g, intercepts[g], signal) for g in gammas}
        tests = {name: packed_predictions(weights[name], x_test) for name in MODELS}
        for seed in seeds:
            print(f"synthetic {grid} {cohort} {panel} {seed}", flush=True)
            x_train, u_train, first_mask = synthetic_draw(seed, pilot["n_train"], rho)
            x_val, u_val, _ = synthetic_draw(seed, pilot["n_validation"], rho, stream=1)
            matrices = {name: (packed_predictions(weights[name], x_train),
                               packed_predictions(weights[name], x_val), tests[name])
                        for name in MODELS}
            for gamma in gammas:
                test_probs = p_test[gamma]
                y_test = u_test < test_probs
                clean = u_train < probabilities(x_train, gamma, intercepts[gamma], signal)
                y_val = u_val < probabilities(x_val, gamma, intercepts[gamma], signal)
                low_margin = np.packbits(np.abs(test_probs - .5) <= pilot["bayes_probability_margin"])
                clean_sets = {}
                noise_study = (grid == "quarter" and panel == "primary"
                               and gamma in cfg["noise_strengths"])
                conditions = [(0, 0, first_mask)]
                if noise_study:
                    masks = {0: first_mask, **{stream: synthetic_draw(
                        seed, len(clean), rho, stream=stream)[2]
                        for stream in cfg["noise_mask_streams"] if stream != 0}}
                    conditions.extend((rate, stream, mask) for rate in cfg["noise_rates"]
                                      for stream, mask in masks.items())
                for rate, stream, mask in conditions:
                    context = dict(suite="synthetic", cohort=cohort, grid=grid, seed=seed,
                                   gamma=gamma, noise=rate, mask=stream, panel=panel)
                    y_train = corrupt(clean, mask, rate)
                    refs, fits = analyze_fit(
                        context, matrices, (y_train, y_val, y_test), eps, low_margin,
                        test_probs, embedding, rows, archive,
                        clean_sets=clean_sets if noise_study else None,
                        clean_labels=clean if noise_study else None,
                    )
                    if noise_study and rate == 0:
                        sampling_audit(writer, context, cfg, matrices, refs, fits, eps)
        del tests, matrices


def credit(cfg, pilot, grid, weights, rows, archive, writer, source, split_meta):
    source_ids, x, y, digest = source
    assert digest == cfg["credit_source_sha256"]
    fresh = range(cfg["new_credit_seeds"][0], cfg["new_credit_seeds"][1] + 1)
    eps = pilot["epsilon_basis_points"]
    embedding = embed_linear(weights)
    seeds = [(seed, "new") for seed in fresh]
    if grid == "half":
        seeds.append((pilot["real_seed"], "bridge"))
    for seed, cohort in seeds:
        print(f"credit {grid} {cohort} {seed}", flush=True)
        split = stratified_split(y, seed)
        x_train = x[split[0]]
        center, scale = x_train.mean(axis=0), x_train.std(axis=0)
        parts = tuple((x[part] - center) / scale for part in split)
        labels = tuple(y[part] for part in split)
        if str(seed) not in split_meta:
            split_meta[str(seed)] = dict(
                center=center.tolist(), scale=scale.tolist(),
                sizes=[len(part) for part in split], positive=[int(part.sum()) for part in labels],
                majority_accuracy=float((labels[2] == (labels[0].mean() >= .5)).mean()),
                source_id_arrays=[f"credit_{seed}_{i}_source_ids" for i in range(3)],
            )
            for key, part in zip(split_meta[str(seed)]["source_id_arrays"], split):
                save_array(archive, key, source_ids[part])
        matrices = {name: tuple(packed_predictions(weights[name], part) for part in parts)
                    for name in MODELS}
        context = dict(suite="credit", cohort=cohort, grid=grid, seed=seed, gamma="",
                       noise=0, mask=0, panel="primary")
        refs, fits = analyze_fit(context, matrices, labels, eps, None, None, embedding, rows, archive)
        if cohort == "new":
            sampling_audit(writer, context, cfg, matrices, refs, fits, eps)
        del matrices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(CONFIG.read_text())
    pilot = json.loads(Path(cfg["pilot_config"]).read_text())
    source = load_credit(CREDIT, pilot["real_url"])
    rows, split_meta, elapsed = [], {}, {}
    context_fields = ["suite", "cohort", "grid", "seed", "gamma", "noise", "mask", "panel"]
    sample_fields = ["epsilon_bp", "cap", "trial", "budget_type", "budget"]
    sample_fields += [f"{model}_{key}" for model in MODELS
                      for key in ("proposals", "cell", "a", "d", "eligible")]
    with (ZipFile(out / "exact_arrays.npz", "w", ZIP_DEFLATED, compresslevel=3) as archive,
          (out / "sampling.csv.gz").open("wb") as raw,
          gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as compressed,
          io.TextIOWrapper(compressed, newline="") as stream):
        writer = csv.DictWriter(stream, fieldnames=context_fields + sample_fields)
        writer.writeheader()
        for grid, radius in cfg["grid_radius"].items():
            start = perf_counter()
            weights = dict(zip(MODELS, score_grid(range(-radius, radius + 1))))
            for name, array in weights.items():
                save_array(archive, f"{grid}_{name}_weights", array)
            synthetic(cfg, pilot, grid, weights, rows, archive, writer)
            if grid != "eighth":
                credit(cfg, pilot, grid, weights, rows, archive, writer, source, split_meta)
            elapsed[grid] = perf_counter() - start
        for panel, eval_seed in (("primary", cfg["evaluation_seed"]),
                                 ("secondary", cfg["secondary_evaluation_seed"])):
            x, u, _ = synthetic_draw(eval_seed, pilot["n_test"], pilot["rho"])
            save_array(archive, f"evaluation_{panel}_x", x)
            save_array(archive, f"evaluation_{panel}_u", u)
            for gamma in cfg["clean_strengths"]:
                intercept = calibrated_intercept(gamma, pilot["rho"], pilot["prevalence"],
                                                 pilot["linear_signal"])
                save_array(archive, f"evaluation_{panel}_p_{gamma}",
                           probabilities(x, gamma, intercept, pilot["linear_signal"]))
    save_csv(out / "exact.csv", rows)
    save_json(out / "credit_splits.json", {"source_sha256": source[-1], "splits": split_meta})
    save_json(out / "runtime.json", {"seconds": elapsed, "numpy": np.__version__})
    print(f"finished {len(rows)} exact cells in {sum(elapsed.values()):.1f}s", flush=True)


if __name__ == "__main__":
    main()
