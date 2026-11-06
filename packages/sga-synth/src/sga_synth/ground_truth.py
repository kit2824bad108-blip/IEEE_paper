"""Exact ground truth for small instances, shipped as ``answers.parquet``."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from sga_core import Instance, solve_dp

MAX_GROUND_TRUTH_N = 18


def ground_truth(instance: Instance) -> dict[str, object]:
    """Solve one instance exactly and return a parquet-friendly row."""
    if instance.n > MAX_GROUND_TRUTH_N:
        raise ValueError(f"ground truth is limited to n <= {MAX_GROUND_TRUTH_N}")
    solution = solve_dp(instance)
    return {
        "sha256_id": instance.meta.get("sha256_id", ""),
        "family": instance.meta.get("family", ""),
        "n": instance.n,
        "Z": solution.Z,
        "order": solution.order,
        "seed": instance.meta.get("seed", -1),
    }


def write_answers(instances: list[Instance], path: Path) -> int:
    """Write exact answers for every instance with n <= 18; return the count."""
    rows = [ground_truth(instance) for instance in instances if instance.n <= MAX_GROUND_TRUTH_N]
    frame = pd.DataFrame(rows)
    if frame.empty:
        frame = pd.DataFrame(columns=["sha256_id", "family", "n", "Z", "order", "seed"])
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(path, index=False)
    return len(rows)
