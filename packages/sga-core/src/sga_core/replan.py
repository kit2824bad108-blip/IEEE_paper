"""Event-driven replanning (N4).

Completed tasks leave the instance.  Failed tasks inflate their duration by a
configurable factor (default 1.5).  Two strategies are compared:

* ``suffix_repair`` freezes the task already in progress and re-solves the
  remainder, so the learner is not yanked away from work they have started.
* ``full_replan`` may reorder everything not yet completed.

Regret is ``Z(repair) - Z(full)`` on the same residual instance, so it is
non-negative by construction.  Stability is Kendall's tau between the two
orders restricted to common tasks.  A re-plan is issued only when the relative
regret exceeds ``epsilon_r = 0.03``.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import Instance, Solution
from .routing import solve
from .validation import completion_times, solution_from_order, validate_instance

DEFAULT_FAILURE_FACTOR = 1.5
DEFAULT_REGRET_THRESHOLD = 0.03


def residual_instance(
    instance: Instance,
    completed: set[int] | None = None,
    failed: set[int] | None = None,
    *,
    failure_factor: float = DEFAULT_FAILURE_FACTOR,
) -> tuple[Instance, list[int]]:
    """Remove completed tasks, inflate failed durations and reindex.

    Returns the residual instance and ``source_indices`` such that residual
    task ``i`` is original task ``source_indices[i]``.
    """
    completed = completed or set()
    failed = failed or set()
    remaining = [task for task in range(instance.n) if task not in completed]
    index = {task: position for position, task in enumerate(remaining)}
    p = [
        instance.p[task] * (failure_factor if task in failed else 1.0)
        for task in remaining
    ]
    w = [instance.w[task] for task in remaining]
    cost = [instance.costs[task] for task in remaining]
    edges = [
        (index[prereq], index[successor])
        for prereq, successor in instance.edges
        if prereq in index and successor in index
    ]
    meta = {
        **instance.meta,
        "source_indices": remaining,
        "completed": sorted(completed),
        "failed": sorted(failed),
    }
    return Instance(n=len(remaining), p=p, w=w, cost=cost, edges=edges, meta=meta), remaining


def _order_z(instance: Instance, order: list[int]) -> float:
    completion = completion_times(instance, order)
    return float(sum(instance.w[task] * completion[task] for task in order))


def kendall_tau(left: list[int], right: list[int], common: set[int] | None = None) -> float:
    """Kendall's tau over the tasks present in both orders.

    Returns ``1.0`` for fewer than two common tasks (no evidence of
    instability).
    """
    common = common or (set(left) & set(right))
    filtered_left = [task for task in left if task in common]
    filtered_right = [task for task in right if task in common]
    if len(filtered_left) < 2:
        return 1.0
    position = {task: index for index, task in enumerate(filtered_right)}
    concordant = 0
    discordant = 0
    for first in range(len(filtered_left)):
        for second in range(first + 1, len(filtered_left)):
            a = filtered_left[first]
            b = filtered_left[second]
            if position[a] < position[b]:
                concordant += 1
            else:
                discordant += 1
    total = concordant + discordant
    return 1.0 if total == 0 else (concordant - discordant) / total


@dataclass(frozen=True)
class ReplanOutcome:
    """The comparison between suffix repair and full replan."""

    started: int | None
    repair_order: list[int]
    full_order: list[int]
    repair_z: float
    full_z: float
    regret: float
    relative_regret: float
    tau: float
    trigger: bool
    version_action: str
    residual_size: int


def _solve_rest(
    residual: Instance,
    source_indices: list[int],
    started_original: int | None,
    solver: str,
) -> tuple[list[int], float]:
    if residual.n == 0:
        return [], 0.0
    if started_original is None:
        solution = solve(residual, method=solver)
        return [source_indices[index] for index in solution.order], solution.Z
    started_position = source_indices.index(started_original)
    rest_indices = [i for i in range(residual.n) if i != started_position]
    remap = {residual_index: position for position, residual_index in enumerate(rest_indices)}
    rest = Instance(
        n=len(rest_indices),
        p=[residual.p[i] for i in rest_indices],
        w=[residual.w[i] for i in rest_indices],
        cost=[residual.costs[i] for i in rest_indices],
        edges=[
            (remap[a], remap[b])
            for a, b in residual.edges
            if a in remap and b in remap
        ],
        meta=residual.meta,
    )
    rest_solution = solve(rest, method=solver)
    residual_order = [started_position] + [rest_indices[i] for i in rest_solution.order]
    residual_solution = solution_from_order(residual, residual_order)
    return [source_indices[index] for index in residual_solution.order], residual_solution.Z


def compare_replans(
    instance: Instance,
    order: list[int],
    completed: set[int] | None = None,
    failed: set[int] | None = None,
    *,
    started: int | None = None,
    failure_factor: float = DEFAULT_FAILURE_FACTOR,
    threshold: float = DEFAULT_REGRET_THRESHOLD,
    solver: str = "auto",
) -> ReplanOutcome:
    """Compare suffix repair with full replan and decide whether to act."""
    validate_instance(instance)
    completed = completed or set()
    failed = failed or set()
    if started is None:
        started = next((task for task in order if task not in completed), None)
    if started in completed:
        started = None

    residual, source_indices = residual_instance(
        instance, completed, failed, failure_factor=failure_factor
    )
    full_solution = solve(residual, method=solver) if residual.n else None
    full_order = (
        [source_indices[index] for index in full_solution.order] if full_solution else []
    )
    full_z = full_solution.Z if full_solution else 0.0

    repair_order, repair_z = _solve_rest(residual, source_indices, started, solver)
    regret = max(0.0, repair_z - full_z)
    relative = regret / max(abs(full_z), 1e-12)
    common = set(repair_order) & set(full_order)
    tau = kendall_tau(repair_order, full_order, common)
    trigger = relative > threshold
    return ReplanOutcome(
        started=started,
        repair_order=repair_order,
        full_order=full_order,
        repair_z=repair_z,
        full_z=full_z,
        regret=regret,
        relative_regret=relative,
        tau=tau,
        trigger=trigger,
        version_action="suffix_repair" if trigger else "keep_current",
        residual_size=residual.n,
    )


def suffix_repair(
    instance: Instance,
    order: list[int],
    completed: set[int] | None = None,
    failed: set[int] | None = None,
    *,
    started: int | None = None,
    failure_factor: float = DEFAULT_FAILURE_FACTOR,
    solver: str = "auto",
) -> tuple[list[int], Solution | None]:
    """Convenience wrapper returning the repaired order and residual solution."""
    outcome = compare_replans(
        instance,
        order,
        completed,
        failed,
        started=started,
        failure_factor=failure_factor,
        threshold=0.0,
        solver=solver,
    )
    residual, source_indices = residual_instance(
        instance, completed, failed, failure_factor=failure_factor
    )
    if residual.n == 0:
        return outcome.repair_order, None
    local_order = [source_indices.index(task) for task in outcome.repair_order]
    return outcome.repair_order, solution_from_order(residual, local_order)
