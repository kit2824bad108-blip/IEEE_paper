"""SkillGapAI optimization core.

Pure functions only: no I/O, no network, no web framework or database imports.
"""

from .astar import solve_astar, solve_astar_anytime
from .cpsat import solve_cpsat
from .dp import solve_dp
from .heuristics import random_topo, wspt_dispatch, wspt_lower_bound, wspt_successor_aware
from .models import Instance, Solution, SolverInfo
from .multiobjective import (
    ParetoPoint,
    best_plan_under_cap,
    calendar_objective,
    calendar_time,
    calendar_weeks,
    pareto_front,
    select_under_cap,
    variable_budget_map,
)
from .objective import (
    InvarianceReport,
    old_objective_invariance_check,
    random_topological_order,
    z_of_order,
)
from .replan import (
    DEFAULT_FAILURE_FACTOR,
    DEFAULT_REGRET_THRESHOLD,
    ReplanOutcome,
    compare_replans,
    kendall_tau,
    residual_instance,
    suffix_repair,
)
from .routing import (
    CPSAT_MAX_N,
    DEFAULT_ASTAR_BEAM,
    DEFAULT_ASTAR_TIME_LIMIT_S,
    DEFAULT_CPSAT_TIME_LIMIT_S,
    DP_MAX_N,
    solve,
)
from .validation import (
    build_dag,
    completion_times,
    is_linear_extension,
    solution_from_order,
    validate_instance,
    weighted_completion,
)

__all__ = [
    "CPSAT_MAX_N",
    "DEFAULT_ASTAR_BEAM",
    "DEFAULT_ASTAR_TIME_LIMIT_S",
    "DEFAULT_CPSAT_TIME_LIMIT_S",
    "DEFAULT_FAILURE_FACTOR",
    "DEFAULT_REGRET_THRESHOLD",
    "DP_MAX_N",
    "Instance",
    "InvarianceReport",
    "ParetoPoint",
    "ReplanOutcome",
    "Solution",
    "SolverInfo",
    "best_plan_under_cap",
    "build_dag",
    "calendar_objective",
    "calendar_time",
    "calendar_weeks",
    "compare_replans",
    "completion_times",
    "kendall_tau",
    "is_linear_extension",
    "old_objective_invariance_check",
    "pareto_front",
    "random_topo",
    "random_topological_order",
    "residual_instance",
    "select_under_cap",
    "solution_from_order",
    "solve",
    "solve_astar",
    "solve_astar_anytime",
    "solve_cpsat",
    "solve_dp",
    "suffix_repair",
    "validate_instance",
    "variable_budget_map",
    "weighted_completion",
    "wspt_dispatch",
    "wspt_lower_bound",
    "wspt_successor_aware",
    "z_of_order",
]
