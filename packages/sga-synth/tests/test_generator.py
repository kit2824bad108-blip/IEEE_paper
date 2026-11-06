from __future__ import annotations

import numpy as np
import pytest
from sga_core.validation import validate_instance
from sga_synth import FAMILIES, GenerationConfig, generate


@pytest.mark.parametrize("family", sorted(FAMILIES))
@pytest.mark.parametrize("n", [2, 8, 25, 120])
def test_family_produces_valid_dag(family: str, n: int) -> None:
    instance = generate(GenerationConfig(family=family, n=n, seed=11))
    validate_instance(instance)
    if n > 2:
        assert instance.edges
    assert all(0 <= a < n and 0 <= b < n for a, b in instance.edges)
    assert len(instance.p) == n


def test_reproducible_and_stable_id() -> None:
    config = GenerationConfig(family="chains", n=30, rho_wp=-0.8, seed=7)
    first = generate(config)
    second = generate(config)
    assert first.model_dump() == second.model_dump()
    assert first.meta["sha256_id"] == second.meta["sha256_id"]
    other = generate(GenerationConfig(family="chains", n=30, rho_wp=-0.8, seed=8))
    assert other.meta["sha256_id"] != first.meta["sha256_id"]


def test_weight_duration_correlation_knob() -> None:
    negative = generate(
        GenerationConfig(family="random-permutation", n=500, rho=0.05, rho_wp=-0.8, seed=3)
    )
    positive = generate(
        GenerationConfig(family="random-permutation", n=500, rho=0.05, rho_wp=0.8, seed=3)
    )
    negative_corr = float(np.corrcoef(negative.p, negative.w)[0, 1])
    positive_corr = float(np.corrcoef(positive.p, positive.w)[0, 1])
    assert negative_corr < -0.4
    assert positive_corr > 0.4


def test_invalid_config_is_rejected() -> None:
    with pytest.raises(ValueError, match="unknown family"):
        GenerationConfig(family="nope", n=10)
    with pytest.raises(ValueError, match="n must be"):
        GenerationConfig(n=1)
    with pytest.raises(ValueError, match="rho must be"):
        GenerationConfig(n=10, rho=2.0)
    with pytest.raises(ValueError, match="rho_wp must"):
        GenerationConfig(n=10, rho_wp=-2.0)
