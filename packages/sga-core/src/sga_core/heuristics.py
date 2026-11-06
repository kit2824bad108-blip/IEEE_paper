"""Fast dispatch heuristics used as baselines and A* warm starts.

All three return a :class:`~sga_core.models.Solution` whose ``Z`` is recomputed
by :func:`~sga_core.validation.solution_from_order`.
"""

from __future__ import annotations

import networkx as nx

from .models import Instance, Solution, SolverInfo
from .objective import random_topological_order
from .validation import solution_from_order, validate_instance


def _predecessors(instance: Instance) -> list[list[int]]:
    predecessors: list[list[int]] = [[] for _ in range(instance.n)]
    for prereq, successor in instance.edges:
        predecessors[successor].append(prereq)
    return predecessors


def _ratio(instance: Instance, task: int) -> float:
    p_task = instance.p[task]
    if p_task <= 0.0:
        return float("inf") if instance.w[task] > 0.0 else 0.0
    return instance.w[task] / p_task


def _available(instance: Instance, predecessors: list[list[int]], scheduled: set[int]) -> list[int]:
    return [
        task
        for task in range(instance.n)
        if task not in scheduled and all(prereq in scheduled for prereq in predecessors[task])
    ]


def wspt_dispatch(instance: Instance) -> Solution:
    """Smith's rule: repeatedly schedule the available task with max ``w/p``."""
    validate_instance(instance)
    predecessors = _predecessors(instance)
    scheduled: set[int] = set()
    order: list[int] = []
    while len(order) < instance.n:
        available = _available(instance, predecessors, scheduled)
        if not available:
            raise ValueError("no available task; the instance is not acyclic")
        task = min(available, key=lambda j: (-_ratio(instance, j), j))
        order.append(task)
        scheduled.add(task)
    return solution_from_order(
        instance,
        order,
        SolverInfo(name="wspt", gap=0.0, expanded=instance.n),
    )


def wspt_successor_aware(instance: Instance) -> Solution:
    """WSPT with ties broken by successor-weight potential.

    ``Phi_j = w_j + sum(w_k for k a transitive successor of j)``.  This keeps
    high-value downstream chains moving without sacrificing the primary WSPT
    ordering.
    """
    validate_instance(instance)
    dag = nx.DiGraph()
    dag.add_nodes_from(range(instance.n))
    dag.add_edges_from(instance.edges)
    phi = [
        instance.w[task] + sum(instance.w[other] for other in nx.descendants(dag, task))
        for task in range(instance.n)
    ]
    predecessors = _predecessors(instance)
    scheduled: set[int] = set()
    order: list[int] = []
    while len(order) < instance.n:
        available = _available(instance, predecessors, scheduled)
        if not available:
            raise ValueError("no available task; the instance is not acyclic")
        task = min(available, key=lambda j: (-_ratio(instance, j), -phi[j], j))
        order.append(task)
        scheduled.add(task)
    return solution_from_order(
        instance,
        order,
        SolverInfo(name="wspt-successor", gap=0.0, expanded=instance.n),
    )


def wspt_lower_bound(instance: Instance) -> float:
    """Optimal objective of the precedence-free relaxation (Smith's rule).

    Dropping precedence only enlarges the feasible set, so this value is a
    lower bound on every feasible roadmap's ``Z``.
    """
    validate_instance(instance)
    order = sorted(range(instance.n), key=lambda task: (-_ratio(instance, task), task))
    elapsed = 0.0
    total = 0.0
    for task in order:
        elapsed += instance.p[task]
        total += instance.w[task] * elapsed
    return float(total)


def random_topo(instance: Instance, seed: int = 0) -> Solution:
    """A seeded random topological order, the lower anchor of the comparison."""
    validate_instance(instance)
    order = random_topological_order(instance, seed)
    return solution_from_order(
        instance,
        order,
        SolverInfo(name="random-topo", gap=0.0, expanded=instance.n),
    )
