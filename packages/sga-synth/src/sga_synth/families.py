"""The four benchmark graph families.

Every family returns a list of ``(prerequisite, successor)`` pairs over
``range(n)`` that is acyclic by construction.
"""

from __future__ import annotations

import random

import networkx as nx


def layered(n: int, rho: float, rng: random.Random) -> list[tuple[int, int]]:
    """``L`` layers with edges only between adjacent layers (curriculum-like)."""
    if n <= 1:
        return []
    layers = max(2, min(n, max(2, n // 4)))
    assignment = [index % layers for index in range(n)]
    rng.shuffle(assignment)
    nodes_by_layer: list[list[int]] = [[] for _ in range(layers)]
    for node, layer in enumerate(assignment):
        nodes_by_layer[layer].append(node)
    edges: set[tuple[int, int]] = set()
    for layer in range(1, layers):
        for node in nodes_by_layer[layer]:
            predecessors = nodes_by_layer[layer - 1]
            for candidate in predecessors:
                if rng.random() < rho:
                    edges.add((candidate, node))
            if not any(successor == node for _, successor in edges):
                edges.add((rng.choice(predecessors), node))
    return sorted(edges)


def chains(n: int, _rho: float, rng: random.Random) -> list[tuple[int, int]]:
    """``k`` parallel chains of roughly equal length."""
    if n <= 1:
        return []
    chains_count = max(1, min(n, n // 4))
    buckets: list[list[int]] = [[] for _ in range(chains_count)]
    permutation = list(range(n))
    rng.shuffle(permutation)
    for index, node in enumerate(permutation):
        buckets[index % chains_count].append(node)
    edges: list[tuple[int, int]] = []
    for bucket in buckets:
        edges.extend(zip(bucket, bucket[1:], strict=False))
    return edges


def random_permutation(n: int, rho: float, rng: random.Random) -> list[tuple[int, int]]:
    """A random vertex order with edge sampling at density ``rho``."""
    if n <= 1:
        return []
    permutation = list(range(n))
    rng.shuffle(permutation)
    edges: list[tuple[int, int]] = []
    for left in range(n):
        for right in range(left + 1, n):
            if rng.random() < rho:
                edges.append((permutation[left], permutation[right]))
    if not edges:
        edges.append((permutation[0], permutation[1]))
    return edges


def scale_free_oriented(n: int, _rho: float, rng: random.Random) -> list[tuple[int, int]]:
    """Barabasi-Albert graph oriented by node age (lower label -> higher label)."""
    if n <= 1:
        return []
    attachment = max(1, min(n - 1, n // 8))
    graph = nx.barabasi_albert_graph(n, attachment, seed=rng.randint(0, 2**31 - 1))
    edges = {(min(left, right), max(left, right)) for left, right in graph.edges()}
    return sorted(edges)


FAMILIES = {
    "layered": layered,
    "chains": chains,
    "random-permutation": random_permutation,
    "scale-free": scale_free_oriented,
}
