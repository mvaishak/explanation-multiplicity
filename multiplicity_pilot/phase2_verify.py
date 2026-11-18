"""Audit Phase 2 outputs using archived rows and independent dense enumeration."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path
from statistics import mean, stdev
from zipfile import ZipFile

import numpy as np
from scipy.stats import t
import xlrd

from .core import calibrated_intercept, probabilities, synthetic_draw

MODELS = ("linear", "product")
CAPS = ("relative", "common")
GRIDS = {"half": (578, 5856), "quarter": (4034, 76256), "eighth": (29378, 1085440)}


def read_json(path):
    return json.loads(Path(path).read_text())


def csv_rows(path):
    with Path(path).open(newline="") as stream:
        return list(csv.DictReader(stream))


def verify_manifest(root):
    for line in (root / "protocol.sha256").read_text().splitlines():
        expected, name = line.split(maxsplit=1)
        assert sha256(Path(name).read_bytes()).hexdigest() == expected, name


def case_key(row):
    return (row["suite"], row["cohort"], row["grid"], int(row["seed"]),
            float(row["gamma"]) if row["gamma"] else None, float(row["noise"]),
            int(row["mask"]), row["panel"])


def seed_range(bounds):
    return range(bounds[0], bounds[1] + 1)


def expected_cases(cfg, pilot):
    cases = {}
    eps = pilot["epsilon_basis_points"]
    fresh = seed_range(cfg["new_synthetic_seeds"])
    for grid, seed in product(GRIDS, fresh):
        strengths = cfg["clean_strengths"] if grid == "quarter" else cfg["noise_strengths"]
        for gamma in strengths:
            scaled = grid == "quarter" and gamma in cfg["noise_strengths"]
            cases["synthetic", "new", grid, seed, gamma, 0., 0, "primary"] = (
                eps, (*CAPS, "scaled") if scaled else CAPS)
            if scaled:
                for q, mask in product(cfg["noise_rates"], cfg["noise_mask_streams"]):
                    cases["synthetic", "new", grid, seed, gamma, q, mask, "primary"] = (
                        eps, (*CAPS, "scaled"))
    for seed in fresh:
        cases["synthetic", "new", "quarter", seed, 2., 0., 0, "secondary"] = (
            [pilot["main_epsilon_basis_points"]], CAPS)
    for seed, gamma in product(pilot["synthetic_seeds"], cfg["noise_strengths"]):
        cases["synthetic", "bridge", "half", seed, gamma, 0., 0, "primary"] = eps, CAPS
    for grid, seed in product(("half", "quarter"), seed_range(cfg["new_credit_seeds"])):
        cases["credit", "new", grid, seed, None, 0., 0, "primary"] = eps, CAPS
    cases["credit", "bridge", "half", pilot["real_seed"], None, 0., 0, "primary"] = eps, CAPS
    return cases


def exact_index(rows, cfg, pilot):
    by_case = defaultdict(dict)
    for i, row in enumerate(rows):
        assert int(row["cell"]) == i, row
        key = (row["model"], int(row["epsilon_bp"]), row["cap"])
        case = by_case[case_key(row)]
        assert key not in case, row
        case[key] = row
    expected = expected_cases(cfg, pilot)
    assert by_case.keys() == expected.keys(), (by_case.keys() - expected.keys(),
                                               expected.keys() - by_case.keys())
    for key, (eps, caps) in expected.items():
        assert set(by_case[key]) == set(product(MODELS, eps, caps)), key
    return by_case


def get_grid(archive):
    weights = {}
    for grid, sizes in GRIDS.items():
        for model, size in zip(MODELS, sizes):
            w = archive[f"{grid}_{model}_weights"]
            assert w.shape == (size, 3 + (model == "product"))
            assert np.gcd.reduce(np.abs(w), axis=1).min() == 1
            assert np.gcd.reduce(np.abs(w), axis=1).max() == 1
            radius = {"half": 4, "quarter": 8, "eighth": 16}[grid]
            assert np.abs(w).max() == radius
            # Strict ordering gives uniqueness, and the known size checks completeness.
            differences = np.diff(w, axis=0)
            first = np.argmax(differences != 0, axis=1)
            assert np.all(differences[np.arange(len(first)), first] > 0)
            weights[grid, model] = w
    embed = {}
    for grid in GRIDS:
        p = weights[grid, "product"]
        embed[grid] = np.flatnonzero(p[:, 3] == 0)
        np.testing.assert_array_equal(p[embed[grid], :3], weights[grid, "linear"])
    for small, large in (("half", "quarter"), ("quarter", "eighth")):
        for model in MODELS:
            previous = weights[small, model]
            next_grid = weights[large, model]
            np.testing.assert_array_equal(next_grid[np.abs(next_grid).max(axis=1) <=
                                                     np.abs(previous).max()], previous)
    return weights, embed


def saved_cell(archive, row):
    cell = row["cell"]
    return archive[f"{cell}_ids"], archive[f"{cell}_mask"]


def subset(left, right):
    assert np.isin(left, right, assume_unique=True).all()


def mask_subset(left, right):
    assert not np.any(left & ~right)


def check_exact(cases, archive, embeddings, pilot):
    n_eval, rho = pilot["n_test"], pilot["rho"]
    original_x, _, _ = synthetic_draw(pilot["evaluation_seed"], n_eval, rho)
    margins = {}
    for case, cell_rows in cases.items():
        grid = case[2]
        arrays = {k: saved_cell(archive, row) for k, row in cell_rows.items()}
        n_train = int(next(iter(cell_rows.values()))["n_train"])
        low = None
        if case[0] == "synthetic":
            cohort, gamma, panel = case[1], case[4], case[-1]
            if (cohort, gamma, panel) not in margins:
                signal = pilot["linear_signal"]
                intercept = calibrated_intercept(gamma, rho, pilot["prevalence"], signal)
                if cohort == "bridge":
                    p = probabilities(original_x, gamma, intercept, signal)
                else:
                    tag = int(gamma) if gamma.is_integer() else gamma
                    p = archive[f"evaluation_{panel}_p_{tag}"]
                    x = archive[f"evaluation_{panel}_x"]
                    np.testing.assert_array_equal(p, probabilities(x, gamma, intercept, signal))
                margins[cohort, gamma, panel] = np.abs(p - .5) <= pilot["bayes_probability_margin"]
            low = margins[cohort, gamma, panel]
        for (model, eps, cap), row in cell_rows.items():
            ids, mask = arrays[model, eps, cap]
            l_opt = int(cell_rows["linear", eps, "relative"]["optimum"])
            opt = int(row["optimum"])
            base = l_opt if cap == "common" else opt
            effective = eps
            if cap == "scaled":
                effective = eps * (10_000 - 2 * round(case[5] * 10_000)) // 10_000
            assert int(row["effective_epsilon_bp"]) == effective
            assert int(row["cap_errors"]) == base + effective * n_train // 10_000
            assert opt <= l_opt
            n_test = int(row["n_test"])
            total = int(row["class_size"])
            assert total == GRIDS[grid][MODELS.index(model)]
            assert len(ids) == int(row["eligible"])
            assert 1 <= int(row["patterns"]) <= len(ids) <= total
            assert 0 <= ids[0] <= ids[-1] < total and np.all(np.diff(ids) > 0)
            assert int(row["ref"]) in ids
            bits = np.unpackbits(mask)
            assert int(bits[:n_test].sum()) == int(row["a"])
            assert not bits[n_test:].any()
            if low is not None:
                assert low.sum() == int(row["low_n"])
                assert np.count_nonzero(bits[:n_test] & low) == int(row["low_a"])
            assert 0 <= int(row["d"]) <= int(row["a"]) <= n_test
            assert 0 <= int(row["train_d"]) <= int(row["train_a"]) <= n_train
            if cap == "common":
                subset(arrays[model, eps, "relative"][0], ids)
                mask_subset(arrays[model, eps, "relative"][1], mask)
                assert int(cell_rows[model, eps, "relative"]["d"]) <= int(row["d"])
                if model == "product":
                    subset(embeddings[grid][arrays["linear", eps, "common"][0]], ids)
                    mask_subset(arrays["linear", eps, "common"][1], mask)
                    assert int(row["linear_retained"]) == int(cell_rows["linear", eps, "common"]["eligible"])
                    assert int(cell_rows["linear", eps, "common"]["d"]) <= int(row["shared_d"]) <= int(row["a"])
                else:
                    np.testing.assert_array_equal(ids, arrays[model, eps, "relative"][0])
                    np.testing.assert_array_equal(mask, arrays[model, eps, "relative"][1])
            if cap == "relative" and model == "product":
                retained = np.intersect1d(
                    embeddings[grid][arrays["linear", eps, "relative"][0]], ids,
                    assume_unique=True,
                )
                assert int(row["linear_retained"]) == len(retained)
            if cap == "scaled":
                subset(ids, arrays[model, eps, "relative"][0])
                mask_subset(mask, arrays[model, eps, "relative"][1])
                assert int(row["d"]) <= int(cell_rows[model, eps, "relative"]["d"])
            first = cell_rows[model, min(k[1] for k in cell_rows), "relative"]
            for field in ("ref", "optimum", "validation_error", "test_error"):
                assert row[field] == first[field]
        for model, cap in product(MODELS, {k[2] for k in arrays}):
            epsilons = sorted(k[1] for k in arrays if k[0] == model and k[2] == cap)
            for low, high in zip(epsilons, epsilons[1:]):
                subset(arrays[model, low, cap][0], arrays[model, high, cap][0])
                mask_subset(arrays[model, low, cap][1], arrays[model, high, cap][1])
                assert int(cell_rows[model, low, cap]["d"]) <= int(cell_rows[model, high, cap]["d"])


def pilot_parity(cases, archive, pilot):
    checked = 0
    for suite, source in (("synthetic", "synthetic"), ("credit", "real")):
        base = Path("results/multiplicity")
        with gzip.open(base / f"{source}_memberships.json.gz", "rt") as stream:
            members = json.load(stream)
        for old in csv_rows(base / f"{source}_cells.csv"):
            name = old["model"]
            if name not in {"Linear", "Linear + product"} or old["cap_type"] == "noise_scaled":
                continue
            gamma = None
            seed = pilot["real_seed"]
            if suite == "synthetic":
                gamma = float(old["gamma"])
                if gamma not in (0, 2) or float(old["noise"]) != 0:
                    continue
                seed = int(old["seed"])
            model = "linear" if name == "Linear" else "product"
            eps = int(old["epsilon_bp"])
            old_cap = old["cap_type"]
            cap = old_cap.removesuffix("_shared_ref")
            cell = cases[suite, "bridge", "half", seed, gamma, 0., 0, "primary"]
            row = cell[model, eps, cap]
            ids, _ = saved_cell(archive, row)
            key = [name, str(eps), old_cap]
            if suite == "synthetic":
                key = [str(seed), str(int(gamma)), old["noise"], *key]
            np.testing.assert_array_equal(ids, members["|".join(key)])
            comparisons = {
                "ambiguity": int(row["a"]) / int(row["n_test"]),
                "discrepancy": int(row["shared_d" if old_cap == "common_shared_ref" else "d"])
                / int(row["n_test"]),
                "eligible_count": int(row["eligible"]),
                "distinct_patterns": int(row["patterns"]),
            }
            if old_cap != "common_shared_ref":
                comparisons.update(
                    ref_id=int(row["ref"]),
                    accuracy=1 - int(row["test_error"]) / int(row["n_test"]),
                    ref_train_error=int(row["optimum"]) / int(row["n_train"]),
                    ref_validation_accuracy=1 - int(row["validation_error"]) / int(row["n_validation"]),
                )
            for metric, value in comparisons.items():
                assert math.isclose(float(old[metric]), value, abs_tol=1e-14, rel_tol=0), (row, old, metric)
            checked += 1
    print(f"Pilot parity: {checked} original cells, including shared-reference discrepancy and membership")


def check_sampling(root, rows, cases, cfg, pilot):
    search_cases = {c for c in cases if c[1] == "new" and c[-1] == "primary" and
                    (c[0] == "credit" or (c[2] == "quarter" and c[4] in (0, 2) and c[5] == 0))}
    settings = ({("count", float(v)) for v in cfg["search_budgets"]} |
                {("fraction", float(v)) for v in cfg["search_fractions"]})
    seen = set()
    by_trial = defaultdict(dict)
    per_suite = Counter()
    fully_recovered = 0
    reversals = Counter()
    replay = defaultdict(list)
    summary = defaultdict(Counter)
    with gzip.open(root / "sampling.csv.gz", "rt", newline="") as stream:
        for entry in csv.DictReader(stream):
            case = case_key(entry)
            eps, trial, cap = int(entry["epsilon_bp"]), int(entry["trial"]), entry["cap"]
            kind, target = entry["budget_type"], float(entry["budget"])
            assert case in search_cases and eps in pilot["epsilon_basis_points"]
            assert 0 <= trial < cfg["search_replicates"] and cap in CAPS
            assert (kind, target) in settings
            key = (case, eps, cap, trial, kind, target)
            assert key not in seen, key
            seen.add(key)
            if trial in (0, 17, 39) and case[2] == "quarter" and (
                (case[0] == "synthetic" and case[3] == cfg["new_synthetic_seeds"][0]) or
                (case[0] == "credit" and case[3] == cfg["new_credit_seeds"][0])
            ):
                replay[case].append(entry)
            exact_vals, sampled_vals = [], []
            for model in MODELS:
                row = rows[int(entry[f"{model}_cell"])]
                assert row is cases[case][model, eps, cap]
                universe = int(row["class_size"]) - 1
                budget = min(int(target), universe) if kind == "count" else math.ceil(target * universe)
                assert int(entry[f"{model}_proposals"]) == budget
                a, d, count = (int(entry[f"{model}_{metric}"]) for metric in ("a", "d", "eligible"))
                full = (int(row["a"]), int(row["d"]), int(row["eligible"]))
                assert 0 <= d <= a <= full[0] and d <= full[1]
                assert 1 <= count <= min(budget + 1, full[2])
                if budget == universe:
                    assert (a, d, count) == full
                result = by_trial[case, model, eps, cap, trial]
                if budget in result:
                    assert result[budget] == (a, d, count)
                result[budget] = (a, d, count)
                exact_vals.append(full[:2])
                sampled_vals.append((a, d))
            if kind == "fraction" and target == 1.:
                fully_recovered += 1
            for j, metric in enumerate(("ambiguity", "discrepancy")):
                exact_delta = exact_vals[1][j] - exact_vals[0][j]
                sampled_delta = sampled_vals[1][j] - sampled_vals[0][j]
                if exact_delta * sampled_delta < 0:
                    reversals[metric] += 1
                stats = summary[(case[0], case[2], case[4], eps, cap, kind, target, metric[0])]
                stats["rows"] += 1
                stats["reversals"] += int(exact_delta * sampled_delta < 0)
                stats["misses"] += int(exact_delta != 0 and sampled_delta == 0)
                stats["false_orders"] += int(exact_delta == 0 and sampled_delta != 0)
                stats["exact_order_trials"] += int(exact_delta != 0)
                n = int(row["n_test"])
                stats["linear_gap"] += exact_vals[0][j] - sampled_vals[0][j]
                stats["product_gap"] += exact_vals[1][j] - sampled_vals[1][j]
                stats["denominator"] += n
            per_suite[case[0]] += 1
    count = len(search_cases) * len(pilot["epsilon_basis_points"]) * len(CAPS)
    assert len(seen) == count * cfg["search_replicates"] * len(settings)
    assert fully_recovered == count * cfg["search_replicates"]
    for values in by_trial.values():
        ordered = [values[b] for b in sorted(values)]
        for lower, higher in zip(ordered, ordered[1:]):
            assert all(a <= b for a, b in zip(lower, higher))
    print(f"Sampling: {len(seen):,} unique comparisons {dict(per_suite)}, "
          f"{fully_recovered:,} full-coverage paired recoveries, strict reversals {dict(reversals)}")
    if (root / "sampling_summary.csv").exists():
        for row in csv_rows(root / "sampling_summary.csv"):
            key = (row["suite"], row["grid"], float(row["gamma"]) if row["gamma"] else None,
                   int(row["epsilon_bp"]), row["cap"], row["budget_type"],
                   float(row["budget"]), row["metric"])
            stats = summary.pop(key)
            for field in ("rows", "reversals", "misses", "false_orders", "exact_order_trials"):
                assert int(row[field]) == stats[field], (key, field)
            for model in MODELS:
                gap = stats[f"{model}_gap"] / stats["denominator"]
                assert math.isclose(float(row[f"{model}_mean_gap"]), gap, abs_tol=1e-14)
        assert not summary
        print("Sampling summaries: counts and mean underestimation independently reproduced")
    return replay


def credit_data(cfg, root, archive, pilot):
    path = Path("data_cache/multiplicity/uci-credit.zip")
    digest = sha256(path.read_bytes()).hexdigest()
    meta = read_json(root / "credit_splits.json")
    assert digest == meta["source_sha256"] == cfg["credit_source_sha256"]
    with ZipFile(path) as zipfile:
        sheet = xlrd.open_workbook(file_contents=zipfile.read(zipfile.namelist()[0])).sheet_by_index(0)
        headers = sheet.row_values(1)
        id_col, label_col, pay_col, limit_col = (headers.index(h) for h in
            ("ID", "default payment next month", "PAY_0", "LIMIT_BAL"))
        records = np.array([sheet.row_values(i) for i in range(2, sheet.nrows)], dtype=float)
    ids = records[:, id_col].astype(int)
    y = records[:, label_col].astype(bool)
    x = np.column_stack((records[:, pay_col], np.log1p(records[:, limit_col])))
    all_splits = {}
    assert set(meta["splits"]) == {str(i) for i in (*seed_range(cfg["new_credit_seeds"]), pilot["real_seed"])}
    for seed, info in meta["splits"].items():
        rng = np.random.default_rng(int(seed))
        strata = []
        for label in (False, True):
            shuffled = rng.permutation(np.where(y == label)[0])
            first, second = round(.6 * len(shuffled)), round(.8 * len(shuffled))
            strata.append((shuffled[:first], shuffled[first:second], shuffled[second:]))
        split = tuple(np.sort(np.r_[a, b]) for a, b in zip(*strata))
        assert sorted(np.concatenate(split).tolist()) == list(range(len(y)))
        assert [len(s) for s in split] == info["sizes"]
        assert [int(sum(y[s])) for s in split] == info["positive"]
        for partition, key in zip(split, info["source_id_arrays"]):
            np.testing.assert_array_equal(archive[key], ids[partition])
        center, scale = x[split[0]].mean(0), x[split[0]].std(0)
        np.testing.assert_array_equal(center, info["center"])
        np.testing.assert_array_equal(scale, info["scale"])
        assert info["majority_accuracy"] == (y[split[2]] == (y[split[0]].mean() >= .5)).mean()
        all_splits[int(seed)] = (tuple((x[s] - center) / scale for s in split),
                                 tuple(y[s] for s in split), None)
    return all_splits


def synthetic_data(case, cfg, pilot):
    _, cohort, _, seed, gamma, noise, mask, panel = case
    rho, signal = pilot["rho"], pilot["linear_signal"]
    intercept = calibrated_intercept(gamma, rho, pilot["prevalence"], signal)
    eval_seed = pilot["evaluation_seed"] if cohort == "bridge" else cfg[
        "secondary_evaluation_seed" if panel == "secondary" else "evaluation_seed"]
    parts = (synthetic_draw(seed, pilot["n_train"], rho),
             synthetic_draw(seed, pilot["n_validation"], rho, stream=1),
             synthetic_draw(eval_seed, pilot["n_test"], rho))
    x = tuple(part[0] for part in parts)
    probs = tuple(probabilities(v, gamma, intercept, signal) for v in x)
    labels = [u < p for (_, u, _), p in zip(parts, probs)]
    if noise:
        flips = parts[0][2] if mask == 0 else synthetic_draw(
            seed, pilot["n_train"], rho, stream=mask)[2]
        labels[0] = labels[0] != (flips < noise)
    return x, labels, probs[-1]


def dense_scores(weights, x):
    # Independent dense arithmetic, preserving the pilot's arithmetic order at ties.
    first, second = x.T
    scores = np.add(np.multiply.outer(weights[:, 1], first), weights[:, 0, None])
    scores += np.multiply.outer(weights[:, 2], second)
    if weights.shape[1] == 4:
        scores += np.multiply.outer(weights[:, 3], first * second)
    return scores >= 0


def dense_losses(weights, x, y):
    loss = np.empty(len(weights), dtype=np.int32)
    for start in range(0, len(weights), 512):
        stop = min(start + 512, len(weights))
        loss[start:stop] = (dense_scores(weights[start:stop], x) != y).sum(axis=1)
    return loss


def direct_measure(weights, x, ref_preds, ids, shared=None):
    mask = np.zeros(len(x[2]), dtype=bool)
    train_mask = np.zeros(len(x[0]), dtype=bool)
    largest = train_largest = shared_largest = 0
    signatures = set()
    for group in np.array_split(ids, math.ceil(len(ids) / 256)):
        train, val, test = (dense_scores(weights[group], part) for part in x)
        test_differences = test != ref_preds[2]
        train_differences = train != ref_preds[0]
        mask |= np.any(test_differences, axis=0)
        train_mask |= np.any(train_differences, axis=0)
        largest = max(largest, int(test_differences.sum(axis=1).max()))
        train_largest = max(train_largest, int(train_differences.sum(axis=1).max()))
        if shared is not None:
            shared_largest = max(shared_largest, int((test != shared).sum(axis=1).max()))
        signatures.update(row.tobytes() for row in np.packbits(np.hstack((train, val, test)), axis=1))
    return mask, largest, train_mask, train_largest, len(signatures), shared_largest


def replay_search(entries, case, case_rows, archive, weights, x_test, refs, ref_preds, cfg):
    permutations = {}
    expected = {}
    for entry in entries:
        trial = int(entry["trial"])
        for i, model in enumerate(MODELS):
            w = weights[case[2], model]
            if (trial, model) not in permutations:
                stream = [cfg["search_master_seed"], case[3], int(case[4] or 0), 1, trial, i]
                other = np.array([k for k in range(len(w)) if k != refs[model]])
                permutations[trial, model] = np.random.default_rng(stream).permutation(other)
            eps, cap = int(entry["epsilon_bp"]), entry["cap"]
            row = case_rows[model, eps, cap]
            budget = int(entry[f"{model}_proposals"])
            key = trial, model, eps, cap, budget
            if key not in expected:
                ids, _ = saved_cell(archive, row)
                proposed = permutations[trial, model][:budget]
                attained = np.intersect1d(proposed, ids, assume_unique=True)
                ids = np.r_[refs[model], attained]
                disagreement = dense_scores(w[ids], x_test) != ref_preds[model][2]
                expected[key] = (int(disagreement.any(axis=0).sum()),
                                 int(disagreement.sum(axis=1).max()), len(ids))
            actual = tuple(int(entry[f"{model}_{k}"]) for k in ("a", "d", "eligible"))
            assert actual == expected[key], (case, trial, model, eps, cap, budget)


def audit_dense(cases, archive, weights, credit, cfg, pilot, replay):
    seed = cfg["new_synthetic_seeds"][0]
    cases_to_check = [
        ("synthetic", "bridge", "half", pilot["synthetic_seeds"][0], 2., 0., 0, "primary"),
        ("synthetic", "new", "quarter", seed, 0., 0., 0, "primary"),
        ("synthetic", "new", "quarter", seed, 2., 0., 0, "primary"),
        ("synthetic", "new", "quarter", seed, 2., .30, 2, "primary"),
        ("synthetic", "new", "quarter", seed, 2., 0., 0, "secondary"),
        ("synthetic", "new", "eighth", seed, 2., 0., 0, "primary"),
        ("credit", "bridge", "half", pilot["real_seed"], None, 0., 0, "primary"),
        ("credit", "new", "quarter", cfg["new_credit_seeds"][0], None, 0., 0, "primary"),
    ]
    for case in cases_to_check:
        x, y, probs = credit[case[3]] if case[0] == "credit" else synthetic_data(case, cfg, pilot)
        errors, ref_preds, refs = {}, {}, {}
        for model in MODELS:
            w = weights[case[2], model]
            errors[model] = dense_losses(w, x[0], y[0])
            tied = np.where(errors[model] == errors[model].min())[0]
            validation_losses = dense_losses(w[tied], x[1], y[1])
            refs[model] = ref = int(tied[np.argmin(validation_losses)])
            ref_preds[model] = tuple(dense_scores(w[ref:ref + 1], part)[0] for part in x)
            example = next(iter(cases[case].values()))
            ref_key = "_".join(example[k] for k in (
                "suite", "cohort", "grid", "seed", "gamma", "noise", "mask", "panel",
            ))
            np.testing.assert_array_equal(archive[f"{ref_key}_{model}_ref"],
                                          np.packbits(ref_preds[model][2]))
        measures = {}
        for (model, eps, cap), row in cases[case].items():
            w = weights[case[2], model]
            tolerance = eps
            if cap == "scaled":
                tolerance = eps * (10_000 - round(case[5] * 20_000)) // 10_000
            base = int(errors["linear" if cap == "common" else model].min())
            expect_ids = np.where(10000 * (errors[model] - base) <= tolerance * len(y[0]))[0]
            ids, packed_mask = saved_cell(archive, row)
            np.testing.assert_array_equal(expect_ids, ids)
            preds = ref_preds[model]
            assert int(row["optimum"]) == int(errors[model].min())
            assert int(row["ref"]) == refs[model]
            assert int(row["test_error"]) == int(np.sum(preds[2] != y[2]))
            assert int(row["validation_error"]) == int(np.sum(preds[1] != y[1]))
            shared = ref_preds["linear"][2] if model == "product" and cap == "common" else None
            cache_key = model, shared is not None, ids.tobytes()
            if cache_key not in measures:
                measures[cache_key] = direct_measure(w, x, preds, expect_ids, shared)
            mask, d, train_mask, train_d, patterns, shared_d = measures[cache_key]
            np.testing.assert_array_equal(packed_mask, np.packbits(mask))
            assert (int(row["d"]), int(row["train_d"]), int(row["patterns"])) == (d, train_d, patterns)
            assert int(row["train_a"]) == train_mask.sum()
            if shared is not None:
                assert int(row["shared_d"]) == shared_d
            if probs is not None:
                low = np.abs(probs - .5) <= pilot["bayes_probability_margin"]
                assert int(row["low_a"]) == int((mask & low).sum())
                exp_acc = float((probs[preds[2]].sum() + (1 - probs[~preds[2]]).sum()) / len(probs))
                assert math.isclose(float(row["expected_accuracy"]), exp_acc, abs_tol=1e-14)
        print(f"Dense independent enumeration: {case}, {len(cases[case])} exact cells", flush=True)
        if case in replay:
            replay_search(replay[case], case, cases[case], archive, weights, x[2],
                          refs, ref_preds, cfg)
            print(f"Dense proposal replay: {len(replay[case])} budget comparisons", flush=True)


def compare_repeat(root, repeat):
    names = ("exact.csv", "sampling.csv.gz", "credit_splits.json")
    for name in names:
        assert (root / name).read_bytes() == (repeat / name).read_bytes(), name
    with ZipFile(root / "exact_arrays.npz") as a, ZipFile(repeat / "exact_arrays.npz") as b:
        assert a.namelist() == b.namelist()
        for key in a.namelist():
            assert a.read(key) == b.read(key), key
        entries = len(a.namelist())
    print(f"Clean rerun: {len(names)} scientific files byte-identical, {entries:,} NPZ members byte-identical")


def check_primary_summaries(root, cases, pilot):
    path = root / "paired_summary.csv"
    if not path.exists():
        return
    # Check the writing-decision estimands and Credit split contrasts directly from integers.
    primary = defaultdict(list)
    eps = pilot["main_epsilon_basis_points"]
    for (suite, cohort, grid, _, gamma, noise, _, panel), cells in cases.items():
        if cohort != "new" or noise != 0 or (suite == "synthetic" and gamma not in (0, 2)):
            continue
        linear = cells["linear", eps, "relative"]
        relative = cells["product", eps, "relative"]
        common = cells["product", eps, "common"]
        la, ra, ca = (int(r["a"]) for r in (linear, relative, common))
        n = int(linear["n_test"])
        metrics = {
            "accuracy_gain": (int(linear["test_error"]) - int(relative["test_error"])) / n,
            "a_common_gain": (ca - la) / n,
            "a_relative_gain": (ra - la) / n,
            "a_tightening": (ca - ra) / n,
            "optima_equal": int(linear["optimum"] == relative["optimum"]),
        }
        for metric, value in metrics.items():
            primary[suite, grid, gamma, panel, metric].append(value)
    checked = 0
    for row in csv_rows(path):
        if int(row["epsilon_bp"]) != eps or float(row["noise"]) != 0:
            continue
        gamma = float(row["gamma"]) if row["gamma"] else None
        key = row["suite"], row["grid"], gamma, row["panel"], row["metric"]
        values = primary.pop(key, None)
        if values is None:
            continue
        assert len(values) == int(row["n"])
        center, sd = mean(values), stdev(values)
        expected = {"mean": center, "sd": sd}
        if row["suite"] == "synthetic":
            half_width = t.ppf(.975, len(values) - 1) * sd / math.sqrt(len(values))
            expected.update(lo=center - half_width, hi=center + half_width)
        for field, value in expected.items():
            assert math.isclose(float(row[field]), value, abs_tol=1e-14), (key, field)
        checked += 1
    assert not primary
    print(f"Paired summaries: {checked} writing-decision and Credit estimates independently reproduced")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--repeat", type=Path)
    args = parser.parse_args()
    root = args.root
    verify_manifest(root)
    cfg = read_json("multiplicity_pilot/phase2_config.json")
    pilot = read_json(cfg["pilot_config"])
    rows = csv_rows(root / "exact.csv")
    cases = exact_index(rows, cfg, pilot)
    with np.load(root / "exact_arrays.npz", allow_pickle=False) as archive:
        weights, embeddings = get_grid(archive)
        check_exact(cases, archive, embeddings, pilot)
        print(f"Exact coverage: {len(rows):,} cells across {len(cases):,} cases with all masks and memberships checked",
              flush=True)
        pilot_parity(cases, archive, pilot)
        credit = credit_data(cfg, root, archive, pilot)
        print(f"Credit split audit: {len(credit)} source partitions reconstructed and checked", flush=True)
        replay = check_sampling(root, rows, cases, cfg, pilot)
        audit_dense(cases, archive, weights, credit, cfg, pilot, replay)
    check_primary_summaries(root, cases, pilot)
    if args.repeat:
        compare_repeat(root, args.repeat)


if __name__ == "__main__":
    main()
