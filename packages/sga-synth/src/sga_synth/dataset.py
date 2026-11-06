"""Dataset generation: JSONL instances, parquet answers and a manifest."""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from sga_core import Instance

from .generator import GenerationConfig, generate, instance_to_json
from .ground_truth import MAX_GROUND_TRUTH_N, write_answers


@dataclass(frozen=True)
class DatasetConfig:
    """Controls for :func:`generate_dataset`."""

    out_dir: Path
    count: int = 1_000
    families: tuple[str, ...] = (
        "layered",
        "chains",
        "random-permutation",
        "scale-free",
    )
    n_min: int = 8
    n_max: int = 200
    seed: int = 0
    small_fraction: float = 0.06
    max_ground_truth: int = 2_000


def generate_dataset(config: DatasetConfig) -> dict[str, object]:
    """Generate ``count`` unique instances and return the manifest."""
    if config.count < 1:
        raise ValueError("count must be positive")
    if config.n_min < 2 or config.n_max < config.n_min:
        raise ValueError("invalid n range")
    rng = random.Random(config.seed)
    instances: list[Instance] = []
    for index in range(config.count):
        family = config.families[index % len(config.families)]
        if rng.random() < config.small_fraction and config.n_max >= 8:
            low = max(2, min(config.n_min, 8))
            high = min(MAX_GROUND_TRUTH_N, config.n_max)
            n = rng.randint(low, high) if low <= high else config.n_min
        else:
            low = max(MAX_GROUND_TRUTH_N + 1, config.n_min)
            high = max(low, config.n_max)
            n = rng.randint(low, high)
        generation = GenerationConfig(
            family=family,
            n=n,
            rho=rng.choice([0.15, 0.30, 0.45]),
            rho_wp=rng.choice([-0.8, 0.0, 0.8]),
            seed=config.seed * 1_000_000 + index,
        )
        instances.append(generate(generation))

    identifiers = [str(instance.meta["sha256_id"]) for instance in instances]
    if len(set(identifiers)) != len(identifiers):
        raise RuntimeError("generator produced duplicate instance ids")

    config.out_dir.mkdir(parents=True, exist_ok=True)
    instances_path = config.out_dir / "instances.jsonl"
    with instances_path.open("w", encoding="utf-8") as handle:
        for instance in instances:
            handle.write(instance_to_json(instance))
            handle.write("\n")

    small = [instance for instance in instances if instance.n <= MAX_GROUND_TRUTH_N]
    answers_count = write_answers(
        small[: config.max_ground_truth], config.out_dir / "answers.parquet"
    )

    manifest: dict[str, object] = {
        "created_at": datetime.now(UTC).isoformat(),
        "generator": "sga-synth 2.0.0",
        "config": {**asdict(config), "out_dir": str(config.out_dir)},
        "total": len(instances),
        "unique_ids": len(set(identifiers)),
        "small_instances": len(small),
        "ground_truth_rows": answers_count,
        "families": list(config.families),
        "n_range": [config.n_min, config.n_max],
    }
    (config.out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str), encoding="utf-8"
    )
    return manifest
