"""Exact subset dynamic programming for ``1|prec|sum w C``.

Recurrence
----------
Let ``W(S) = sum_{j in S} w_j`` and ``sources(S) = {j in S : pred(j) & S = 0}``.
If task ``j`` is scheduled first inside ``S``, every task in ``S`` completes
``p_j`` later than in the residual schedule, so it contributes exactly
``p_j * W(S)``.  Therefore::

    f(empty) = 0
    f(S)     = min_{j in sources(S)} [ f(S \\ {j}) + p_j * W(S) ]

The optimal order is recovered by backtracking over the chosen first task.

Complexity: ``O(n * 2^n)`` time and ``O(2^n)`` memory.  The public entry point
is :func:`solve_dp`, which returns a :class:`~sga_core.models.Solution` with
``solver.name == "dp-exact"`` and ``gap == 0.0``.
"""

from __future__ import annotations

from .models import Instance, Solution, SolverInfo
from .validation import solution_from_order, validate_instance


def solve_dp(instance: Instance) -> Solution:
    """Solve the instance exactly for ``n <= 18`` (hard cap documented in routing)."""
    validate_instance(instance)
    if instance.n > 18:
        raise ValueError("subset DP is limited to n <= 18")
    n = instance.n
    if n == 0:
        return solution_from_order(instance, [], SolverInfo(name="dp-exact", gap=0.0))

    p = instance.p
    w = instance.w
    predecessors = [0] * n
    for prereq, successor in instance.edges:
        predecessors[successor] |= 1 << prereq

    size = 1 << n
    weight_sum = [0.0] * size
    for state in range(1, size):
        low_bit = state & -state
        task = low_bit.bit_length() - 1
        weight_sum[state] = weight_sum[state ^ low_bit] + w[task]

    infinity = float("inf")
    f = [infinity] * size
    choice = [-1] * size
    f[0] = 0.0

    # Removing a task always produces a numerically smaller mask, so ascending
    # mask order is a valid topological order for the recurrence.
    for state in range(1, size):
        total_weight = weight_sum[state]
        best = infinity
        best_task = -1
        remaining = state
        while remaining:
            low_bit = remaining & -remaining
            task = low_bit.bit_length() - 1
            remaining ^= low_bit
            if predecessors[task] & state:
                continue
            candidate = f[state ^ low_bit] + p[task] * total_weight
            if candidate < best - 1e-12:
                best = candidate
                best_task = task
        f[state] = best
        choice[state] = best_task

    full = size - 1
    if f[full] == infinity:
        raise ValueError("no feasible linear extension exists")

    order: list[int] = []
    state = full
    while state:
        task = choice[state]
        if task < 0:
            raise RuntimeError("DP backtracking failed")
        order.append(task)
        state ^= 1 << task

    return solution_from_order(
        instance,
        order,
        SolverInfo(name="dp-exact", gap=0.0, expanded=size, bound=f[full]),
    )
