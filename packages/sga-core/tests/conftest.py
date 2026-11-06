from __future__ import annotations

import itertools
import random

import pytest
from sga_core import Instance
from sga_core.validation import is_linear_extension, weighted_completion


def make_instance(
    n: int,
    seed: int,
    *,
    density: float = 0.25,
    heterogeneous: bool = True,
) -> Instance:
    rng = random.Random(seed)
    permutation = list(range(n))
    rng.shuffle(permutation)
    edges: list[tuple[int, int]] = []
    for left in range(n):
        for right in range(left + 1, n):
            if rng.random() < density:
                edges.append((permutation[left], permutation[right]))
    p = [round(rng.uniform(0.5, 12.0), 2) for _ in range(n)]
    w = [round(rng.uniform(0.05, 1.0), 3) for _ in range(n)] if heterogeneous else [1.0] * n
    return Instance(n=n, p=p, w=w, edges=edges, meta={"seed": seed})


@pytest.fixture
def spec_instance() -> Instance:
    return Instance(
        n=7,
        p=[6.0, 4.0, 8.0, 3.0, 5.0, 2.0, 7.0],
        w=[0.9, 0.6, 1.0, 0.4, 0.7, 0.3, 0.8],
        cost=[0, 0, 49, 0, 0, 19, 0],
        edges=[(0, 2), (1, 2), (2, 4), (3, 4), (4, 6), (5, 6)],
    )


def brute_force(instance: Instance) -> tuple[float, list[int]]:
    best_z = float("inf")
    best_order: list[int] = []
    for order in itertools.permutations(range(instance.n)):
        candidate = list(order)
        if not is_linear_extension(instance, candidate):
            continue
        value = weighted_completion(instance, candidate)
        if value < best_z - 1e-12:
            best_z = value
            best_order = candidate
    return best_z, best_order
