"""E6: prospective within-subjects power analysis.

No learner data were collected.  This experiment reports the sample size the
planned four-week study needs to detect the effects quoted in the protocol, and
explicitly labels every row as prospective.  Reporting a power calculation is
honest; reporting a treatment effect without data would not be.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
from matplotlib import pyplot as plt
from scipy import stats

from eval.figures import ACCENT, MUTED, PALETTE, save, style_axes
from eval.runner import ExperimentResult

EFFECT_SIZES = [0.3, 0.5, 0.8]


def _power(n: int, effect: float, reps: int, seed: int) -> float:
    rng = np.random.default_rng(seed + n * 1000 + int(effect * 1000))
    samples = rng.normal(loc=effect, scale=1.0, size=(reps, n))
    result = stats.ttest_1samp(samples, 0.0, axis=1)
    p_values = np.asarray(result.pvalue)
    return float(np.mean(p_values < 0.05))


def run(config: dict[str, Any], seed: int) -> ExperimentResult:
    minimum = int(config.get("min_learners", 12))
    reps = int(config.get("simulations", 2000))
    n_values = list(config.get("n_values", range(8, 41, 2)))
    if minimum not in n_values:
        n_values.append(minimum)
        n_values = sorted(n_values)

    rows: list[dict[str, Any]] = []
    for n in n_values:
        for effect in EFFECT_SIZES:
            rows.append(
                {
                    "prospective": True,
                    "n_learners": int(n),
                    "effect_size_dz": effect,
                    "power": _power(int(n), effect, reps, seed),
                    "alpha": 0.05,
                    "simulations": reps,
                    "design": str(config.get("design", "within-subjects")),
                    "data_collected": bool(config.get("data_collected", False)),
                }
            )

    def required_n(effect: float) -> int | None:
        for n in n_values:
            subset = [
                row
                for row in rows
                if row["n_learners"] == n and row["effect_size_dz"] == effect
            ]
            if subset and subset[0]["power"] >= 0.8:
                return int(n)
        return None

    summary = {
        "design": str(config.get("design", "within-subjects")),
        "weeks": int(config.get("weeks", 4)),
        "min_learners": minimum,
        "data_collected": bool(config.get("data_collected", False)),
        "simulations": reps,
        "alpha": 0.05,
        "power_at_minimum": {
            str(effect): next(
                row["power"]
                for row in rows
                if row["n_learners"] == minimum and row["effect_size_dz"] == effect
            )
            for effect in EFFECT_SIZES
        },
        "required_n_for_80pct": {
            str(effect): required_n(effect) for effect in EFFECT_SIZES
        },
        "underpowered_at_minimum": {
            str(effect): (
                (needed := required_n(effect)) is None or needed > minimum
            )
            for effect in EFFECT_SIZES
        },
        "note": "prospective power analysis only; no learner outcomes were collected",
    }
    return ExperimentResult(rows=rows, figure=_figure, summary=summary)


def _figure(path: Path, rows: list[dict[str, Any]], config: dict[str, Any]) -> None:
    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    for index, effect in enumerate(EFFECT_SIZES):
        subset = [row for row in rows if row["effect_size_dz"] == effect]
        ax.plot(
            [row["n_learners"] for row in subset],
            [row["power"] * 100 for row in subset],
            marker="o",
            markersize=3.5,
            linewidth=1.8,
            color=PALETTE[index % len(PALETTE)],
            label=f"dz = {effect}",
        )
    ax.axhline(80, color=MUTED, linestyle="--", linewidth=1)
    ax.axvline(int(config.get("min_learners", 12)), color=ACCENT, linestyle=":", linewidth=1.2)
    ax.annotate(
        f"protocol minimum = {config.get('min_learners', 12)}",
        xy=(int(config.get("min_learners", 12)), 8),
        xytext=(6, 0),
        textcoords="offset points",
        fontsize=8,
        color=ACCENT,
    )
    ax.set_xlabel("Learners (within-subjects, paired)")
    ax.set_ylabel("Power (%)")
    ax.set_ylim(0, 105)
    ax.set_title("E6 · prospective power, no data collected")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    style_axes(ax)
    save(fig, path)
