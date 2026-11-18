import numpy as np

from multiplicity_pilot.core import audit, error_counts, reference
from multiplicity_pilot.phase2 import measure, packed_errors, packed_reference, sample_counts


def test_packed_metrics_match_dense_with_padding_and_reference_ties():
    rng = np.random.default_rng(74)
    pred = rng.random((17, 19)) > .5
    y = rng.random(19) > .5
    ids = np.array([1, 2, 5, 12])
    packed = np.packbits(pred, axis=1)
    np.testing.assert_array_equal(packed_errors(packed, y), error_counts(pred, y))
    assert packed_errors(packed[2], y) == error_counts(pred, y)[2]
    ties = np.array([2, 2, 3, 3, 2] + [3] * 12)
    assert packed_reference(ties, packed, y) == reference(ties, pred, y)
    count, maximum, mask = measure(packed, 2, ids)
    dense = audit(pred, 2, ids, complete=True)
    assert count == round(dense.ambiguity * len(y))
    assert maximum == round(dense.discrepancy * len(y))
    np.testing.assert_array_equal(np.unpackbits(mask, count=len(y)), dense.mask)


def test_sample_prefixes_recover_complete_exact_result():
    pred = np.array([[0, 0, 0], [0, 1, 0], [1, 1, 1], [1, 0, 0]], dtype=bool)
    packed = np.packbits(pred, axis=1)
    ids = np.array([0, 1, 3])
    # Exact reference has rank zero. Ineligible candidate 2 is proposed first.
    ranks = np.array([0, 3, 1, 2])
    assert sample_counts(packed, 0, ids, ranks, [0, 1, 2, 3]) == {
        0: (0, 0, 1), 1: (0, 0, 1), 2: (1, 1, 2), 3: (2, 1, 3),
    }
