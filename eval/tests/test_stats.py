from __future__ import annotations

import numpy as np

from eval.stats import bootstrap_ci, cliffs_delta, holm_bonferroni, wilcoxon_p


def test_cliffs_delta_extremes() -> None:
    assert cliffs_delta([3, 2, 1], [0, 0, 0]) == 1.0
    assert cliffs_delta([0, 0], [1, 2]) == -1.0


def test_wilcoxon_constant_differences_is_safe() -> None:
    assert wilcoxon_p([1.0, 2.0], [1.0, 2.0]) == 1.0


def test_holm_is_monotone_and_bounded() -> None:
    adjusted = holm_bonferroni([0.01, 0.04, 0.03])
    assert adjusted == [0.03, 0.06, 0.06]
    assert all(0.0 <= value <= 1.0 for value in adjusted)


def test_bootstrap_ci_brackets_the_mean() -> None:
    values = np.arange(1.0, 21.0)
    interval = bootstrap_ci(values, resamples=500, seed=3)
    assert interval["low"] is not None and interval["high"] is not None
    assert interval["low"] <= interval["estimate"] <= interval["high"]
    assert interval["low"] < interval["high"]


def test_empty_bootstrap_is_none() -> None:
    assert bootstrap_ci([]) == {"estimate": None, "low": None, "high": None}
