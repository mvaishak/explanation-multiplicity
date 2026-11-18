from itertools import product

import numpy as np
import pytest

from multiplicity_pilot.core import (
    audit, calibrated_intercept, corrupt, error_counts, interval, membership,
    probabilities, score_grid, score_predictions, stratified_split, synthetic_draw,
    tree_grid, tree_predictions, unique_patterns,
)
from multiplicity_pilot.verify import brute_force_toy


PRED = np.asarray(list(product((False, True), repeat=4)))
Y = np.zeros(4, dtype=bool)


def test_training_risk_is_integer_error_count():
    assert error_counts(PRED, Y).tolist() == [sum(row) for row in PRED]


def test_membership_includes_exact_cutoff_and_handles_noninteger_tolerance():
    assert membership(np.arange(5), 400, 1, 50).tolist() == [0, 1, 2, 3]
    assert membership(np.arange(5), 399, 1, 50).tolist() == [0, 1, 2]


def test_zero_epsilon_retains_all_erms():
    assert membership(error_counts(PRED[:, :3], Y[:3]), 3, 0, 0).tolist() == [0, 1]


def test_exact_ambiguity_and_discrepancy():
    result = audit(PRED, 0, np.array([0, 1, 2, 4, 8]), complete=True)
    assert result.ambiguity == 1
    assert result.discrepancy == 0.25
    assert result.mask.tolist() == [True] * 4


def test_duplicate_predictions_do_not_change_metrics_or_pattern_count():
    assert unique_patterns(PRED[[0, 1, 1, 2]]) == 3
    first = audit(PRED, 0, [0, 1, 2], complete=True)
    second = audit(PRED, 0, [0, 1, 1, 2], complete=True)
    np.testing.assert_array_equal(first.mask, second.mask)
    assert first.discrepancy == second.discrepancy


def test_independent_toy_membership_and_full_matrix():
    for n, cap in [(3, 0), (4, 1)]:
        independent = brute_force_toy(n, cap)
        ids = np.flatnonzero(error_counts(PRED[:, :n], Y[:n]) <= cap)
        result = audit(PRED, 0, ids, complete=True)
        assert ids.tolist() == independent["ids"]
        np.testing.assert_array_equal(result.mask, independent["mask"])
        np.testing.assert_array_equal(
            np.count_nonzero(PRED[ids, None] != PRED[ids], axis=2),
            independent["pairwise_error_counts"],
        )
        assert (result.ambiguity, result.discrepancy) == (
            independent["ambiguity"], independent["discrepancy"]
        )


def test_noise_uses_independent_uniforms_and_preserves_input():
    clean = np.array([True, False, True, False])
    u = np.array([0.0, 0.04, 0.05, 0.9])
    np.testing.assert_array_equal(corrupt(clean, u, .05), [False, True, True, False])
    np.testing.assert_array_equal(corrupt(clean, u, 0), clean)
    np.testing.assert_array_equal(clean, [True, False, True, False])


def test_clean_evaluation_labels_are_fixed_under_corruption():
    x, y_u, flip = synthetic_draw(8, 20, .25)
    test, test_u, _ = synthetic_draw(9, 30, .25)
    clean = y_u < probabilities(x, 2, -1, [1.5, 1])
    expected = test_u < probabilities(test, 2, -1, [1.5, 1])
    for rate in [0, .05, .15, .30]:
        corrupt(clean, flip, rate)
        np.testing.assert_array_equal(test_u < probabilities(test, 2, -1, [1.5, 1]), expected)


def test_interaction_and_prevalence_calibration():
    x = np.array([[2., -1.], [2., 1.]])
    from scipy.special import logit
    plain = probabilities(x, 0, 0, [1.5, 1])
    interaction = probabilities(x, 2, 0, [1.5, 1])
    np.testing.assert_allclose(logit(interaction) - logit(plain), [-4, 4])
    assert calibrated_intercept(0, .25, .5, [1.5, 1]) == pytest.approx(0, abs=1e-12)
    assert calibrated_intercept(2, .25, .5, [1.5, 1]) < 0


def test_train_validation_test_partition_is_isolated():
    y = np.arange(100) % 2 == 0
    splits = stratified_split(y, 44)
    assert [len(s) for s in splits] == [60, 20, 20]
    assert sorted(np.concatenate(splits).tolist()) == list(range(100))
    assert [y[s].mean() for s in splits] == [.5, .5, .5]


def test_consistent_predictions_for_nested_classes_and_tree_cells():
    x, _, _ = synthetic_draw(22, 125, .25)
    linear, expanded = score_grid(range(-4, 5))
    lookup = {tuple(row): i for i, row in enumerate(expanded)}
    ids = [lookup[(*row, 0)] for row in linear]
    np.testing.assert_array_equal(score_predictions(expanded, x)[ids], score_predictions(linear, x))
    trees = tree_grid([-1, -.5, 0, .5, 1])
    preds = tree_predictions(trees, np.asarray(list(product((-2,-1,-.5,0,.5,1), repeat=2))))
    assert unique_patterns(preds) == len(trees[0])


def test_reproducible_independent_random_streams():
    for original, repeated in zip(synthetic_draw(29101, 15, .25), synthetic_draw(29101, 15, .25)):
        np.testing.assert_array_equal(original, repeated)
    assert not np.array_equal(synthetic_draw(29101, 15, .25)[0], synthetic_draw(29102, 15, .25)[0])


@pytest.mark.parametrize("seed", range(5))
def test_sample_metrics_are_lower_bounds(seed):
    ids = np.array([0, 1, 2, 4, 8])
    sampled = np.r_[0, np.random.default_rng(seed).choice(ids[1:], 2, replace=False)]
    observed = audit(PRED, 0, sampled, complete=False)
    exact = audit(PRED, 0, ids, complete=True)
    assert observed.status == "sampled"
    assert observed.ambiguity <= exact.ambiguity
    assert observed.discrepancy <= exact.discrepancy


def test_empty_search_outcomes_and_missing_reference():
    assert audit(PRED, 0, [], complete=True).status == "infeasible"
    incomplete = audit(PRED, 0, [], complete=False)
    assert incomplete.status == "unknown"
    assert incomplete.ambiguity is None and incomplete.discrepancy is None
    with pytest.raises(ValueError, match="reference"):
        audit(PRED, 0, [1], complete=False)


def test_aggregation_uses_one_value_per_draw_and_paired_differences():
    a, b = np.array([.2, .4, .6, .8, 1.]), np.array([.1, .3, .5, .7, .9])
    report = interval(a - b)
    assert report["n"] == 5
    assert report["mean"] == pytest.approx(.1)
    assert report["lo"] == pytest.approx(.1)
    assert report["hi"] == pytest.approx(.1)
