import json

import numpy as np
import pytest

from multiplicity_pilot.core import (calibrated_intercept, probabilities, reference,
                                     score_grid, score_predictions, synthetic_draw)
from multiplicity_pilot.phase3 import (
    attributions, candidate_grids, completeness, fit_family, matched_points,
    nuisance_draw, reduce_family, score_scale, scores, summarize_reduction,
)
from multiplicity_pilot.phase3_risk import (cache_key, estimate_risks,
                                             estimate_risks_multi, load_risk_cache,
                                             risk_precision, save_risk_cache)
from multiplicity_pilot.phase3_run import (compare_sets, measure_credit_split,
                                           measure_synthetic_replicate)
from multiplicity_pilot.phase3_cli import (build_risk_panels, frozen_config,
                                           load_population_risks, write_replicate)


def test_analytic_ig_and_both_completeness_conventions():
    x = np.array([[2.0, 4.0]])
    b = np.array([0.0, 0.0])
    w = np.array([[0.0, 1.0, 2.0, 3.0]])
    raw = attributions(w, "interaction", x, None, b, None)
    np.testing.assert_allclose(raw[0, 0], [14.0, 20.0])
    assert completeness(w, "interaction", x, None, b, None, np.array([2.0])) is None
    np.testing.assert_allclose(raw.sum(axis=2), [[34.0]])
    nraw = attributions(w, "nuisance", x, np.array([5.0]), b, 1.0)
    np.testing.assert_allclose(nraw[0, 0], [2.0, 8.0, 12.0])
    assert completeness(w, "nuisance", x, np.array([5.0]), b, 1.0, np.array([2.0])) is None


def test_ig_matches_numerical_path_integral():
    w = np.array([[0.0, 1.0, -2.0, 3.0]])
    x = np.array([[1.5, -0.5]])
    b = np.array([-0.5, 0.25])
    path = b + np.linspace(0, 1, 10001)[:, None] * (x[0] - b)
    grad = np.column_stack((w[0, 1] + w[0, 3] * path[:, 1],
                            w[0, 2] + w[0, 3] * path[:, 0]))
    numeric = (x[0] - b) * np.trapezoid(grad, dx=1 / 10000, axis=0)
    np.testing.assert_allclose(attributions(w, "interaction", x, None, b, None)[0, 0], numeric,
                               atol=1e-12)


def test_constant_scores_and_positive_rescaling():
    x = np.array([[1.0, 2.0], [-1.0, 3.0], [2.0, -1.0]])
    b = x.mean(axis=0)
    constant = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 0.0]])
    np.testing.assert_array_equal(attributions(constant, "linear", x, None, b, None), 0)
    np.testing.assert_array_equal(score_scale(constant, "linear", x, None), [0, 0])
    assert completeness(constant, "linear", x, None, b, None, np.array([0.0, 0.0])) is None
    w = np.array([[0.5, 1.0, -0.5]])
    s = score_scale(w, "linear", x, None)
    a = attributions(w, "linear", x, None, b, None) / s[:, None, None]
    scaled = 3 * w
    s2 = score_scale(scaled, "linear", x, None)
    np.testing.assert_array_equal(scores(w, "linear", x, None) >= 0,
                                  scores(scaled, "linear", x, None) >= 0)
    np.testing.assert_allclose(a, attributions(scaled, "linear", x, None, b, None)
                               / s2[:, None, None], atol=1e-14)
    original_reduction = reduce_family(w, "linear", x, None, np.array([0]), b, None,
                                       s, np.array([True, True, True]))
    scaled_reduction = reduce_family(scaled, "linear", x, None, np.array([0]), b, None,
                                     s2, np.array([True, True, True]))
    for key in ("full_pos", "full_neg", "full_zero", "cond_pos", "cond_neg", "cond_zero"):
        np.testing.assert_array_equal(original_reduction[key], scaled_reduction[key])


