from __future__ import annotations

import pytest
from sga_core import Instance, completion_times, solution_from_order, validate_instance
from sga_core.validation import is_linear_extension


def test_spec_instance_is_valid(spec_instance: Instance) -> None:
    validate_instance(spec_instance)
    assert spec_instance.n == 7


def test_cycle_is_rejected() -> None:
    instance = Instance(n=3, p=[1, 1, 1], w=[1, 1, 1], edges=[(0, 1), (1, 2), (2, 0)])
    with pytest.raises(ValueError, match="cycle"):
        validate_instance(instance)


def test_shape_mismatch_is_rejected() -> None:
    with pytest.raises(ValueError):
        Instance(n=2, p=[1.0], w=[1.0, 2.0])


def test_negative_duration_is_rejected() -> None:
    with pytest.raises(ValueError):
        Instance(n=2, p=[1.0, -1.0], w=[1.0, 1.0])


def test_out_of_bounds_edge_is_rejected() -> None:
    with pytest.raises(ValueError):
        Instance(n=2, p=[1.0, 1.0], w=[1.0, 1.0], edges=[(0, 5)])


def test_solution_round_trip(spec_instance: Instance) -> None:
    order = [3, 1, 5, 0, 2, 4, 6]
    solution = solution_from_order(spec_instance, order)
    assert pytest.approx(
        sum(spec_instance.w[j] * solution.C[j] for j in range(spec_instance.n))
    ) == solution.Z
    assert completion_times(spec_instance, order) == solution.C
    assert solution.is_linear_extension


def test_non_extension_is_rejected(spec_instance: Instance) -> None:
    with pytest.raises(ValueError, match="linear extension"):
        solution_from_order(spec_instance, [2, 0, 1, 3, 4, 5, 6])


def test_permutation_is_required(spec_instance: Instance) -> None:
    with pytest.raises(ValueError, match="permutation"):
        solution_from_order(spec_instance, [0, 1, 2])


def test_linear_extension_check(spec_instance: Instance) -> None:
    assert is_linear_extension(spec_instance, [0, 1, 5, 3, 2, 4, 6])
    assert not is_linear_extension(spec_instance, [2, 0, 1, 5, 3, 4, 6])
