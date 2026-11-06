from __future__ import annotations

import math

import pytest
from sga_core import (
    Instance,
    Solution,
    SolverInfo,
    solve_astar,
    solve_astar_anytime,
    solve_cpsat,
    solve_dp,
    validate_instance,
)
from sga_core.bench import main as bench_main
from sga_core.bench import random_instance
from sga_core.objective import old_objective_invariance_check, random_topological_order
from sga_core.routing import solve as route_solve


def empty_instance() -> Instance:
    return Instance(n=0, p=[], w=[])


@pytest.mark.parametrize("solver", [solve_dp, solve_cpsat, solve_astar_anytime, solve_astar])
def test_empty_instance(solver):  # type: ignore[no-untyped-def]
    solution = solver(empty_instance())
    assert solution.order == []
    assert solution.Z == 0.0
    assert solution.is_linear_extension


def test_explicit_routing_methods() -> None:
    instance = Instance(n=3, p=[1, 2, 3], w=[0.5, 0.7, 0.9], edges=[])
    assert route_solve(instance, "dp").solver.name == "dp-exact"
    assert route_solve(instance, "cp-sat").solver.name == "cpsat"
    assert route_solve(instance, "astar-exact").solver.name == "astar-exact"
    assert route_solve(instance, "anytime").solver.name == "astar-anytime"
    with pytest.raises(ValueError, match="unknown solver"):
        route_solve(instance, "magic")


def test_dp_size_cap() -> None:
    instance = Instance(n=19, p=[1.0] * 19, w=[1.0] * 19)
    with pytest.raises(ValueError, match="n <= 18"):
        solve_dp(instance)


def test_cpsat_size_cap_and_time_validation() -> None:
    instance = Instance(n=51, p=[1.0] * 51, w=[1.0] * 51)
    with pytest.raises(ValueError, match="n <= 50"):
        solve_cpsat(instance)
    small = Instance(n=2, p=[1.0, 1.0], w=[1.0, 1.0])
    with pytest.raises(ValueError, match="positive"):
        solve_cpsat(small, time_limit_s=0)


def test_astar_cap_and_validation() -> None:
    instance = Instance(n=19, p=[1.0] * 19, w=[1.0] * 19)
    with pytest.raises(ValueError, match="n <= 18"):
        solve_astar(instance)
    with pytest.raises(ValueError, match="beam"):
        solve_astar_anytime(instance, beam=0)
    with pytest.raises(ValueError, match="positive"):
        solve_astar_anytime(instance, time_limit_s=0)


def test_astar_large_fanout_branches() -> None:
    medium = Instance(n=250, p=[1.0] * 250, w=[1.0] * 250)
    result = solve_astar_anytime(medium, beam=4, time_limit_s=0.2)
    assert result.Z > 0
    large = Instance(n=1100, p=[1.0] * 1100, w=[1.0] * 1100)
    result = solve_astar_anytime(large, beam=2, time_limit_s=0.1)
    assert result.Z > 0


def test_invariance_requires_two_orders() -> None:
    with pytest.raises(ValueError, match="at least two"):
        old_objective_invariance_check(empty_instance(), k_orders=1)


def test_random_order_on_cycle_raises() -> None:
    instance = Instance(n=2, p=[1, 1], w=[1, 1], edges=[(0, 1), (1, 0)])
    with pytest.raises(ValueError, match="acyclic"):
        random_topological_order(instance, 0)


def test_model_validation_paths() -> None:
    with pytest.raises(ValueError, match="finite"):
        Instance(n=2, p=[1.0, -1.0], w=[1.0, 1.0])
    with pytest.raises(ValueError, match="finite"):
        Instance(n=2, p=[1.0, math.nan], w=[1.0, 1.0])
    with pytest.raises(ValueError, match="finite"):
        Instance(n=2, p=[1.0, 1.0], w=[1.0, 1.0], cost=[1.0, -2.0])
    with pytest.raises(ValueError, match="cost has"):
        Instance(n=2, p=[1.0, 1.0], w=[1.0, 1.0], cost=[1.0])
    with pytest.raises(ValueError, match="self-loop"):
        Instance(n=2, p=[1.0, 1.0], w=[1.0, 1.0], edges=[(0, 0)])


def test_solution_properties() -> None:
    solution = Solution(
        order=[0],
        C=[2.0],
        Z=2.0,
        is_linear_extension=True,
        solver=SolverInfo(name="manual"),
    )
    assert solution.calendar_weeks == 2.0


def test_bench_cli(capsys) -> None:  # type: ignore[no-untyped-def]
    instance = random_instance(5, 1)
    validate_instance(instance)
    bench_main()
    captured = capsys.readouterr()
    assert "mean A* gap" in captured.out
