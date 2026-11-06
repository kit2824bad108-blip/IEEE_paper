"""CP-SAT model for ``1|prec|sum w C``.

Integer start variables ``S_j >= 0`` and intervals ``[S_j, S_j + p_j]`` on one
machine (``AddNoOverlap``) enforce the disjunctive constraint.  Precedence is
``S_j + p_j <= S_k`` for every edge ``j -> k``.  The objective is
``sum_j w_j * (S_j + p_j)``.

CP-SAT is integer-only, so durations are scaled by 1,000 (milli-hours) and
weights by 1,000,000; the resulting objective is divided back by 1e9.  When the
time limit binds, the solver returns a bound-based gap rather than silently
presenting a suboptimal order as exact.
"""

from __future__ import annotations

from ortools.sat.python import cp_model

from .models import Instance, Solution, SolverInfo
from .validation import solution_from_order, validate_instance

_DURATION_SCALE = 1_000
_WEIGHT_SCALE = 1_000_000
_OBJECTIVE_SCALE = float(_DURATION_SCALE * _WEIGHT_SCALE)


def solve_cpsat(instance: Instance, time_limit_s: float = 30.0) -> Solution:
    """Solve exactly for ``n <= 50``; return a certified gap if time expires."""
    validate_instance(instance)
    if instance.n > 50:
        raise ValueError("CP-SAT is limited to n <= 50")
    if instance.n == 0:
        return solution_from_order(instance, [], SolverInfo(name="cpsat", gap=0.0))
    if time_limit_s <= 0:
        raise ValueError("time_limit_s must be positive")

    n = instance.n
    durations = [max(0, round(value * _DURATION_SCALE)) for value in instance.p]
    weights = [max(0, round(value * _WEIGHT_SCALE)) for value in instance.w]
    horizon = sum(durations)

    model = cp_model.CpModel()
    starts = [model.NewIntVar(0, horizon, f"start_{j}") for j in range(n)]
    ends = [model.NewIntVar(0, horizon, f"end_{j}") for j in range(n)]
    intervals = [
        model.NewIntervalVar(starts[j], durations[j], ends[j], f"task_{j}") for j in range(n)
    ]
    model.AddNoOverlap(intervals)
    for prereq, successor in instance.edges:
        model.Add(starts[successor] >= ends[prereq])
    model.Minimize(sum(weights[j] * ends[j] for j in range(n)))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(time_limit_s)
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 0
    status = solver.Solve(model)

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError(
            f"CP-SAT found no feasible schedule (status={solver.StatusName(status)})"
        )

    order = sorted(range(n), key=lambda task: (solver.Value(starts[task]), task))
    solution = solution_from_order(instance, order)

    if status == cp_model.OPTIMAL:
        gap = 0.0
        bound = solution.Z
    else:
        scaled_bound = float(solver.BestObjectiveBound()) / _OBJECTIVE_SCALE
        bound = min(scaled_bound, solution.Z)
        gap = max(0.0, (solution.Z - bound) / max(abs(solution.Z), 1e-12))

    return solution.model_copy(
        update={
            "solver": SolverInfo(
                name="cpsat",
                gap=gap,
                expanded=int(solver.NumBranches()),
                bound=bound,
            )
        }
    )
