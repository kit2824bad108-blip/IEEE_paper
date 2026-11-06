from __future__ import annotations

import pytest
from sga_core import (
    Instance,
    best_plan_under_cap,
    calendar_objective,
    calendar_time,
    calendar_weeks,
    pareto_front,
    select_under_cap,
    solve_dp,
    variable_budget_map,
)


def cost_instance() -> Instance:
    return Instance(
        n=6,
        p=[2.0, 3.0, 4.0, 2.0, 5.0, 1.0],
        w=[0.9, 0.8, 0.7, 0.6, 0.5, 0.4],
        cost=[0.0, 10.0, 20.0, 0.0, 30.0, 5.0],
        edges=[(0, 1), (1, 2), (3, 4), (4, 5)],
    )


def test_constant_budget_is_linear_scaling() -> None:
    instance = cost_instance()
    solution = solve_dp(instance)
    weeks = calendar_weeks(solution.C, 8.0)
    assert calendar_objective(instance, weeks) == pytest.approx(solution.Z / 8.0)
    # Scaling by a positive constant cannot change the argmin.
    other = solve_dp(instance)
    assert calendar_objective(instance, calendar_weeks(other.C, 8.0)) == pytest.approx(
        other.Z / 8.0
    )


def test_calendar_time_is_monotone() -> None:
    budgets = [5.0, 5.0, 10.0]
    values = [calendar_time(value, budgets) for value in [0, 1, 5, 6, 10, 15, 25]]
    assert values == sorted(values)
    assert calendar_time(0, budgets) == 0.0


def test_variable_budget_map_matches_uniform_case() -> None:
    budgets = [4.0] * 5
    machine_times = [1.0, 4.0, 5.0, 8.0]
    mapped = variable_budget_map(machine_times, budgets)
    assert mapped == pytest.approx([0.25, 1.0, 1.25, 2.0])


def test_cost_cap_respects_budget_and_prerequisites() -> None:
    instance = cost_instance()
    point = select_under_cap(instance, 30.0)
    assert point.total_cost <= 30.0 + 1e-9
    selected = set(point.selected)
    for prereq, successor in instance.edges:
        if successor in selected:
            assert prereq in selected
    assert point.covered_weight <= 1.0


def test_zero_cap_keeps_zero_cost_closure() -> None:
    instance = cost_instance()
    point = select_under_cap(instance, 0.0)
    assert point.total_cost == 0.0
    assert set(point.selected) == {0, 3}


def test_large_cap_includes_everything() -> None:
    instance = cost_instance()
    point = select_under_cap(instance, 1_000.0)
    assert point.total_cost == sum(instance.costs)
    assert point.covered_weight == pytest.approx(1.0)
    assert set(point.selected) == set(range(instance.n))


def test_pareto_front_is_non_dominated() -> None:
    instance = cost_instance()
    front = pareto_front(instance, [0.0, 5.0, 15.0, 25.0, 40.0, 100.0], weekly_hours=6.0)
    assert front
    for index, point in enumerate(front):
        for other_index, other in enumerate(front):
            if index == other_index:
                continue
            assert not (
                other.total_cost <= point.total_cost
                and other.calendar_weeks <= point.calendar_weeks
                and other.covered_weight >= point.covered_weight
                and (
                    other.total_cost < point.total_cost
                    or other.calendar_weeks < point.calendar_weeks
                    or other.covered_weight > point.covered_weight
                )
            )


def test_best_plan_under_cap_is_feasible() -> None:
    instance = cost_instance()
    point, solution = best_plan_under_cap(instance, 15.0, weekly_hours=8.0)
    assert len(solution.order) == len(point.selected)
    assert solution.is_linear_extension
