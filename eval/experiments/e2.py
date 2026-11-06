"""E2: anytime scalability and quality after the time limit."""

from __future__ import annotations

import time
import tracemalloc
from pathlib import Path
from typing import Any

import numpy as np
from matplotlib import pyplot as plt
from sga_core import solve_astar_anytime, wspt_lower_bound
from sga_synth import GenerationConfig, generate

from eval.figures import MUTED, PALETTE, save, style_axes
from eval.runner import ExperimentResult
from eval.stats import bootstrap_ci


def run(config: dict[str, Any], seed: int) -> ExperimentResult:
    rows: list[dict[str, Any]] = []
    beam = int(config.get("beam", 1024))
    time_limit = float(config.get("time_limit_s", 5.0))
    repeats = int(config.get("repeats", 2))
    families = list(config["families"])

    for n in sorted(config["n_values"]):
        for family in families:
            for repeat in range(repeats):
                instance = generate(
                    GenerationConfig(
                        family=family,
                        n=int(n),
                        rho=float(config.get("rho", 0.25)),
                        rho_wp=float(config.get("rho_wp", 0.0)),
                        seed=seed * 100_000 + int(n) * 100 + repeat,
                    )
                )
                bench = int(config.get("memory_n", 60))
                if n <= bench:
                    tracemalloc.start()
                    started = time.perf_counter()
                    solution = solve_astar_anytime(
                        instance, beam=beam, time_limit_s=time_limit
                    )
                    wall_s = time.perf_counter() - started
                    _, peak = tracemalloc.get_traced_memory()
                    tracemalloc.stop()
                    memory_mb = peak / (1024 * 1024)
                else:
                    started = time.perf_counter()
                    solution = solve_astar_anytime(
                        instance, beam=beam, time_limit_s=time_limit
                    )
                    wall_s = time.perf_counter() - started
                    memory_mb = float("nan")
                bound = wspt_lower_bound(instance)
                gap_vs_bound = (solution.Z - bound) / max(abs(bound), 1e-12)
                rows.append(
                    {
                        "n": int(n),
                        "family": family,
                        "repeat": repeat,
                        "Z": solution.Z,
                        "lower_bound": bound,
                        "gap_vs_bound": gap_vs_bound,
                        "certified_gap": solution.solver.gap,
                        "wall_s": wall_s,
                        "wall_ms": wall_s * 1000.0,
                        "timed_out": wall_s >= time_limit * 0.95,
                        "memory_mb": None if np.isnan(memory_mb) else memory_mb,
                    }
                )

    summary: dict[str, Any] = {"by_n": {}}
    for n in sorted({row["n"] for row in rows}):
        subset = [row for row in rows if row["n"] == n]
        latencies = [row["wall_ms"] for row in subset]
        gaps = [row["gap_vs_bound"] for row in subset]
        summary["by_n"][str(n)] = {
            "mean_wall_ms": float(np.mean(latencies)),
            "p95_wall_ms": float(np.percentile(latencies, 95)),
            "mean_gap_vs_bound": float(np.mean(gaps)),
            "timed_out_pct": float(np.mean([row["timed_out"] for row in subset])),
            "mean_memory_mb": float(
                np.nanmean([row["memory_mb"] for row in subset if row["memory_mb"] is not None])
            )
            if any(row["memory_mb"] is not None for row in subset)
            else None,
        }
    summary["p95_latency_ci"] = bootstrap_ci(
        [row["wall_ms"] for row in rows], statistic=lambda sample: float(np.percentile(sample, 95))
    )
    summary["largest_n"] = max(row["n"] for row in rows)

    return ExperimentResult(rows=rows, figure=_figure, summary=summary)


def _figure(path: Path, rows: list[dict[str, Any]], config: dict[str, Any]) -> None:
    families = sorted({row["family"] for row in rows})
    ns = sorted({row["n"] for row in rows})
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.4, 4.1))

    for index, family in enumerate(families):
        xs, ys = [], []
        for n in ns:
            values = [row["wall_ms"] for row in rows if row["n"] == n and row["family"] == family]
            if values:
                xs.append(n)
                ys.append(float(np.median(values)))
        left.plot(xs, ys, marker="o", linewidth=1.8, color=PALETTE[index % len(PALETTE)], label=family)
        left.fill_between(
            xs,
            [max(0.01, v * 0.8) for v in ys],
            [v * 1.2 for v in ys],
            color=PALETTE[index % len(PALETTE)],
            alpha=0.12,
        )
    left.set_xscale("log", base=2)
    left.set_yscale("log")
    left.set_xlabel("Number of skills n")
    left.set_ylabel("Wall time (ms)")
    left.set_title("Anytime budget spent per instance")
    left.legend(frameon=False, fontsize=8)
    style_axes(left)

    for index, family in enumerate(families):
        xs, ys = [], []
        for n in ns:
            values = [row["gap_vs_bound"] for row in rows if row["n"] == n and row["family"] == family]
            if values:
                xs.append(n)
                ys.append(float(np.median(values)) * 100)
        right.plot(xs, ys, marker="s", linewidth=1.8, color=PALETTE[index % len(PALETTE)], label=family)
    right.set_xscale("log", base=2)
    right.set_xlabel("Number of skills n")
    right.set_ylabel("Gap to lower bound (%)")
    right.set_title("Quality at the time limit")
    right.axhline(0, color=MUTED, linewidth=0.8)
    style_axes(right)
    right.annotate(
        f"time limit {config.get('time_limit_s', 5)} s · beam {config.get('beam', 1024)}",
        xy=(0.99, 0.96),
        xycoords="axes fraction",
        ha="right",
        va="top",
        fontsize=8,
        color=MUTED,
    )
    save(fig, path)
