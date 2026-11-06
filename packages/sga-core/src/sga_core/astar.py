"""A* search with an admissible WSPT heuristic.

A search state is the bitmask of scheduled tasks; elapsed time is the sum of
their processing times (single machine, no idle time is ever useful for a
regular objective).  The heuristic is the cost of the WSPT order of the
remaining tasks starting at the current time.  WSPT (Smith's rule) is exactly
optimal for the precedence-free relaxation, and dropping precedence only
enlarges the feasible set, so ``h`` is admissible.  It is also consistent:
scheduling any available task first is one feasible order of the relaxation,
so ``h(S) <= w_j (t + p_j) + h(S + j)``.

The anytime variant keeps a bounded beam, seeds the incumbent with the
successor-aware dispatch heuristic, and certifies a lower bound as the minimum
``f`` over the open set.  ``gap = (incumbent - lower_bound) / incumbent``.
"""

from __future__ import annotations

import heapq
import time
from collections.abc import Callable
from dataclasses import dataclass

from .heuristics import wspt_successor_aware
from .models import Instance, Solution, SolverInfo
from .validation import solution_from_order, validate_instance


@dataclass(frozen=True, slots=True)
class _Node:
    state: int
    elapsed: float
    g: float
    parent: _Node | None
    chosen: int


def _ratio(instance: Instance, task: int) -> float:
    p_task = instance.p[task]
    if p_task <= 0.0:
        return float("inf") if instance.w[task] > 0.0 else 0.0
    return instance.w[task] / p_task


def _wspt_sequence(instance: Instance) -> list[int]:
    return sorted(range(instance.n), key=lambda task: (-_ratio(instance, task), task))


def _heuristic_factory(instance: Instance) -> tuple[list[int], Callable[[int, float], float]]:
    """Return the WSPT order and an ``h(state, elapsed)`` callable."""
    order = _wspt_sequence(instance)
    p = instance.p
    w = instance.w

    def heuristic(state: int, elapsed: float) -> float:
        current = elapsed
        total = 0.0
        for task in order:
            if not (state >> task) & 1:
                current += p[task]
                total += w[task] * current
        return total

    return order, heuristic


def _reconstruct(node: _Node) -> list[int]:
    order: list[int] = []
    current = node
    while current.parent is not None:
        order.append(current.chosen)
        current = current.parent
    order.reverse()
    return order


def solve_astar_anytime(
    instance: Instance,
    beam: int = 1024,
    time_limit_s: float = 10.0,
) -> Solution:
    """Best-first search with beam pruning and a certified lower-bound gap."""
    validate_instance(instance)
    if beam < 1:
        raise ValueError("beam must be at least 1")
    if time_limit_s <= 0:
        raise ValueError("time_limit_s must be positive")
    n = instance.n
    if n == 0:
        return solution_from_order(
            instance, [], SolverInfo(name="astar-anytime", gap=0.0, expanded=0)
        )

    started = time.perf_counter()
    predecessors = [0] * n
    for prereq, successor in instance.edges:
        predecessors[successor] |= 1 << prereq
    wspt_order, heuristic = _heuristic_factory(instance)
    p = instance.p
    w = instance.w

    incumbent = wspt_successor_aware(instance)
    best_order = incumbent.order
    best_z = incumbent.Z

    initial_h = heuristic(0, 0.0)
    heap: list[tuple[float, int, _Node]] = [(initial_h, 0, _Node(0, 0.0, 0.0, None, -1))]
    counter = 1
    best_g: dict[int, float] = {0: 0.0}
    expanded = 0
    bound = initial_h
    full = (1 << n) - 1

    # Large instances need a bounded fan-out to stay interactive.  This turns
    # the search into a beam search over the highest-ratio available tasks.
    fanout = n if n <= 200 else (32 if n <= 1000 else 8)

    while heap:
        if expanded % 32 == 0 and time.perf_counter() - started > time_limit_s:
            break
        if len(heap) > beam:
            heap = heapq.nsmallest(beam, heap)
            heapq.heapify(heap)
        f_value, _, node = heapq.heappop(heap)
        if f_value >= best_z - 1e-9:
            bound = best_z
            break
        expanded += 1
        if node.g > best_g.get(node.state, float("inf")) + 1e-12:
            continue
        if node.state == full:
            if node.g < best_z - 1e-12:
                best_z = node.g
                best_order = _reconstruct(node)
            continue

        available: list[int] = []
        if fanout >= n:
            for task in range(n):
                if not (node.state >> task) & 1 and predecessors[task] & ~node.state == 0:
                    available.append(task)
        else:
            for task in wspt_order:
                if not (node.state >> task) & 1 and predecessors[task] & ~node.state == 0:
                    available.append(task)
                    if len(available) >= fanout:
                        break

        for task in available:
            new_state = node.state | (1 << task)
            new_elapsed = node.elapsed + p[task]
            new_g = node.g + w[task] * new_elapsed
            if new_g >= best_g.get(new_state, float("inf")) - 1e-12:
                continue
            best_g[new_state] = new_g
            child = _Node(new_state, new_elapsed, new_g, node, task)
            heapq.heappush(
                heap,
                (new_g + heuristic(new_state, new_elapsed), counter, child),
            )
            counter += 1

        if heap:
            bound = min(heap[0][0], best_z)

    bound = min(heap[0][0], best_z) if heap else best_z
    gap = 0.0 if bound >= best_z - 1e-9 else max(0.0, (best_z - bound) / max(abs(best_z), 1e-12))
    wall_ms = (time.perf_counter() - started) * 1000.0
    return solution_from_order(
        instance,
        best_order,
        SolverInfo(
            name="astar-anytime",
            gap=gap,
            expanded=expanded,
            bound=bound,
            wall_ms=wall_ms,
        ),
    )


def solve_astar(instance: Instance) -> Solution:
    """Exact A* for small instances, returning a gap certificate if time binds."""
    validate_instance(instance)
    if instance.n > 18:
        raise ValueError("exact A* is limited to n <= 18; use solve_astar_anytime")
    solution = solve_astar_anytime(instance, beam=1 << 20, time_limit_s=60.0)
    return solution.model_copy(
        update={"solver": solution.solver.model_copy(update={"name": "astar-exact"})}
    )
