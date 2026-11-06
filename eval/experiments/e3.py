"""E3: how much experience does a model-free policy need to match dispatch?"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
from matplotlib import pyplot as plt
from sga_core import solve_dp, wspt_dispatch, wspt_successor_aware
from sga_rl import evaluate_ppo, train_ppo
from sga_synth import FAMILIES, GenerationConfig, generate

from eval.figures import ACCENT, MUTED, PALETTE, WARM, save, style_axes
from eval.runner import ExperimentResult


def _instances(count: int, n: int, seed: int) -> list[Any]:
    families = sorted(FAMILIES)
    return [
        generate(
            GenerationConfig(
                family=families[index % len(families)],
                n=n,
                rho=0.25,
                rho_wp=-0.4,
                seed=seed + index,
            )
        )
        for index in range(count)
    ]


def run(config: dict[str, Any], seed: int) -> ExperimentResult:
    n = int(config.get("n", 8))
    train = _instances(int(config.get("train_instances", 40)), n, seed * 100_000 + 1)
    heldout = _instances(int(config.get("heldout", 10)), n, seed * 100_000 + 50_000)
    max_steps = int(config.get("max_steps", n))

    optimum = {str(instance.meta["sha256_id"]): solve_dp(instance) for instance in heldout}
    baseline_orders = {
        "wspt": [wspt_dispatch(instance) for instance in heldout],
        "wspt-successor": [wspt_successor_aware(instance) for instance in heldout],
    }

    rows: list[dict[str, Any]] = []
    for method, solutions in baseline_orders.items():
        for instance, solution in zip(heldout, solutions, strict=True):
            best = optimum[str(instance.meta["sha256_id"])]
            rows.append(
                {
                    "method": method,
                    "budget": None,
                    "instance_id": instance.meta["sha256_id"],
                    "family": instance.meta.get("family", ""),
                    "valid": True,
                    "Z": solution.Z,
                    "optimum_Z": best.Z,
                    "gap": (solution.Z - best.Z) / max(abs(best.Z), 1e-12),
                    "train_seconds": 0.0,
                    "timesteps": 0,
                }
            )

    budgets = [int(value) for value in config.get("budgets", [100, 500])]
    summary: dict[str, Any] = {"baselines": {}, "ppo": {}, "budgets": budgets}
    for method, solutions in baseline_orders.items():
        gaps = [
            (solution.Z - optimum[str(instance.meta["sha256_id"])].Z)
            / max(abs(optimum[str(instance.meta["sha256_id"])].Z), 1e-12)
            for instance, solution in zip(heldout, solutions, strict=True)
        ]
        summary["baselines"][method] = {
            "mean_gap": float(np.mean(gaps)),
            "median_gap": float(np.median(gaps)),
        }

    for budget in budgets:
        trained = train_ppo(train, episodes=budget, seed=seed + budget, max_steps=max_steps)
        results = evaluate_ppo(trained, heldout)
        for instance, result in zip(heldout, results, strict=True):
            best = optimum[str(instance.meta["sha256_id"])]
            gap = (float(result["Z"]) - best.Z) / max(abs(best.Z), 1e-12)
            rows.append(
                {
                    "method": "ppo",
                    "budget": budget,
                    "instance_id": instance.meta["sha256_id"],
                    "family": instance.meta.get("family", ""),
                    "valid": bool(result["valid"]),
                    "Z": float(result["Z"]),
                    "optimum_Z": best.Z,
                    "gap": gap,
                    "train_seconds": trained.train_seconds,
                    "timesteps": trained.timesteps,
                }
            )
        valid_gaps = [
            row["gap"] for row in rows if row["method"] == "ppo" and row["budget"] == budget and row["valid"]
        ]
        summary["ppo"][str(budget)] = {
            "valid_rate": float(np.mean([result["valid"] for result in results])),
            "mean_gap": float(np.mean(valid_gaps)) if valid_gaps else None,
            "median_gap": float(np.median(valid_gaps)) if valid_gaps else None,
            "train_seconds": trained.train_seconds,
            "timesteps": trained.timesteps,
        }

    summary["n"] = n
    summary["heldout"] = len(heldout)
    summary["train_instances"] = len(train)
    return ExperimentResult(rows=rows, figure=_figure, summary=summary)


def _figure(path: Path, rows: list[dict[str, Any]], config: dict[str, Any]) -> None:
    ppo = [row for row in rows if row["method"] == "ppo"]
    budgets = sorted({row["budget"] for row in ppo if row["budget"] is not None})
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.4, 4.1))

    means = []
    valid_rates = []
    for budget in budgets:
        subset = [row for row in ppo if row["budget"] == budget and row["valid"]]
        means.append(float(np.mean([row["gap"] for row in subset]) * 100) if subset else np.nan)
        all_rows = [row for row in ppo if row["budget"] == budget]
        valid_rates.append(float(np.mean([row["valid"] for row in all_rows])))

    left.plot(budgets, means, marker="o", color=WARM, linewidth=2, label="PPO")
    for index, method in enumerate(["wspt", "wspt-successor"]):
        subset = [row for row in rows if row["method"] == method]
        left.axhline(
            float(np.mean([row["gap"] for row in subset]) * 100),
            color=PALETTE[index],
            linestyle="--",
            linewidth=1.4,
            label=method,
        )
    left.set_xscale("log")
    left.set_yscale("symlog", linthresh=1.0)
    left.set_xlabel("Training episodes")
    left.set_ylabel("Optimality gap vs exact DP (%)")
    left.set_title("E3 · model-free policy vs dispatch")
    left.legend(frameon=False, fontsize=8)
    style_axes(left)

    right.plot(budgets, np.asarray(valid_rates) * 100, marker="s", color=ACCENT, linewidth=2)
    right.set_xscale("log")
    right.set_ylim(0, 105)
    right.set_xlabel("Training episodes")
    right.set_ylabel("Valid plans (%)")
    right.set_title("Action-mask violations on held-out instances")
    right.axhline(100, color=MUTED, linewidth=0.8, linestyle=":")
    style_axes(right)
    save(fig, path)
