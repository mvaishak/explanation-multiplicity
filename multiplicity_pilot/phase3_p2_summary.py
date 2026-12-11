"""Summarize the approved half-step comparison and existing IG_z diagnostic."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

from .core import synthetic_draw
from .phase3 import candidate_grids, matched_points, nuisance_draw, reduce_family, summarize_reduction
from .phase3_cli import frozen_config
from .phase3_p2 import CONFIRM, OUT, assert_archive_unchanged


FAMILIES = ("linear", "interaction", "nuisance")


def mean_pair(reduction: dict, matched: np.ndarray) -> float:
    values = summarize_reduction(reduction, matched)["conditioned_pair"]
    return float(np.nanmean(values.mean(axis=1)))


def main() -> None:
    assert_archive_unchanged()
    config, _ = frozen_config()
    p = config["confirmatory"]
    half = {r["seed"]: r for r in map(json.loads, (OUT / "half_step/replicates.jsonl").open())}
    quarter = {r["seed"]: r for r in map(json.loads, (CONFIRM / "synthetic/replicates.jsonl").open())
               if r["gamma"] == 2}
    if len(half) != 100 or set(half) != set(quarter):
        raise AssertionError("Seed registry mismatch")
    x, _, _ = synthetic_draw(p["evaluation_seed"], p["evaluation_n"], p["rho"])
    z = nuisance_draw(p["evaluation_seed"], p["evaluation_n"], p["rho"])
    grids = {4: candidate_grids(4), 8: candidate_grids(8)}
    rows = []
    for seed in sorted(half):
        with np.load(OUT / "half_step" / half[seed]["arrays_path"]) as hd, \
             np.load(CONFIRM / "synthetic" / quarter[seed]["arrays_path"]) as qd:
            if not np.allclose(hd["baseline"], qd["baseline"], rtol=0, atol=1e-12) or \
               not np.isclose(hd["baseline_z"], qd["baseline_z"], rtol=0, atol=1e-12):
                raise AssertionError(f"Training baseline mismatch, seed {seed}")
            h_anchor, q_anchor = hd["anchor"], qd["anchor"]
            reductions = {}
            for label, data, radius, anchor in (("half", hd, 4, h_anchor),
                                                 ("quarter", qd, 8, q_anchor),
                                                 ("half_fixed", hd, 4, q_anchor)):
                reductions[label] = {family: reduce_family(grids[radius][family], family, x,
                    z if family == "nuisance" else None, data[f"{family}_eligible"],
                    data["baseline"], float(data["baseline_z"]) if family == "nuisance" else None,
                    data[f"{family}_scale"], anchor, tau=p["tau_normalized"])
                    for family in FAMILIES}
            masks = {label: matched_points(list(reduced.values()))
                     for label, reduced in reductions.items()}
            for label, record in (("half", half[seed]), ("quarter", quarter[seed])):
                if int(masks[label].sum()) != record["reports"]["relative"]["coverage_count"]:
                    raise AssertionError(f"Stored matched count mismatch: {seed}, {label}")
                observed = mean_pair(reductions[label]["interaction"], masks[label])
                expected = record["reports"]["relative"]["interaction"]["conditioned_matched_pair"]
                if abs(observed - expected) > 1e-9:
                    raise AssertionError(f"Stored pair disagreement mismatch: {seed}, {label}")
            common = masks["quarter"] & masks["half_fixed"]
            if not np.any(common):
                raise AssertionError(f"No common matched points: {seed}")
            nred = reductions["half"]["nuisance"]
            n = nred["conditioned_n"]
            pos = np.divide(nred["nuisance_cond_pos"], n, out=np.full(len(n), np.nan), where=n > 0)
            neg = np.divide(nred["nuisance_cond_neg"], n, out=np.full(len(n), np.nan), where=n > 0)
            nz_pair = float(np.mean((2 * pos * neg)[masks["half"]]))
            nz_exist = float(np.mean(((pos > 0) & (neg > 0))[masks["half"]]))
            if abs(nz_pair - half[seed]["reports"]["relative"]["nuisance"]["nuisance_conditioned_matched_pair"]) > 1e-9:
                raise AssertionError(f"Half-step Nuisance IG_z mismatch: {seed}")
            row = {"seed": seed, "reference_labels_changed_points": int(np.count_nonzero(h_anchor != q_anchor)),
                   "matched_membership_changed_points": int(np.count_nonzero(masks["half"] != masks["quarter"])),
                   "half_matched": int(masks["half"].sum()),
                   "quarter_matched": int(masks["quarter"].sum()),
                   "half_fixed_anchor_matched": int(masks["half_fixed"].sum()),
                   "common_matched": int(common.sum()),
                   "half_nuisance_igz_pair": nz_pair,
                   "half_nuisance_igz_existential": nz_exist,
                   "quarter_interaction_pair_common": mean_pair(reductions["quarter"]["interaction"], common),
                   "half_interaction_pair_common_fixed_anchor": mean_pair(reductions["half_fixed"]["interaction"], common)}
            row["common_fixed_anchor_pair_difference"] = (row["half_interaction_pair_common_fixed_anchor"]
                                                           - row["quarter_interaction_pair_common"])
            for family in FAMILIES:
                hc = grids[4][family][half[seed]["fits"][family]["reference"]]
                qc = grids[8][family][quarter[seed]["fits"][family]["reference"]]
                row[f"{family}_reference_model_changed"] = int(not np.array_equal(hc, qc))
                for key in ("optimum", "cap_errors", "eligible_count"):
                    row[f"half_{family}_{key}"] = half[seed]["fits"][family][key]
                    row[f"quarter_{family}_{key}"] = quarter[seed]["fits"][family][key]
                for key in ("conditioned_matched_pair", "conditioned_matched_existential",
                            "predictive_ambiguity_full"):
                    row[f"half_{family}_{key}"] = half[seed]["reports"]["relative"][family][key]
                    row[f"quarter_{family}_{key}"] = quarter[seed]["reports"]["relative"][family][key]
            for key in ("interaction_minus_linear", "interaction_minus_nuisance"):
                row[f"half_{key}"] = half[seed]["contrasts"][key]
                row[f"quarter_{key}"] = quarter[seed]["contrasts"][key]
            rows.append(row)
        print(f"summary seed {seed}", flush=True)
    diag = [r for r in map(json.loads,
              Path("results/multiplicity_phase3_stop4b_diagnostics/nuisance_attribution_replicates.jsonl").open())
            if r["gamma"] == 2 and r["policy"] == "relative"]
    diag.sort(key=lambda r: r["seed"])
    if len(diag) != 100 or [r["seed"] for r in diag] != sorted(half):
        raise AssertionError("IG_z diagnostic seed registry mismatch")
    zvalues = np.array([r["conditioned_matched_pair"] for r in diag])
    original_z = [r for r in quarter.values()]
    for r, archived in zip(diag, sorted(original_z, key=lambda r: r["seed"])):
        expected = archived["reports"]["relative"]["nuisance"]["nuisance_conditioned_matched_pair"]
        if abs(r["conditioned_matched_pair"] - expected) > 1e-9:
            raise AssertionError(f"Existing IG_z diagnostic disagrees: {r['seed']}")
    for row, diagnostic in zip(rows, diag):
        row["quarter_nuisance_igz_pair"] = diagnostic["conditioned_matched_pair"]
        row["quarter_nuisance_igz_existential"] = diagnostic["conditioned_matched_existential"]
        row["igz_pair_half_minus_quarter"] = row["half_nuisance_igz_pair"] - row["quarter_nuisance_igz_pair"]
        row["igz_existential_half_minus_quarter"] = (row["half_nuisance_igz_existential"]
                                                      - row["quarter_nuisance_igz_existential"])
    with (OUT / "half_step/paired_seed_results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    summary = {"stage": "post_confirmatory_exploratory", "n_seeds": len(rows),
       "half_step": {}, "paired_half_minus_quarter": {},
       "fixed_quarter_anchor_common_points": {}, "original_quarter_igz_distribution": {}}
    for family in FAMILIES:
        summary["half_step"][family] = {}
        for key in ("optimum", "cap_errors", "eligible_count", "conditioned_matched_pair",
                    "conditioned_matched_existential", "predictive_ambiguity_full"):
            h = np.array([r[f"half_{family}_{key}"] for r in rows], dtype=float)
            q = np.array([r[f"quarter_{family}_{key}"] for r in rows], dtype=float)
            summary["half_step"][family][key] = {"mean": float(h.mean()), "min": float(h.min()),
                                                  "max": float(h.max())}
            summary["paired_half_minus_quarter"][f"{family}_{key}"] = float(np.mean(h - q))
        summary["half_step"][family]["reference_model_changed_seeds"] = sum(
            r[f"{family}_reference_model_changed"] for r in rows)
    for key in ("interaction_minus_linear", "interaction_minus_nuisance"):
        h = np.array([r[f"half_{key}"] for r in rows])
        q = np.array([r[f"quarter_{key}"] for r in rows])
        summary["half_step"][key] = float(h.mean())
        summary["paired_half_minus_quarter"][key] = float(np.mean(h - q))
    for key in ("half_matched", "quarter_matched", "common_matched", "reference_labels_changed_points",
                "matched_membership_changed_points"):
        v = np.array([r[key] for r in rows])
        summary["half_step"][key] = {"mean": float(v.mean()), "min": int(v.min()), "max": int(v.max())}
    for key in ("half_nuisance_igz_pair", "half_nuisance_igz_existential"):
        v = np.array([r[key] for r in rows])
        summary["half_step"][key] = float(v.mean())
    for key in ("igz_pair_half_minus_quarter", "igz_existential_half_minus_quarter"):
        summary["paired_half_minus_quarter"][key] = float(np.mean([r[key] for r in rows]))
    summary["paired_half_minus_quarter"]["matched_count"] = float(np.mean(
        [r["half_matched"] - r["quarter_matched"] for r in rows]))
    summary["half_step"]["reference_labels_changed_seeds"] = sum(
        r["reference_labels_changed_points"] > 0 for r in rows)
    summary["half_step"]["matched_membership_changed_seeds"] = sum(
        r["matched_membership_changed_points"] > 0 for r in rows)
    for key in ("common_matched", "quarter_interaction_pair_common",
                "half_interaction_pair_common_fixed_anchor", "common_fixed_anchor_pair_difference"):
        summary["fixed_quarter_anchor_common_points"][key] = float(np.mean([r[key] for r in rows]))
    summary["fixed_quarter_anchor_common_points"]["description"] = (
        "Use the archived quarter-step Linear anchor for both grids; retain evaluation rows "
        "where all three families have a conditioned model under both grids.")
    summary["original_quarter_igz_distribution"] = {
        "mean": float(zvalues.mean()), "min_q1_median_q3_max": np.percentile(zvalues, [0, 25, 50, 75, 100]).tolist(),
        "population_skewness": float(np.mean(((zvalues - zvalues.mean()) / zvalues.std()) ** 3)),
        "above_mean_seeds": int(np.count_nonzero(zvalues > zvalues.mean())),
        "top_ten": [{"seed": r["seed"], "pair": r["conditioned_matched_pair"], "eligible": r["eligible"]}
                    for r in sorted(diag, key=lambda r: r["conditioned_matched_pair"], reverse=True)[:10]],
        "mean_without_top_ten": float(np.sort(zvalues)[:-10].mean())}
    (OUT / "part_a_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    assert_archive_unchanged()


if __name__ == "__main__":
    main()
