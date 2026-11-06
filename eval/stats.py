"""Statistics used by the evaluation harness.

The paper's rules are Wilcoxon signed-rank at alpha = 0.05 with Holm-Bonferroni
correction across comparisons, plus Cliff's delta as an effect size.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
from scipy import stats


def cliffs_delta(left: Sequence[float], right: Sequence[float]) -> float:
    """Cliff's delta: P(left > right) - P(left < right)."""
    if not left or not right:
        return 0.0
    total = 0
    for a in left:
        for b in right:
            total += 1 if a > b else -1 if a < b else 0
    return total / (len(left) * len(right))


def wilcoxon_p(left: Sequence[float], right: Sequence[float]) -> float:
    """Two-sided Wilcoxon signed-rank p-value, safe for all-zero differences."""
    a = np.asarray(left, dtype=float)
    b = np.asarray(right, dtype=float)
    if a.shape != b.shape or not len(a):
        return 1.0
    differences = a - b
    if np.allclose(differences, 0.0):
        return 1.0
    try:
        result = stats.wilcoxon(a, b, zero_method="wilcox", alternative="two-sided")
        return float(result.pvalue)
    except ValueError:
        return 1.0


def holm_bonferroni(pvalues: Sequence[float]) -> list[float]:
    """Holm-Bonferroni adjusted p-values, order preserved."""
    values = np.asarray(pvalues, dtype=float)
    count = len(values)
    if count == 0:
        return []
    order = np.argsort(values)
    adjusted = np.empty(count, dtype=float)
    running = 0.0
    for rank, index in enumerate(order):
        candidate = min(1.0, values[index] * (count - rank))
        running = max(running, candidate)
        adjusted[index] = running
    return adjusted.tolist()


def bootstrap_ci(
    values: Sequence[float],
    *,
    statistic: Callable[[np.ndarray], float] | None = None,
    resamples: int = 2000,
    confidence: float = 0.95,
    seed: int = 0,
) -> dict[str, float | None]:
    """Percentile bootstrap interval for a statistic of a 1-D sample."""
    sample = np.asarray(values, dtype=float)
    if sample.size == 0:
        return {"estimate": None, "low": None, "high": None}
    function = statistic or (lambda array: float(np.mean(array)))
    rng = np.random.default_rng(seed)
    draws = rng.choice(sample, size=(resamples, sample.size), replace=True)
    estimates = np.asarray([function(draw) for draw in draws], dtype=float)
    alpha = (1.0 - confidence) / 2.0
    return {
        "estimate": float(function(sample)),
        "low": float(np.percentile(estimates, 100 * alpha)),
        "high": float(np.percentile(estimates, 100 * (1 - alpha))),
    }


def paired_summary(
    left: Sequence[float], right: Sequence[float], label: str
) -> dict[str, object]:
    """One comparison row for run.json."""
    return {
        "comparison": label,
        "n": len(left),
        "mean_left": float(np.mean(left)) if len(left) else 0.0,
        "mean_right": float(np.mean(right)) if len(right) else 0.0,
        "wilcoxon_p": wilcoxon_p(left, right),
        "cliffs_delta": cliffs_delta(left, right),
    }
