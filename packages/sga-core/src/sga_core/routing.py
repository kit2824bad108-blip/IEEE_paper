"""Solver routing.

Production code calls :func:`solve`; callers never pick solvers by hand.  The
thresholds are module constants so experiments can override them deliberately.
"""

from __future__ import annotations

from .astar import solve_astar, solve_astar_anytime
from .cpsat import solve_cpsat
from .dp import solve_dp
from .models import Instance, Solution
from .validation import validate_instance

DP_MAX_N = 18
CPSAT_MAX_N = 50
DEFAULT_CPSAT_TIME_LIMIT_S = 30.0
DEFAULT_ASTAR_TIME_LIMIT_S = 10.0
DEFAULT_ASTAR_BEAM = 1024


def solve(
    instance: Instance,
    method: str = "auto",
    *,
    cpsat_time_limit_s: float = DEFAULT_CPSAT_TIME_LIMIT_S,
    astar_time_limit_s: float = DEFAULT_ASTAR_TIME_LIMIT_S,
    beam: int = DEFAULT_ASTAR_BEAM,
) -> Solution:
    """Solve ``instance`` with the requested policy (``auto`` by default).

    ``auto`` routes ``n <= 18`` to exact subset DP, ``n <= 50`` to CP-SAT, and
    everything larger to the anytime A*.
    """
    validate_instance(instance)
    normalized = method.lower().replace("_", "-")
    if normalized == "auto":
        if instance.n <= DP_MAX_N:
            normalized = "dp-exact"
        elif instance.n <= CPSAT_MAX_N:
            normalized = "cpsat"
        else:
            normalized = "astar-anytime"

    if normalized in {"dp", "dp-exact"}:
        return solve_dp(instance)
    if normalized in {"cpsat", "cp-sat"}:
        return solve_cpsat(instance, time_limit_s=cpsat_time_limit_s)
    if normalized in {"astar", "a-star", "astar-exact"}:
        return solve_astar(instance)
    if normalized in {"astar-anytime", "anytime"}:
        return solve_astar_anytime(instance, beam=beam, time_limit_s=astar_time_limit_s)
    raise ValueError(f"unknown solver method: {method!r}")
