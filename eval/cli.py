"""CLI: ``python -m eval.cli --experiment E1 --config demo --out runs/demo``."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, cast

from .runner import ROOT, run_experiment

CONFIG_ROOT = ROOT / "eval" / "configs"


def load_config(experiment: str, config_name: str) -> dict[str, Any]:
    path = CONFIG_ROOT / config_name / f"{experiment.upper()}.json"
    if not path.exists():
        raise FileNotFoundError(f"no config at {path}")
    return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="eval", description="Run one SkillGapAI experiment.")
    parser.add_argument("--experiment", required=True, choices=["E1", "E2", "E3", "E4", "E5", "E6"])
    parser.add_argument("--config", default="demo", choices=["demo", "full"])
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--seed", type=int, default=7)
    options = parser.parse_args(argv)
    config = load_config(options.experiment, options.config)
    run = run_experiment(
        options.experiment,
        config,
        seed=options.seed,
        out_dir=options.out,
    )
    print(json.dumps(run, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
