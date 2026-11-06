"""E1: optimality gap of heuristics against exact DP."""

from __future__ import annotations

import time
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any, cast

import numpy as np
from matplotlib import pyplot as plt
from sga_core import (
    Solution,
    solve_astar_anytime,
    solve_dp,
    wspt_dispatch,
    wspt_successor_aware,
)
from sga_synth import GenerationConfig, generate

from eval.figures import MUTED, PALETTE, save, style_axes
from eval.runner import ExperimentResult
from eval.stats import holm_bonferroni, paired_summary


def _configs(config: dict[str, Any]) -> list[tuple[int, str, float]]:
    n_values = list(config["n_values"])
    families = list(config["families"])
    correlations = list(config["rho_wp"])
    if "instances_per_cell" in config:
        return [
            (n, family, correlation)
            for n in n_values
            for family in families
            for correlation in correlations
            for _ in range(int(config["instances_per_cell"]))
        ]
    count = int(config.get("count", 50))
    return [
        (
            n_values[index % len(n_values)],
            families[(index // len(n_values)) % len(families)],
            correlations[(index // (len(n_values) * len(families))) % len(correlations)],
        )
        for index in range(count)
    ]


def run(config: dict[str, Any], seed: int) -> ExperimentResult:
    rows: list[dict[str, Any]] = []
    beam = int(config.get("beam", 1024))
    time_limit = float(config.get("time_limit_s", 5.0))
    cells = _configs(config)

    for index, (n, family, rho_wp) in enumerate(cells):
        instance = generate(
            GenerationConfig(
                family=family,
                n=n,
                rho=float(config.get("rho", 0.25)),
                rho_wp=rho_wp,
                seed=seed * 100_000 + index,
            )
        )
        optimum = solve_dp(instance)
        identifier = str(instance.meta["sha256_id"])
        methods: list[tuple[str, Callable[[], Solution]]] = [
            ("wspt", partial(wspt_dispatch, instance)),
            ("wspt-successor", partial(wspt_successor_aware, instance)),
            (
                "astar-anytime",
                partial(solve_astar_anytime, instance, beam=beam, time_limit_s=time_limit),
            ),
        ]
        for method_name, function in methods:
            started = time.perf_counter()
            solution = function()
            wall_ms = (time.perf_counter() - started) * 1000.0
            gap = (solution.Z - optimum.Z) / max(abs(optimum.Z), 1e-12)
            rows.append(
                {
                    "instance_id": identifier,
                    "family": family,
                    "n": n,
                    "rho_wp": rho_wp,
                    "method": method_name,
                    "Z": solution.Z,
                    "optimum_Z": optimum.Z,
                    "gap": max(0.0, gap),
                    "solver_certificate": solution.solver.gap,
                    "proven_optimal": solution.solver.gap <= 1e-9,
                    "wall_ms": wall_ms,
                }
            )

    summary: dict[str, Any] = {}
    method_names = ["wspt", "wspt-successor", "astar-anytime"]
    for method_name in method_names:
        gaps = [row["gap"] for row in rows if row["method"] == method_name]
        summary[method_name] = {
            "mean_gap": float(np.mean(gaps)),
            "median_gap": float(np.median(gaps)),
            "p95_gap": float(np.percentile(gaps, 95)),
            "proven_optimal_pct": float(
                np.mean([row["proven_optimal"] for row in rows if row["method"] == method_name])
            ),
            "mean_wall_ms": float(
                np.mean([row["wall_ms"] for row in rows if row["method"] == method_name])
            ),
        }

    by_instance: dict[str, dict[str, float]] = {}
    for row in rows:
        by_instance.setdefault(row["instance_id"], {})[row["method"]] = row["gap"]
    comparisons = [
        paired_summary(
            [values["astar-anytime"] for values in by_instance.values()],
            [values["wspt"] for values in by_instance.values()],
            "astar vs wspt",
        ),
        paired_summary(
            [values["astar-anytime"] for values in by_instance.values()],
            [values["wspt-successor"] for values in by_instance.values()],
            "astar vs wspt-successor",
        ),
    ]
    adjusted = holm_bonferroni(
        [cast(float, item["wilcoxon_p"]) for item in comparisons]
    )
    for item, p_value in zip(comparisons, adjusted, strict=False):
        item["holm_p"] = p_value
    summary["comparisons"] = comparisons

    return ExperimentResult(rows=rows, figure=_figure, summary=summary)


def _figure(path: Path, rows: list[dict[str, Any]], config: dict[str, Any]) -> None:
    methods = ["wspt", "wspt-successor", "astar-anytime"]
    data = [
        [max(1e-12, row["gap"]) * 100 for row in rows if row["method"] == method]
        for method in methods
    ]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    box = ax.boxplot(data, tick_labels=methods, patch_artist=True, widths=0.55)
    for index, patch in enumerate(box["boxes"]):
        patch.set_facecolor(PALETTE[index % len(PALETTE)])
        patch.set_alpha(0.35)
        patch.set_edgecolor(PALETTE[index % len(PALETTE)])
    for index, median in enumerate(box["medians"]):
        median.set_color(PALETTE[index % len(PALETTE)])
        median.set_linewidth(2)
    ax.set_yscale("symlog", linthresh=0.01)
    ax.set_ylabel("Optimality gap vs exact DP (%)")
    ax.set_title(f"E1 · {len(rows) // len(methods)} instances · demo" if config.get("name") == "demo" else "E1 · optimality gap")
    ax.axhline(0, color=MUTED, linewidth=0.8)
    style_axes(ax)
    ax.annotate(
        "lower is better",
        xy=(0.99, 0.04),
        xycoords="axes fraction",
        ha="right",
        fontsize=8,
        color=MUTED,
    )
    save(fig, path)
