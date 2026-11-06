"""Cross-platform task runner.

Usage: ``python scripts/tasks.py <task>``.  The Makefile is a thin wrapper for
environments that have make; this script works on Windows without it.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable


def run(*command: str, cwd: Path | None = None) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=cwd or ROOT, check=True)


def install() -> None:
    run(
        PY,
        "-m",
        "pip",
        "install",
        "-e",
        "packages/sga-core",
        "-e",
        "packages/sga-synth",
        "-e",
        "packages/sga-llm",
        "-e",
        "packages/sga-rl",
        "-e",
        "apps/api",
    )


def test() -> None:
    run(PY, "-m", "pytest")


def lint() -> None:
    run(PY, "-m", "ruff", "check", ".")
    run(PY, "-m", "mypy")


def web_check() -> None:
    run("npm", "run", "typecheck", cwd=ROOT / "apps" / "web")
    run("npm", "run", "build", cwd=ROOT / "apps" / "web")


def eval_demo() -> None:
    for experiment in ["E1", "E2", "E3", "E4", "E5", "E6"]:
        run(
            PY,
            "-m",
            "eval.cli",
            "--experiment",
            experiment,
            "--config",
            "demo",
            "--out",
            f"runs/demo/{experiment}",
            "--seed",
            "7",
        )


def package() -> None:
    run(PY, "scripts/package.py")


TASKS = {
    "install": install,
    "test": test,
    "lint": lint,
    "web-check": web_check,
    "eval-demo": eval_demo,
    "package": package,
}


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in TASKS:
        print("usage: python scripts/tasks.py " + "|".join(TASKS))
        return 2
    TASKS[sys.argv[1]]()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
