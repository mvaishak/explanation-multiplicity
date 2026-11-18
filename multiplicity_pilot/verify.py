"""Independent scalar audit. This module uses only the standard library."""

from itertools import product


def brute_force_toy(training_size, cap):
    table = list(product((0, 1), repeat=4))
    errors = [sum(rule[j] for j in range(training_size)) for rule in table]
    ids = [i for i, error in enumerate(errors) if error <= cap]
    pairwise = [
        [sum(int(a != b) for a, b in zip(table[i], table[j])) for j in ids]
        for i in ids
    ]
    variable = [len({table[i][j] for i in ids}) == 2 for j in range(4)]
    return {
        "best_training_errors": min(errors),
        "training_errors": errors,
        "ids": ids,
        "mask": variable,
        "pairwise_error_counts": pairwise,
        "ambiguity": sum(variable) / 4,
        "discrepancy": max(pairwise[ids.index(0)]) / 4,
    }