def test_embedded_linear_and_candidate_counts():
    grids = candidate_grids(8)
    assert len(grids["linear"]) == 4034
    assert len(grids["interaction"]) == len(grids["nuisance"]) == 76256
    assert len(set(map(tuple, grids["interaction"]))) == 76256
    linear = score_grid(range(-8, 9))[0]
    np.testing.assert_array_equal(grids["linear"], linear)
    embedded = np.column_stack((linear, np.zeros(len(linear), dtype=int)))
    available = set(map(tuple, grids["interaction"]))
    assert all(tuple(row) in available for row in embedded)
    x = np.array([[1.0, 2.0], [-1.0, 3.0]])
    b = np.array([0.2, -0.3])
    for family, z in [("interaction", None), ("nuisance", np.array([2.0, -2.0]))]:
        np.testing.assert_array_equal(scores(linear[:20], "linear", x, None),
                                      scores(embedded[:20], family, x, z))
        np.testing.assert_array_equal(attributions(linear[:20], "linear", x, None, b, None),
                                      attributions(embedded[:20], family, x, z, b, 0)[:, :, :2])


def test_nuisance_stream_does_not_perturb_original_draws():
    first = synthetic_draw(31401, 400, 0.25)
    z = nuisance_draw(31401, 400, 0.25, stream=0)
    second = synthetic_draw(31401, 400, 0.25)
    for a, b in zip(first, second):
        np.testing.assert_array_equal(a, b)
    assert len(z) == 400
    np.testing.assert_array_equal(z, nuisance_draw(31401, 400, 0.25, stream=0))
    assert not np.array_equal(z, nuisance_draw(31401, 400, 0.25, stream=1))


def test_nuisance_population_marginal_and_independence_diagnostic():
    x, u, _ = synthetic_draw(31401, 20000, .25)
    z = nuisance_draw(31401, 20000, .25)
    product = x[:, 0] * x[:, 1]
    assert abs(z.mean() - product.mean()) < .05
    assert abs(z.std() - product.std()) < .05
    assert abs(np.corrcoef(z, x[:, 0])[0, 1]) < .05
    assert abs(np.corrcoef(z, u)[0, 1]) < .05


def test_nonconstant_numerically_degenerate_score_raises():
    with pytest.raises(ArithmeticError, match="degenerate"):
        score_scale(np.array([[1., 1e-15, 0.]]), "linear",
                    np.array([[0., 0.], [1., 0.]]), None)


def test_reduction_strict_signs_singleton_empty_and_matched_points():
    x = np.array([[1.0, 0.0], [2.0, 0.0]])
    b = np.zeros(2)
    anchor = np.array([True, False])
    w = np.array([[0, 1, 0], [0, -1, 0], [0, 1, 0], [0, -1, 0]], dtype=float)
    all_four = reduce_family(w, "linear", x, None, np.arange(4), b, None,
                             np.ones(4), anchor, tau=1e-6, batch=2)
    summary = summarize_reduction(all_four, np.array([True, True]))
    np.testing.assert_allclose(summary["unconditional_full_pair"][:, 0], [0.5, 0.5])
    np.testing.assert_array_equal(all_four["conditioned_n"], [2, 2])
    one = reduce_family(w, "linear", x, None, np.array([0]), b, None,
                        np.ones(4), anchor, tau=1e-6)
    np.testing.assert_array_equal(one["conditioned_n"], [1, 0])
    assert np.isnan(summarize_reduction(one, np.array([False, True]))["conditioned_pair"][1, 0])
    assert matched_points([all_four, one]).tolist() == [True, False]


def test_tolerance_boundaries_and_reference_reduction_agree():
    x = np.array([[1.0, 0.0]])
    w = np.array([[0, 1e-6, 0], [0, -1e-6, 0], [0, 2e-6, 0], [0, -2e-6, 0]])
    r = reduce_family(w, "linear", x, None, np.arange(4), np.zeros(2), None,
                      np.ones(4), np.array([True]), tau=1e-6, batch=2)
    assert (r["full_pos"][0, 0], r["full_neg"][0, 0], r["full_zero"][0, 0]) == (1, 1, 2)
    s = summarize_reduction(r, np.array([True]))
    assert s["unconditional_full_pair"][0, 0] == pytest.approx(0.125)
    assert s["unconditional_full_existential"][0, 0] == 1
    assert s["unconditional_full_zero"][0, 0] == pytest.approx(0.5)


