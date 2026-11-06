from __future__ import annotations

import pytest
from sga_core import (
    compare_replans,
    kendall_tau,
    residual_instance,
    solve_dp,
    suffix_repair,
)
from sga_core.validation import is_linear_extension, validate_instance

from .conftest import make_instance


def test_residual_instance_removes_and_reindexes() -> None:
    instance = make_instance(10, 3)
    order = solve_dp(instance).order
    completed = {order[0], order[1]}
    residual, sources = residual_instance(instance, completed, {order[2]})
    validate_instance(residual)
    assert residual.n == 8
    assert order[0] not in sources
    assert residual.meta["failed"] == [order[2]]
    source_position = sources.index(order[2])
    assert residual.p[source_position] == pytest.approx(instance.p[order[2]] * 1.5)


def test_regret_is_non_negative_and_repair_freezes_started() -> None:
    instance = make_instance(12, 8)
    order = solve_dp(instance).order
    completed = {order[0], order[1]}
    outcome = compare_replans(instance, order, completed, {order[2]})
    assert outcome.started == order[2]
    assert outcome.repair_order[0] == order[2]
    assert outcome.full_z <= outcome.repair_z + 1e-9
    assert outcome.regret >= 0.0
    assert outcome.relative_regret >= 0.0
    assert outcome.residual_size == 10


def test_repair_and_full_orders_are_feasible() -> None:
    instance = make_instance(10, 21)
    order = solve_dp(instance).order
    completed = {order[0]}
    residual, sources = residual_instance(instance, completed)
    repaired, solution = suffix_repair(instance, order, completed)
    assert solution is not None
    local_order = [sources.index(task) for task in repaired]
    assert is_linear_extension(residual, local_order)


def test_kendall_tau_bounds() -> None:
    assert kendall_tau([0, 1, 2, 3], [0, 1, 2, 3]) == 1.0
    assert kendall_tau([0, 1, 2, 3], [3, 2, 1, 0]) == -1.0
    assert kendall_tau([0], [0]) == 1.0


def test_threshold_controls_trigger() -> None:
    instance = make_instance(10, 2)
    order = solve_dp(instance).order
    always = compare_replans(instance, order, {order[0]}, threshold=-1.0)
    never = compare_replans(instance, order, {order[0]}, threshold=1.0)
    assert always.trigger
    assert not never.trigger
    assert always.version_action == "suffix_repair"


def test_all_completed_returns_empty() -> None:
    instance = make_instance(6, 4)
    order = solve_dp(instance).order
    outcome = compare_replans(instance, order, set(order))
    assert outcome.repair_order == []
    assert outcome.full_order == []
    assert outcome.regret == 0.0
