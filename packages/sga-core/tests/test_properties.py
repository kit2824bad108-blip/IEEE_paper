from __future__ import annotations

import math

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from sga_core import (
    Instance,
    old_objective_invariance_check,
    solve_astar,
    solve_cpsat,
    solve_dp,
    wspt_dispatch,
    wspt_lower_bound,
    wspt_successor_aware,
)
from sga_core.astar import _heuristic_factory
from sga_core.objective import random_topological_order
from sga_core.validation import is_linear_extension, solution_from_order

from .conftest import make_instance

SETTINGS = settings(
    max_examples=60,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow],
)


@st.composite
def instances(draw: st.DrawFn) -> Instance:
    n = draw(st.integers(min_value=0, max_value=8))
    seed = draw(st.integers(min_value=0, max_value=10_000))
    return make_instance(n, seed)


@given(instances())
@SETTINGS
def test_p1_every_solver_returns_linear_extension(instance: Instance) -> None:
    for solver in (solve_dp, wspt_dispatch, wspt_successor_aware):
        solution = solver(instance)
        assert is_linear_extension(instance, solution.order)
        assert solution.is_linear_extension
        assert pytest.approx(
            sum(instance.w[j] * solution.C[j] for j in range(instance.n))
        ) == solution.Z


@given(instances())
@SETTINGS
def test_p2_old_objective_variance_is_zero(instance: Instance) -> None:
    if instance.n < 2 or not instance.p:
        return
    report = old_objective_invariance_check(instance, k_orders=25, seed=3)
    assert report.old_variance == 0.0
    assert report.new_variance >= 0.0


@given(instances())
@SETTINGS
def test_p3_heuristic_is_admissible_and_consistent(instance: Instance) -> None:
    if instance.n == 0:
        return
    dp = solve_dp(instance)
    astar = solve_astar(instance)
    assert astar.Z + 1e-9 >= dp.Z
    assert astar.solver.gap >= 0.0
    assert wspt_lower_bound(instance) <= dp.Z + 1e-9

    order, heuristic = _heuristic_factory(instance)  # type: ignore[arg-type]
    assert order is not None
    # Check consistency on random prefixes (ideals).
    for seed in range(4):
        permutation = random_topological_order(instance, seed)
        state = 0
        elapsed = 0.0
        for position, task in enumerate(permutation):
            h_value = heuristic(state, elapsed)
            for candidate in permutation[position:]:
                bit = 1 << candidate
                if state & bit:
                    continue
                predecessors = [
                    prereq
                    for prereq, successor in instance.edges
                    if successor == candidate
                ]
                if any(not (state >> prereq) & 1 for prereq in predecessors):
                    continue
                step = instance.w[candidate] * (elapsed + instance.p[candidate])
                next_h = heuristic(state | bit, elapsed + instance.p[candidate])
                assert h_value <= step + next_h + 1e-9
            state |= 1 << task
            elapsed += instance.p[task]


@given(instances())
@SETTINGS
def test_p4_wspt_is_optimal_without_edges(instance: Instance) -> None:
    if instance.edges:
        return
    dp = solve_dp(instance)
    greedy = wspt_dispatch(instance)
    assert pytest.approx(dp.Z, abs=1e-9) == greedy.Z


def test_p1_cpsat_returns_linear_extension() -> None:
    instance = make_instance(12, 77)
    solution = solve_cpsat(instance, time_limit_s=10.0)
    assert is_linear_extension(instance, solution.order)


def test_round_trip_of_random_orders() -> None:
    instance = make_instance(9, 12)
    for seed in range(30):
        order = random_topological_order(instance, seed)
        solution = solution_from_order(instance, order)
        assert not math.isnan(solution.Z)
        assert solution.Z >= 0.0