def test_risk_estimator_and_precision_membership():
    x = np.array([[0.0, 0.0], [1.0, 1.0]])
    weights = np.array([[1, 0, 0], [-1, 0, 0]], dtype=float)
    risk = estimate_risks(weights, "linear", x, None, np.array([0.75, 0.75]), batch=1)
    np.testing.assert_allclose(risk, [0.25, 0.75])
    check = risk_precision(np.array([0.10, 0.12]), np.array([0.1005, 0.1195]), 0.02)
    assert check["optimum_difference"] == pytest.approx(0.0005)
    assert check["membership_symmetric_difference"] == 0
    json.dumps(check)
    json.dumps(risk_precision(np.array([.10, .119]), np.array([.101, .122]), .02))


def test_phase2_score_and_reference_parity_on_pilot_draw():
    x, u, _ = synthetic_draw(31401, 40, 0.25)
    xv, uv, _ = synthetic_draw(31401, 35, 0.25, stream=1)
    intercept = calibrated_intercept(2, 0.25, 0.5, [1.5, 1.0])
    y = u < probabilities(x, 2, intercept, [1.5, 1.0])
    yv = uv < probabilities(xv, 2, intercept, [1.5, 1.0])
    w = candidate_grids(4)["linear"]
    fit = fit_family(w, "linear", x, None, y, xv, None, yv)
    legacy_train = score_predictions(w, x)
    legacy_val = score_predictions(w, xv)
    np.testing.assert_array_equal(scores(w, "linear", x, None) >= 0, legacy_train)
    assert fit["reference"] == reference(np.count_nonzero(legacy_train != y, axis=1),
                                          legacy_val, yv)
    assert fit["cap_errors"] == fit["optimum"] + 8 * len(y) // 400
    assert fit["reference"] in fit["eligible"]


def test_empty_eligible_set_has_undefined_metrics():
    r = reduce_family(np.array([[1, 0, 0]]), "linear", np.array([[1., 2.]]), None,
                      np.array([], dtype=int), np.zeros(2), None,
                      np.array([0.]), np.array([True]))
    s = summarize_reduction(r, np.array([False]))
    assert np.isnan(s["unconditional_full_pair"][0, 0])
    assert np.isnan(s["unconditional_full_existential"][0, 0])
    assert np.isnan(s["predictive_ambiguity_full"])


def test_unanimous_prediction_subset_keeps_explanation_metric():
    x = np.array([[1., 0.], [0., 0.]])
    w = np.array([[0, 1, 0], [0, -1, 0]], dtype=float)
    out = compare_sets({"linear": w}, x, np.zeros(2),
                       {"training": {"linear": np.array([0, 1])}},
                       np.array([True, True]), np.zeros(2), 0.,
                       {"linear": np.ones(2)})
    assert out["training"]["linear"]["unanimous_count"] == 1
    assert out["training"]["linear"]["unanimous_pair"] == 0


def test_nuisance_feature_is_reported_separately_from_primary_two_features():
    w = np.array([[2, 0, 0, 1], [2, 0, 0, -1]], dtype=float)
    out = compare_sets({"nuisance": w}, np.array([[0., 0.]]), np.array([1.]),
                       {"training": {"nuisance": np.array([0, 1])}},
                       np.array([True]), np.zeros(2), 0.,
                       {"nuisance": np.ones(2)})
    result = out["training"]["nuisance"]
    assert result["unconditional_full_pair"] == 0
    assert result["nuisance_full_pair"] == .5
    assert result["eligible_count"] == 2
    assert result["conditioned_subset_mean"] == 2


