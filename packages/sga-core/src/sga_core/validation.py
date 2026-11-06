"""Validation and objective recomputation.

Every solver funnels its order through :func:`solution_from_order`.  The
function recomputes completion times and ``Z`` from scratch and rejects any
order that is not a linear extension of the prerequisite DAG.  This removes a
whole class of silent bookkeeping bugs: a solver may be clever, but it cannot
report a number that its own order does not produce.
"""

from __future__ import annotations

import networkx as nx

from .models import Instance, Solution, SolverInfo


def build_dag(instance: Instance) -> nx.DiGraph:
    """Return the precedence DAG as a NetworkX ``DiGraph``."""
    dag: nx.DiGraph = nx.DiGraph()
    dag.add_nodes_from(range(instance.n))
    dag.add_edges_from(instance.edges)
    return dag


def validate_instance(instance: Instance) -> None:
    """Validate structural and acyclicity constraints.

    Pydantic already checks shapes and non-negativity.  This function adds the
    graph-level check and raises ``ValueError`` with the offending cycle.
    """
    dag = build_dag(instance)
    if not nx.is_directed_acyclic_graph(dag):
        cycle = nx.find_cycle(dag)
        raise ValueError(f"precedence graph contains a cycle: {cycle}")


def is_linear_extension(instance: Instance, order: list[int]) -> bool:
    """Whether ``order`` is a permutation satisfying every precedence edge."""
    if len(order) != instance.n or sorted(order) != list(range(instance.n)):
        return False
    position = {task: index for index, task in enumerate(order)}
    return all(position[prereq] < position[successor] for prereq, successor in instance.edges)


def completion_times(instance: Instance, order: list[int]) -> list[float]:
    """Completion time of each task under the contiguous order ``order``."""
    completion = [0.0] * instance.n
    elapsed = 0.0
    for task in order:
        elapsed += instance.p[task]
        completion[task] = elapsed
    return completion


def weighted_completion(instance: Instance, order: list[int]) -> float:
    """``Z(order) = sum_j w_j * C_j`` recomputed from the order."""
    completion = completion_times(instance, order)
    return float(sum(instance.w[task] * completion[task] for task in order))


def solution_from_order(
    instance: Instance,
    order: list[int],
    solver: SolverInfo | None = None,
) -> Solution:
    """Build a :class:`Solution`, recomputing ``C`` and ``Z`` from ``order``.

    Raises
    ------
    ValueError
        If ``order`` is not a linear extension of the prerequisite DAG.
    """
    if len(order) != instance.n or sorted(order) != list(range(instance.n)):
        raise ValueError("order must be a permutation of 0..n-1")
    if not is_linear_extension(instance, order):
        raise ValueError("order is not a linear extension of the prerequisite DAG")
    completion = completion_times(instance, order)
    z_value = float(sum(instance.w[task] * completion[task] for task in order))
    return Solution(
        order=list(order),
        C=completion,
        Z=z_value,
        is_linear_extension=True,
        solver=solver or SolverInfo(name="manual"),
    )
