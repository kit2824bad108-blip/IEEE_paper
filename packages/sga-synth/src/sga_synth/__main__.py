"""CLI: ``python -m sga_synth --family chains --n 16 --rho-wp -0.8 --seed 7``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .dataset import DatasetConfig, generate_dataset
from .families import FAMILIES
from .generator import GenerationConfig, generate, instance_to_json


def _one_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sga_synth",
        description="Generate one benchmark instance and print it as JSON.",
    )
    parser.add_argument("--family", choices=sorted(FAMILIES), default="layered")
    parser.add_argument("--n", type=int, default=16)
    parser.add_argument("--rho", type=float, default=0.25)
    parser.add_argument("--rho-wp", type=float, default=0.0)
    parser.add_argument("--seed", type=int, default=0)
    return parser


def _dataset_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sga_synth dataset",
        description="Generate a JSONL dataset with exact answers for n <= 18.",
    )
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--count", type=int, default=1_000)
    parser.add_argument("--n-min", type=int, default=8)
    parser.add_argument("--n-max", type=int, default=200)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--max-ground-truth", type=int, default=2_000)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point; returns a process exit code."""
    arguments = sys.argv[1:] if argv is None else argv
    if arguments[:1] == ["dataset"]:
        options = _dataset_parser().parse_args(arguments[1:])
        manifest = generate_dataset(
            DatasetConfig(
                out_dir=options.out,
                count=options.count,
                n_min=options.n_min,
                n_max=options.n_max,
                seed=options.seed,
                max_ground_truth=options.max_ground_truth,
            )
        )
        print(json.dumps(manifest, indent=2, default=str))
        return 0

    options = _one_parser().parse_args(arguments)
    instance = generate(
        GenerationConfig(
            family=options.family,
            n=options.n,
            rho=options.rho,
            rho_wp=options.rho_wp,
            seed=options.seed,
        )
    )
    print(instance_to_json(instance))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