def test_streaming_reduction_matches_independent_loop_and_fixed_anchor():
    x = np.array([[1., 0.], [-1., 0.], [0., 1.]])
    w = np.array([[0, 1, 0], [0, -1, 0], [1, 0, 0]], dtype=float)
    anchor = np.array([True, False, True])
    outputs = []
    for ids in (np.array([0, 1, 2]), np.array([1, 2])):
        out = reduce_family(w, "linear", x, None, ids, np.zeros(2), None,
                            np.array([1., 1., 0.]), anchor, batch=1)
        for i, point in enumerate(x):
            accepted = [k for k in ids if (w[k, 0] + w[k, 1] * point[0]
                                           + w[k, 2] * point[1] >= 0) == anchor[i]]
            assert out["conditioned_n"][i] == len(accepted)
            plus = sum(w[k, 1] * point[0] > 1e-6 for k in accepted)
            minus = sum(w[k, 1] * point[0] < -1e-6 for k in accepted)
            assert (out["cond_pos"][i, 0], out["cond_neg"][i, 0]) == (plus, minus)
            if accepted:
                want_pair = 2 * plus * minus / len(accepted) ** 2
                want_existential = float(plus > 0 and minus > 0)
                direct = summarize_reduction(out, np.ones(len(x), dtype=bool))
                assert direct["conditioned_pair"][i, 0] == pytest.approx(want_pair)
                assert direct["conditioned_existential"][i, 0] == want_existential
        outputs.append(out)
    np.testing.assert_array_equal(matched_points(outputs), [True, False, True])


def test_existential_monotonicity_with_fixed_anchor_but_pairwise_can_fall():
    x = np.array([[1., 0.]])
    w = np.array([[2, 1, 0], [2, -1, 0], [2, 0, 0]], dtype=float)
    values = []
    for ids in (np.array([0]), np.array([0, 1]), np.array([0, 1, 2])):
        r = reduce_family(w, "linear", x, None, ids, np.zeros(2), None,
                          np.array([1., 1., 0.]), np.array([True]))
        s = summarize_reduction(r, np.array([True]))
        values.append((s["conditioned_existential"][0, 0],
                       s["conditioned_pair"][0, 0]))
    assert [v[0] for v in values] == [0, 1, 1]
    assert values[1][1] == .5
    assert values[2][1] == pytest.approx(2 / 9)


def test_cache_roundtrip_rejects_changed_candidate_identity(tmp_path):
    weights = np.array([[1, 0, 0], [-1, 0, 0]], dtype=np.int32)
    key = cache_key({"gamma": 2, "seed": 31461, "n": 2}, weights)
    path = tmp_path / "risk.npz"
    save_risk_cache(path, key, np.array([.1, .2]), np.array([.11, .19]))
    a, b = load_risk_cache(path, key)
    np.testing.assert_allclose(a, [.1, .2])
    np.testing.assert_allclose(b, [.11, .19])
    changed = cache_key({"gamma": 2, "seed": 31461, "n": 2}, weights[::-1])
    with pytest.raises(ValueError, match="key mismatch"):
        load_risk_cache(path, changed)


def test_multi_gamma_risk_shares_predictions_but_keeps_risks_separate():
    x = np.array([[0., 0.], [1., 1.], [-1., 1.]])
    w = np.array([[0, 1, 0], [0, -1, 0], [1, 0, 0]], dtype=float)
    probabilities_by_gamma = {0: np.array([.5, .7, .2]),
                              2: np.array([.5, .9, .4])}
    shared = estimate_risks_multi(w, "linear", x, None, probabilities_by_gamma,
                                  batch=2, point_batch=2)
    for gamma, eta in probabilities_by_gamma.items():
        np.testing.assert_allclose(shared[gamma], estimate_risks(w, "linear", x, None, eta,
                                                                  batch=2, point_batch=2))
    assert not np.array_equal(shared[0], shared[2])


def test_comparison_keeps_anchor_and_separates_three_denominators():
    x = np.array([[1., 0.], [-1., 0.]])
    weights = {
        "linear": np.array([[0, 1, 0], [0, -1, 0]], dtype=float),
        "interaction": np.array([[0, 1, 0, 0], [0, -1, 0, 0]], dtype=float),
        "nuisance": np.array([[0, 1, 0, 0], [0, -1, 0, 0]], dtype=float),
    }
    sets = {"training": {k: np.array([0, 1]) for k in weights},
            "population": {k: np.array([1]) for k in weights},
            "intersection": {k: np.array([1]) for k in weights}}
    anchor = np.array([True, False])
    baseline = np.zeros(2)
    scales = {k: np.ones(2) for k in weights}
    out = compare_sets(weights, x, np.zeros(2), sets, anchor, baseline, 0., scales)
    assert out["training"]["coverage_count"] == 2
    assert out["population"]["coverage_count"] == 0
    assert out["all_definitions"]["coverage_count"] == 0
    assert out["training"]["linear"]["unconditional_full_pair"] == pytest.approx(.25)
    assert out["training"]["linear"]["unconditional_matched_pair"] == pytest.approx(.25)
    assert out["training"]["linear"]["conditioned_matched_pair"] == 0


