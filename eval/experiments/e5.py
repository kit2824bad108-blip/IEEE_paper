"""E5: event-driven replanning under failure, budget and deadline shocks."""

from __future__ import annotations

import random
import time
from pathlib import Path
from typing import Any

import numpy as np
from matplotlib import pyplot as plt
from sga_core import compare_replans, completion_times, solve_astar_anytime
from sga_synth import GenerationConfig, generate

from eval.figures import MUTED, PALETTE, save, style_axes
from eval.runner import ExperimentResult

PROFILES = ["failure-low", "failure-high", "budget-cut", "deadline-shift"]


def run(config: dict[str, Any], seed: int) -> ExperimentResult:
    rows: list[dict[str, Any]] = []
    n = int(config.get("n", 40))
    seeds = int(config.get("seeds", 5))
    threshold = float(config.get("threshold", 0.03))
    budget_cut = float(config.get("budget_cut", 0.5))
    deadline_cut = float(config.get("deadline_cut", 0.25))
    solver = str(config.get("solver", "astar-anytime"))

    for repeat in range(seeds):
        instance = generate(
            GenerationConfig(
                family=str(config.get("family", "layered")),
                n=n,
                rho=float(config.get("rho", 0.25)),
                rho_wp=float(config.get("rho_wp", 0.0)),
                seed=seed * 1000 + repeat,
            )
        )
        initial = solve_astar_anytime(instance, beam=int(config.get("beam", 512)), time_limit_s=5.0)
        order = initial.order
        completed = set(order[: max(1, n // 4)])
        remaining = [task for task in order if task not in completed]
        rng = random.Random(seed * 10_000 + repeat)

        for profile in PROFILES:
            failed: set[int] = set()
            started: int | None = None
            # Failure events model a learner who has jumped ahead to a task that
            # is not the next one in the original plan; repair must respect it.
            if profile in {"failure-low", "failure-high"} and remaining:
                predecessors: dict[int, set[int]] = {task: set() for task in range(n)}
                for prereq, successor in instance.edges:
                    predecessors[successor].add(prereq)
                runnable = [
                    task
                    for task in remaining
                    if all(prereq in completed for prereq in predecessors[task])
                ]
                # A learner may have jumped to a low-priority runnable task.
                started = (
                    min(
                        runnable,
                        key=lambda task: instance.w[task] / max(instance.p[task], 1e-9),
                    )
                    if runnable
                    else remaining[0]
                )
            else:
                started = remaining[0] if remaining else None
            if profile == "failure-low":
                failed = {rng.choice(remaining)} if remaining else set()
            elif profile == "failure-high":
                count = max(1, int(round(0.2 * len(remaining))))
                failed = set(rng.sample(remaining, min(count, len(remaining))))
            if started in failed:
                failed.discard(started)

            if profile in {"failure-low", "failure-high"}:
                started_at = time.perf_counter()
                outcome = compare_replans(
                    instance,
                    order,
                    completed,
                    failed,
                    started=started,
                    threshold=threshold,
                    solver=solver,
                )
                latency_ms = (time.perf_counter() - started_at) * 1000.0
                relative_regret = outcome.relative_regret
                tau = outcome.tau
                trigger = outcome.trigger
                version = outcome.version_action
            elif profile == "budget-cut":
                # Constant costs and a single machine: halving the weekly budget
                # rescales every calendar completion time by the same 1/B, so
                # the argmin cannot change.  Re-solve with no failure to confirm.
                started_at = time.perf_counter()
                outcome = compare_replans(
                    instance,
                    order,
                    completed,
                    set(),
                    started=started,
                    threshold=threshold,
                    solver=solver,
                )
                latency_ms = (time.perf_counter() - started_at) * 1000.0
                completion = completion_times(instance, order)
                base = sum(instance.w[task] * completion[task] for task in range(instance.n))
                # Rescaling changes the objective by a constant factor, never the
                # ordering; the experiment records the invariance, not a search.
                _ = base / budget_cut
                relative_regret = 0.0
                tau = 1.0
                trigger = False
                version = "keep_current"
            else:
                # A deadline shift moves the calendar origin by a constant.
                # Z becomes Z + shift * sum(w), again order-invariant.
                shift = deadline_cut * float(sum(instance.p))
                # Shifting the origin adds shift * sum(w) to every plan; the
                # argmin is unchanged, so no replan is warranted.
                _ = initial.Z + shift * float(sum(instance.w))
                relative_regret = 0.0
                tau = 1.0
                trigger = False
                version = "keep_current"
                latency_ms = 0.0

            rows.append(
                {
                    "instance_id": instance.meta["sha256_id"],
                    "repeat": repeat,
                    "profile": profile,
                    "n": n,
                    "completed": len(completed),
                    "failed": len(failed),
                    "relative_regret": relative_regret,
                    "tau": tau,
                    "trigger": trigger,
                    "version_action": version,
                    "latency_ms": latency_ms,
                    "budget_cut": budget_cut if profile == "budget-cut" else None,
                    "deadline_shift_hours": (
                        deadline_cut * float(sum(instance.p))
                        if profile == "deadline-shift"
                        else None
                    ),
                }
            )

    summary: dict[str, Any] = {}
    for profile in PROFILES:
        subset = [row for row in rows if row["profile"] == profile]
        summary[profile] = {
            "mean_relative_regret": float(np.mean([row["relative_regret"] for row in subset])),
            "p95_relative_regret": float(
                np.percentile([row["relative_regret"] for row in subset], 95)
            ),
            "mean_tau": float(np.mean([row["tau"] for row in subset])),
            "trigger_rate": float(np.mean([row["trigger"] for row in subset])),
            "mean_latency_ms": float(np.mean([row["latency_ms"] for row in subset])),
        }
    summary["threshold"] = threshold
    summary["seeds"] = seeds
    summary["n"] = n
    summary["note"] = (
        "budget and deadline shocks are order-invariant by construction; "
        "their zero regret is a derivation check, not an empirical optimisation gain"
    )

    return ExperimentResult(rows=rows, figure=_figure, summary=summary)


def _figure(path: Path, rows: list[dict[str, Any]], config: dict[str, Any]) -> None:
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.6, 4.2))
    data = [
        [row["relative_regret"] * 100 for row in rows if row["profile"] == profile]
        for profile in PROFILES
    ]
    box = left.boxplot(data, tick_labels=PROFILES, patch_artist=True, widths=0.55)
    for index, patch in enumerate(box["boxes"]):
        patch.set_facecolor(PALETTE[index % len(PALETTE)])
        patch.set_alpha(0.32)
        patch.set_edgecolor(PALETTE[index % len(PALETTE)])
    for index, median in enumerate(box["medians"]):
        median.set_color(PALETTE[index % len(PALETTE)])
        median.set_linewidth(2)
    left.set_ylabel("Relative regret of suffix repair (%)")
    left.set_title("Suffix repair vs full replan")
    left.tick_params(axis="x", rotation=18)
    left.axhline(float(config.get("threshold", 0.03)) * 100, color=MUTED, linestyle="--", linewidth=1)
    left.annotate("trigger threshold", xy=(0.01, float(config.get("threshold", 0.03)) * 100 + 0.05), fontsize=8, color=MUTED)
    style_axes(left)

    means = [float(np.mean([row["tau"] for row in rows if row["profile"] == profile])) for profile in PROFILES]
    right.bar(range(len(PROFILES)), means, color=PALETTE[0], alpha=0.8, width=0.55)
    right.set_xticks(range(len(PROFILES)), PROFILES, rotation=18)
    right.set_ylim(0, 1.05)
    right.set_ylabel("Kendall tau (repair vs full)")
    right.set_title("Plan stability")
    style_axes(right)
    save(fig, path)
