"""Independently check archived pilot invariants and compare clean runs."""

import argparse
import csv
import gzip
import json
from pathlib import Path


def read_rows(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def check(root):
    config = json.loads((root / "config.json").read_text())
    rows = read_rows(root / "synthetic_cells.csv")
    assert len(rows) == 2160
    cells = {}
    for row in rows:
        key = tuple(row[k] for k in ("seed", "gamma", "noise", "model", "epsilon_bp", "cap_type"))
        assert key not in cells
        cells[key] = row
        assert row["status"] == "exact"
        assert 1 <= int(row["distinct_patterns"]) <= int(row["eligible_count"]) <= int(row["class_size"])
        assert 0 <= float(row["discrepancy"]) <= float(row["ambiguity"]) <= 1
    with gzip.open(root / "synthetic_memberships.json.gz", "rt") as file:
        members = json.load(file)
    assert len(members) == len(cells)
    for key, row in cells.items():
        seed, gamma, noise, model, eps, cap = key
        ids = members["|".join(key)]
        assert len(ids) == len(set(ids)) == int(row["eligible_count"])
        assert int(row["ref_id"]) in ids
        later = [bp for bp in config["epsilon_basis_points"] if bp > int(eps)]
        if later:
            next_ids = members["|".join((seed, gamma, noise, model, str(min(later)), cap))]
            assert set(ids) <= set(next_ids)
        if model == "Linear + product" and cap == "common_shared_ref":
            expanded = cells[(seed, gamma, noise, model, eps, "common")]
            linear = cells[(seed, gamma, noise, "Linear", eps, "common")]
            relative = cells[(seed, gamma, noise, model, eps, "relative")]
            assert row["cap"] == expanded["cap"] == linear["cap"]
            assert float(expanded["ref_train_error"]) <= float(linear["ref_train_error"])
            assert row["ambiguity"] == expanded["ambiguity"]
            assert float(row["ambiguity"]) >= float(linear["ambiguity"])
            assert float(row["discrepancy"]) >= float(linear["discrepancy"])
            assert float(row["ambiguity"]) >= float(relative["ambiguity"])

    real = json.loads((root / "real_split.json").read_text())
    all_ids = real["train_ids"] + real["validation_ids"] + real["test_ids"]
    assert sorted(all_ids) == list(range(1, 30_001))
    assert [len(real[k]) for k in ("train_ids", "validation_ids", "test_ids")] == [18_000, 6_000, 6_000]
    for name in ("real_sampling.csv", "toy_sampling.csv"):
        for row in read_rows(root / name):
            assert float(row["ambiguity_gap"]) >= 0 and float(row["discrepancy_gap"]) >= 0
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("primary", type=Path)
    parser.add_argument("rerun", type=Path)
    args = parser.parse_args()
    count = check(args.primary)
    assert count == check(args.rerun)
    excluded = {"runtime.json", "protocol.sha256", "reproduction.json"}

    def artifacts(root):
        return {p.relative_to(root) for p in root.rglob("*") if p.is_file() and p.name not in excluded}

    paths = artifacts(args.primary)
    assert paths == artifacts(args.rerun)
    differences = [str(p) for p in sorted(paths)
                   if (args.primary / p).read_bytes() != (args.rerun / p).read_bytes()]
    assert not differences, differences
    print(f"Validated {count:,} synthetic rows per run and {len(paths)} byte-identical artifacts")


if __name__ == "__main__":
    main()
