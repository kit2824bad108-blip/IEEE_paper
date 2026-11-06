"""Budget-aware multi-objective planning (N5).

Calendar mapping
----------------
With a constant weekly budget ``B`` and a completion time ``C_j`` measured in
hours, ``weeks_j = C_j / B``.  Therefore the calendar objective is::

    Z_calendar = sum_j w_j * (C_j / B) = Z / B

so the order that minimizes ``Z`` also minimizes calendar time.  The same order
remains optimal; only the unit changes.  With variable weekly budgets the map
is the monotone piecewise-linear slot-filling function
:func:`calendar_time`.

Cost caps
---------
Every task in a complete roadmap is scheduled, so its total monetary cost is
constant and a cost cap would be vacuous.  The planner therefore treats the cap
as a *selection* budget: it includes prerequisite-closed, high-value task sets
until the cap is exhausted, then schedules the selected subset.  This is the
interpretation that makes N5 meaningful; it is recorded in the design notes.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import Instance, Solution
from .routing import solve


def calendar_weeks(completion: list[float], weekly_hours: float) -> list[float]:
    """Map machine completion hours to calendar weeks at constant budget."""
    if weekly_hours <= 0:
        raise ValueError("weekly_hours must be positive")
    return [value / weekly_hours for value in completion]


def calendar_objective(instance: Instance, weeks: list[float]) -> float:
    """Weighted calendar completion time."""
    return float(sum(instance.w[task] * weeks[task] for task in range(instance.n)))


def calendar_time(machine_time: float, weekly_budgets: list[float]) -> float:
    """Monotone piecewise-linear mapping under variable weekly budgets.

    ``weekly_budgets[i]`` is the capacity of calendar week ``i``.  Machine time
    fills each week in order; time beyond the supplied horizon continues at the
    last week's rate.  The function is non-decreasing in ``machine_time``.
    """
    if not weekly_budgets:
        raise ValueError("at least one weekly budget is required")
    if any(budget <= 0 for budget in weekly_budgets):
        raise ValueError("weekly budgets must be positive")
    if machine_time <= 0:
        return 0.0
    remaining = machine_time
    weeks = 0.0
    for budget in weekly_budgets:
        if remaining <= budget:
            return weeks + remaining / budget
        remaining -= budget
        weeks += 1.0
    return weeks + remaining / weekly_budgets[-1]


def variable_budget_map(machine_times: list[float], weekly_budgets: list[float]) -> list[float]:
    """Apply :func:`calendar_time` to each completion time."""
    return [calendar_time(value, weekly_budgets) for value in machine_times]


@dataclass(frozen=True)
class ParetoPoint:
    """One non-dominated trade-off point."""

    cost_cap: float
    total_cost: float
    Z: float
    calendar_weeks: float
    covered_weight: float
    selected: tuple[int, ...]
    order: tuple[int, ...]
    solver: str


def _predecessors(instance: Instance) -> list[set[int]]:
    predecessors: list[set[int]] = [set() for _ in range(instance.n)]
    for prereq, successor in instance.edges:
        predecessors[successor].add(prereq)
    return predecessors


def _closure(task: int, predecessors: list[set[int]]) -> set[int]:
    result = {task}
    stack = [task]
    while stack:
        current = stack.pop()
        for prereq in predecessors[current]:
            if prereq not in result:
                result.add(prereq)
                stack.append(prereq)
    return result


def _sub_instance(instance: Instance, selected: set[int]) -> tuple[Instance, list[int]]:
    remaining = [task for task in range(instance.n) if task in selected]
    index = {task: position for position, task in enumerate(remaining)}
    return (
        Instance(
            n=len(remaining),
            p=[instance.p[task] for task in remaining],
            w=[instance.w[task] for task in remaining],
            cost=[instance.costs[task] for task in remaining],
            edges=[
                (index[prereq], index[successor])
                for prereq, successor in instance.edges
                if prereq in index and successor in index
            ],
            meta={**instance.meta, "selected": remaining},
        ),
        remaining,
    )


def select_under_cap(instance: Instance, cost_cap: float, weekly_hours: float = 8.0) -> ParetoPoint:
    """Greedily select a prerequisite-closed subset under ``cost_cap`` and plan it."""
    if cost_cap < 0:
        raise ValueError("cost_cap must be non-negative")
    if weekly_hours <= 0:
        raise ValueError("weekly_hours must be positive")
    predecessors = _predecessors(instance)
    costs = instance.costs
    total_cost = 0.0
    selected: set[int] = set()

    def density(task: int) -> float:
        return instance.w[task] / (costs[task] + 1e-9)

    for task in sorted(range(instance.n), key=lambda item: (-density(item), item)):
        if task in selected:
            continue
        needed = _closure(task, predecessors) - selected
        added_cost = sum(costs[item] for item in needed)
        if total_cost + added_cost <= cost_cap + 1e-12:
            selected |= needed
            total_cost += added_cost

    sub, remaining = _sub_instance(instance, selected)
    covered = sum(instance.w[task] for task in remaining) / max(sum(instance.w), 1e-12)
    if sub.n == 0:
        return ParetoPoint(
            cost_cap=cost_cap,
            total_cost=total_cost,
            Z=0.0,
            calendar_weeks=0.0,
            covered_weight=0.0,
            selected=(),
            order=(),
            solver="empty",
        )
    solution = solve(sub, method="auto")
    order = [remaining[position] for position in solution.order]
    weeks = solution.C[solution.order[-1]] / weekly_hours if solution.order else 0.0
    return ParetoPoint(
        cost_cap=cost_cap,
        total_cost=total_cost,
        Z=solution.Z,
        calendar_weeks=weeks,
        covered_weight=covered,
        selected=tuple(sorted(remaining)),
        order=tuple(order),
        solver=solution.solver.name,
    )


def _dominates(left: ParetoPoint, right: ParetoPoint) -> bool:
    no_worse = (
        left.total_cost <= right.total_cost + 1e-12
        and left.calendar_weeks <= right.calendar_weeks + 1e-12
        and left.covered_weight >= right.covered_weight - 1e-12
    )
    strictly_better = (
        left.total_cost < right.total_cost - 1e-12
        or left.calendar_weeks < right.calendar_weeks - 1e-12
        or left.covered_weight > right.covered_weight + 1e-12
    )
    return no_worse and strictly_better


def pareto_front(
    instance: Instance,
    cost_grid: list[float],
    weekly_hours: float = 8.0,
) -> list[ParetoPoint]:
    """Epsilon-constraint sweep returning the non-dominated trade-off set."""
    caps = sorted({max(0.0, cap) for cap in cost_grid} | {sum(instance.costs)})
    candidates: list[ParetoPoint] = []
    seen: set[tuple[int, ...]] = set()
    for cap in caps:
        point = select_under_cap(instance, cap, weekly_hours)
        key = point.selected
        if key in seen:
            continue
        seen.add(key)
        candidates.append(point)
    front: list[ParetoPoint] = []
    for candidate in candidates:
        if any(_dominates(other, candidate) for other in candidates if other is not candidate):
            continue
        front.append(candidate)
    return sorted(front, key=lambda point: (point.total_cost, point.calendar_weeks))


def best_plan_under_cap(
    instance: Instance, cost_cap: float, weekly_hours: float = 8.0
) -> tuple[ParetoPoint, Solution]:
    """Select and solve under a cap, returning the point and its solution."""
    point = select_under_cap(instance, cost_cap, weekly_hours)
    sub, _ = _sub_instance(instance, set(point.selected))
    return point, solve(sub, method="auto")
