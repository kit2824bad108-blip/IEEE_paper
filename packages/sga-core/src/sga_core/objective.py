"""The order-sensitive objective and the executable refutation of the old one.

The original manuscript scored a roadmap by ``sum_j p_j``.  That quantity is
identical for every ordering of the same skill set, so the search had nothing
to optimise.  :func:`old_objective_invariance_check` samples topological orders
and returns both variances: the old objective's is exactly ``0.0`` by
construction, while ``Z = sum_j w_j C_j`` varies whenever weights are
heterogeneous.
"""

from __future__ import annotations

import random
import statistics
from dataclasses import dataclass

from .models import Instance
from .validation import completion_times, solution_from_order, validate_instance


@dataclass(frozen=True)
class InvarianceReport:
    """Variance of the old and new objectives across sampled orders."""

    k_orders: int
    old_variance: float
    new_variance: float
    old_value: float
    min_new: float
    max_new: float


def z_of_order(instance: Instance, order: list[int]) -> float:
    """Recompute ``Z`` for ``order`` without constructing a ``Solution``."""
    completion = completion_times(instance, order)
    return float(sum(instance.w[task] * completion[task] for task in order))


def random_topological_order(instance: Instance, seed: int) -> list[int]:
    """One seeded random topological order (uniform over available choices)."""
    rng = random.Random(seed)
    indegree = [0] * instance.n
    successors: list[list[int]] = [[] for _ in range(instance.n)]
    for prereq, successor in instance.edges:
        indegree[successor] += 1
        successors[prereq].append(successor)
    available = [task for task in range(instance.n) if indegree[task] == 0]
    order: list[int] = []
    while available:
        index = rng.randrange(len(available))
        task = available.pop(index)
        order.append(task)
        for successor in successors[task]:
            indegree[successor] -= 1
            if indegree[successor] == 0:
                available.append(successor)
    if len(order) != instance.n:
        raise ValueError("instance is not acyclic")
    return order


def old_objective_invariance_check(
    instance: Instance,
    k_orders: int = 1_000,
    seed: int = 0,
) -> InvarianceReport:
    """Refute ``Z_old = sum_j p_j`` by sampling ``k_orders`` linear extensions.

    The old value is the same float for every order, so its population
    variance is exactly ``0.0``.  The new objective is recomputed through
    :func:`~sga_core.validation.solution_from_order`, so its variance is the
    real spread of weighted completion times.
    """
    if k_orders < 2:
        raise ValueError("at least two orders are required to compute variance")
    validate_instance(instance)
    old_value = float(sum(instance.p))
    old_values: list[float] = []
    new_values: list[float] = []
    for index in range(k_orders):
        order = random_topological_order(instance, seed + index)
        old_values.append(float(sum(instance.p[task] for task in order)))
        solution = solution_from_order(instance, order)
        new_values.append(solution.Z)
    return InvarianceReport(
        k_orders=k_orders,
        old_variance=float(statistics.pvariance(old_values)),
        new_variance=float(statistics.pvariance(new_values)),
        old_value=old_value,
        min_new=min(new_values),
        max_new=max(new_values),
    )
