from __future__ import annotations

import pytest
from sga_core import (
    Instance,
    solve,
    solve_astar,
    solve_cpsat,
    solve_dp,
    wspt_dispatch,
    wspt_successor_aware,
)
from sga_core.validation import is_linear_extension

from .conftest import brute_force, make_instance


@pytest.mark.parametrize("seed", range(40))
def test_dp_matches_brute_force_small(seed: int) -> None:
    instance = make_instance(7, seed)
    optimum, _ = brute_force(instance)
    solution = solve_dp(instance)
    assert pytest.approx(optimum, abs=1e-9) == solution.Z
    assert is_linear_extension(instance, solution.order)


@pytest.mark.slow
@pytest.mark.parametrize("seed", range(200))
def test_dp_matches_brute_force_200_instances(seed: int) -> None:
    instance = make_instance(8, 10_000 + seed)
    optimum, _ = brute_force(instance)
    assert pytest.approx(optimum, abs=1e-9) == solve_dp(instance).Z


@pytest.mark.parametrize("seed", range(8))
def test_cpsat_matches_dp(seed: int) -> None:
    instance = make_instance(10, 500 + seed)
    dp = solve_dp(instance)
    cpsat = solve_cpsat(instance, time_limit_s=15.0)
    assert pytest.approx(dp.Z, abs=1e-6) == cpsat.Z
    assert cpsat.solver.gap == pytest.approx(0.0, abs=1e-9)


@pytest.mark.parametrize("seed", range(8))
def test_astar_matches_dp(seed: int) -> None:
    instance = make_instance(10, 900 + seed)
    dp = solve_dp(instance)
    astar = solve_astar(instance)
    assert pytest.approx(dp.Z, abs=1e-9) == astar.Z
    assert astar.solver.gap == pytest.approx(0.0, abs=1e-9)


def test_no_edges_wspt_is_optimal() -> None:
    instance = Instance(n=6, p=[5, 3, 8, 2, 7, 4], w=[0.2, 0.9, 0.3, 0.7, 0.1, 0.6])
    dp = solve_dp(instance)
    greedy = wspt_dispatch(instance)
    assert pytest.approx(dp.Z, abs=1e-9) == greedy.Z


def test_successor_aware_is_feasible() -> None:
    instance = make_instance(12, 42)
    solution = wspt_successor_aware(instance)
    assert is_linear_extension(instance, solution.order)


def test_auto_routing() -> None:
    small = solve(make_instance(8, 1))
    medium = solve(make_instance(12, 2))
    large = solve(make_instance(60, 3))
    assert small.solver.name == "dp-exact"
    assert medium.solver.name == "dp-exact"
    assert large.solver.name == "astar-anytime"


def test_spec_instance_optimum(spec_instance: Instance) -> None:
    assert pytest.approx(91.6, abs=1e-9) == solve_dp(spec_instance).Z
