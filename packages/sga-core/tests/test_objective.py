from __future__ import annotations

import pytest
from sga_core import Instance, old_objective_invariance_check, z_of_order
from sga_core.objective import random_topological_order
from sga_core.validation import is_linear_extension, solution_from_order

from .conftest import make_instance


def test_old_objective_has_zero_variance_over_1000_orders() -> None:
    instance = make_instance(10, 7)
    report = old_objective_invariance_check(instance, k_orders=1_000)
    assert report.old_variance == 0.0
    assert report.new_variance > 0.0
    assert report.k_orders == 1_000


def test_old_objective_value_is_sum_of_durations() -> None:
    instance = make_instance(8, 3)
    report = old_objective_invariance_check(instance, k_orders=20)
    assert report.old_value == pytest.approx(sum(instance.p))


def test_random_orders_are_linear_extensions() -> None:
    instance = make_instance(9, 5)
    for seed in range(25):
        order = random_topological_order(instance, seed)
        assert is_linear_extension(instance, order)


def test_z_recomputed_from_order() -> None:
    instance = make_instance(8, 4)
    order = random_topological_order(instance, 1)
    solution = solution_from_order(instance, order)
    assert z_of_order(instance, order) == pytest.approx(solution.Z)


def test_uniform_weights_can_still_vary() -> None:
    # With equal weights, order still changes Z when durations differ.
    instance = Instance(n=4, p=[1, 5, 2, 8], w=[1, 1, 1, 1], edges=[])
    report = old_objective_invariance_check(instance, k_orders=100)
    assert report.old_variance == 0.0
    assert report.new_variance > 0.0