def test_small_pilot_replication_preserves_embedding_and_paired_contrasts():
    out = measure_synthetic_replicate(31401, 31451, 2, radius=1,
                                      n_train=40, n_validation=40, n_eval=64)
    assert out["seed"] == 31401
    assert out["gamma"] == 2
    assert set(out["contrasts"]) == {"interaction_minus_linear", "interaction_minus_nuisance"}
    assert 0 <= out["relative"]["coverage_count"] <= 64
    assert out["fits"]["interaction"]["optimum"] <= out["fits"]["linear"]["optimum"]
    assert out["fits"]["nuisance"]["optimum"] <= out["fits"]["linear"]["optimum"]


def test_credit_wrapper_uses_train_only_scaling_on_toy_source():
    rng = np.random.default_rng(31401)
    x = rng.normal(size=(40, 2))
    y = np.array([False, True] * 20)
    result = measure_credit_split(31401, (np.arange(40), x, y, "toy"), radius=1)
    assert set(result["fits"]) == {"linear", "interaction"}
    assert result["baseline_z"] == 0
    np.testing.assert_allclose(result["baseline"], [0, 0], atol=1e-15)
    assert result["reports"]["relative"]["coverage_count"] <= 8


def test_pilot_risk_cache_builder_and_replicate_archive(tmp_path):
    manifest = build_risk_panels(tmp_path / "risk", (31461, 31462), n=20,
                                 radius=1, strict=False)
    assert manifest["n"] == 20
    assert set(manifest["conditions"]) == {"0", "2"}
    assert (tmp_path / "risk" / "manifest.json").exists()
    result = measure_synthetic_replicate(31401, 31451, 2, radius=1,
                                         n_train=40, n_validation=40, n_eval=64)
    record = write_replicate(tmp_path / "run", result)
    assert record["seed"] == 31401
    assert set(record["contrasts"]) == {"interaction_minus_linear", "interaction_minus_nuisance"}
    assert (tmp_path / "run" / record["arrays_path"]).exists()
    json.dumps(record, allow_nan=False)
    result["reports"]["relative"]["linear"]["conditioned_matched_pair"] = float("nan")
    undefined_record = write_replicate(tmp_path / "run", result)
    assert undefined_record["reports"]["relative"]["linear"]["conditioned_matched_pair"] is None
    json.dumps(undefined_record, allow_nan=False)


@pytest.mark.parametrize("field,value,match", [
    ("stage", "pilot", "stage"),
    ("seeds", [31461, 31462], "seeds"),
    ("n", 200000, "size"),
])
def test_confirmatory_loader_rejects_incompatible_risk_manifest(tmp_path, field, value, match):
    directory = tmp_path / "risk"
    build_risk_panels(directory, (31461, 31462), n=20, radius=1, strict=False)
    path = directory / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest.update(stage="confirm", seeds=[31201, 31301], n=400000)
    manifest[field] = value
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match=match):
        load_population_risks(directory, 2, stage="confirm")


def test_frozen_configuration_rejects_runtime_drift(tmp_path, monkeypatch):
    from multiplicity_pilot import phase3_cli
    config, digest = frozen_config()
    assert len(digest) == 64
    config["confirmatory"]["tau_normalized"] = 1e-5
    path = tmp_path / "altered.json"
    path.write_text(json.dumps(config))
    monkeypatch.setattr(phase3_cli, "CONFIG_PATH", path)
    with pytest.raises(ValueError, match="tau_normalized"):
        frozen_config()


def test_replicate_record_identifies_config_and_risk_cache(tmp_path):
    result = measure_synthetic_replicate(31401, 31451, 2, radius=1,
                                         n_train=40, n_validation=40, n_eval=64)
    provenance = {"configuration_sha256": "a" * 64,
                  "population_cache_manifest_sha256": "b" * 64,
                  "population_cache_keys": {"linear": "c" * 64}}
    record = write_replicate(tmp_path, result, provenance=provenance)
    assert record["provenance"] == provenance
