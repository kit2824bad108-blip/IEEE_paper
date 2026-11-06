"""Seeded instance generation with stable SHA-256 identifiers."""

from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass

import numpy as np
from sga_core import Instance
from sga_core.validation import validate_instance

from .families import FAMILIES


@dataclass(frozen=True)
class GenerationConfig:
    """Difficulty knobs from the specification."""

    family: str = "layered"
    n: int = 16
    rho: float = 0.25
    rho_wp: float = 0.0
    seed: int = 0

    def __post_init__(self) -> None:
        if self.family not in FAMILIES:
            raise ValueError(f"unknown family {self.family!r}; choose from {sorted(FAMILIES)}")
        if not 2 <= self.n <= 5000:
            raise ValueError("n must be between 2 and 5000")
        if not 0.0 <= self.rho <= 1.0:
            raise ValueError("rho must be in [0, 1]")
        if not -1.0 <= self.rho_wp <= 1.0:
            raise ValueError("rho_wp must be in [-1, 1]")


def _stable_id(payload: dict[str, object]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def generate(config: GenerationConfig) -> Instance:
    """Generate one instance; the same config always yields the same id."""
    rng = random.Random(config.seed)
    edges = FAMILIES[config.family](config.n, config.rho, rng)

    numpy_rng = np.random.default_rng(config.seed)
    latent_p = numpy_rng.normal(size=config.n)
    latent_w = (
        config.rho_wp * latent_p
        + math.sqrt(max(0.0, 1.0 - config.rho_wp**2)) * numpy_rng.normal(size=config.n)
    )
    durations = np.exp(1.4 + 0.62 * latent_p)
    durations = np.clip(durations, 0.5, 60.0)
    weights = 0.05 + 0.95 * (0.5 * (1.0 + np.vectorize(math.erf)(latent_w / math.sqrt(2.0))))
    costs = numpy_rng.choice([0.0, 0.0, 0.0, 25.0, 49.0, 79.0], size=config.n)

    p = [round(float(value), 3) for value in durations]
    w = [round(float(value), 4) for value in weights]
    cost = [round(float(value), 2) for value in costs]
    payload: dict[str, object] = {
        "family": config.family,
        "n": config.n,
        "rho": config.rho,
        "rho_wp": config.rho_wp,
        "seed": config.seed,
        "p": p,
        "w": w,
        "cost": cost,
        "edges": [list(edge) for edge in edges],
    }
    instance = Instance(
        n=config.n,
        p=p,
        w=w,
        cost=cost,
        edges=edges,
        meta={
            "family": config.family,
            "seed": config.seed,
            "rho": config.rho,
            "rho_wp": config.rho_wp,
            "sha256_id": _stable_id(payload),
        },
    )
    validate_instance(instance)
    return instance


def instance_to_json(instance: Instance) -> str:
    """Canonical JSON for dataset storage."""
    return json.dumps(instance.model_dump(mode="json"), sort_keys=True)
