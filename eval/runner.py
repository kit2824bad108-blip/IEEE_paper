"""Experiment runner and reproducibility metadata."""

from __future__ import annotations

import importlib
import json
import platform
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


@dataclass
class ExperimentResult:
    rows: list[dict[str, Any]]
    figure: Callable[[Path, list[dict[str, Any]], dict[str, Any]], None]
    summary: dict[str, Any]


def package_versions() -> dict[str, str]:
    versions: dict[str, str] = {"python": platform.python_version()}
    for name in [
        "sga-core",
        "sga-synth",
        "sga-llm",
        "numpy",
        "scipy",
        "pandas",
        "matplotlib",
        "ortools",
        "stable-baselines3",
        "torch",
        "fastapi",
    ]:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = "not installed"
    return versions


def git_revision() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
        return result.stdout.strip() if result.returncode == 0 else None
    except OSError:
        return None


def run_experiment(
    experiment: str,
    config: dict[str, Any],
    *,
    seed: int,
    out_dir: Path | None = None,
) -> dict[str, Any]:
    """Execute one E1-E6 module and write its artifact directory."""
    normalized = experiment.upper()
    module = importlib.import_module(f"eval.experiments.{normalized.lower()}")
    output = out_dir or (
        ROOT
        / "runs"
        / normalized
        / f"{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{seed}"
    )
    output.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    result: ExperimentResult = module.run(config, seed)
    pd.DataFrame(result.rows).to_csv(output / "results.csv", index=False)
    result.figure(output / "figure.pdf", result.rows, config)
    elapsed = time.perf_counter() - started
    run = {
        "experiment": normalized,
        "config": config,
        "seed": seed,
        "created_at": datetime.now(UTC).isoformat(),
        "elapsed_seconds": round(elapsed, 3),
        "row_count": len(result.rows),
        "summary": result.summary,
        "versions": package_versions(),
        "platform": platform.platform(),
        "git_revision": git_revision(),
        "results_csv": str(output / "results.csv"),
        "figure_pdf": str(output / "figure.pdf"),
    }
    (output / "run.json").write_text(json.dumps(run, indent=2, default=str), encoding="utf-8")
    return run


def main(argv: list[str] | None = None) -> int:
    """Convenience entry point: ``python -m eval.runner E1 demo``."""
    arguments = sys.argv[1:] if argv is None else argv
    if len(arguments) < 2:
        print("usage: python -m eval.runner <E1..E6> <demo|full> [seed]")
        return 2
    from .cli import load_config

    experiment, config_name = arguments[0].upper(), arguments[1]
    seed = int(arguments[2]) if len(arguments) > 2 else 7
    config = load_config(experiment, config_name)
    run = run_experiment(experiment, config, seed=seed)
    print(json.dumps(run, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
