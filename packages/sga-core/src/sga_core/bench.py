"""Small deterministic benchmark: ``python -m sga_core.bench``.

The table is a smoke test, not a paper result.  It compares exact DP, exact
A*, WSPT dispatch and the anytime variant on n = 14 random DAGs and prints the
relative gap to the DP optimum.
"""

from __future__ import annotations

import random
import statistics

from .astar import solve_astar_anytime
from .dp import solve_dp
from .heuristics import wspt_dispatch, wspt_successor_aware
from .models import Instance


def random_instance(n: int, seed: int) -> Instance:
    """A seeded random-permutation DAG with heterogeneous weights."""
    rng = random.Random(seed)
    permutation = list(range(n))
    rng.shuffle(permutation)
    edges: list[tuple[int, int]] = []
    for left in range(n):
        for right in range(left + 1, n):
            if rng.random() < 0.18:
                edges.append((permutation[left], permutation[right]))
    p = [round(rng.uniform(1.0, 20.0), 1) for _ in range(n)]
    w = [round(rng.uniform(0.1, 1.0), 2) for _ in range(n)]
    return Instance(n=n, p=p, w=w, edges=edges, meta={"family": "random", "seed": seed})


def _gap(solution_z: float, optimum_z: float) -> float:
    return 0.0 if optimum_z <= 0 else (solution_z - optimum_z) / optimum_z


def main() -> None:
    """Print the n = 14 gap table."""
    rows: list[tuple[float, float, float, float]] = []
    for seed in range(5):
        instance = random_instance(14, seed)
        optimum = solve_dp(instance)
        exact_astar = solve_astar_anytime(instance, beam=1 << 20, time_limit_s=30.0)
        greedy = wspt_dispatch(instance)
        successor = wspt_successor_aware(instance)
        rows.append(
            (
                _gap(exact_astar.Z, optimum.Z),
                _gap(greedy.Z, optimum.Z),
                _gap(successor.Z, optimum.Z),
                max(0.0, exact_astar.solver.gap),
            )
        )

    print("n = 14, 5 random DAGs, gap to exact DP")
    print(f"{'A*':>10} {'WSPT':>10} {'WSPT+succ':>12} {'A* cert.':>12}")
    for row in rows:
        print(f"{row[0]:>10.4%} {row[1]:>10.4%} {row[2]:>12.4%} {row[3]:>12.4%}")
    print(
        "mean A* gap: "
        f"{statistics.fmean(row[0] for row in rows):.4%} | "
        "mean WSPT gap: "
        f"{statistics.fmean(row[1] for row in rows):.4%}"
    )


if __name__ == "__main__":
    main()
