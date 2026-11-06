# Reproducibility

## Environment used for the recorded run

| Component | Version |
| --- | --- |
| OS | Windows 11 (10.0.26200) |
| Python | 3.12.10 |
| NumPy | 2.5.3 |
| SciPy | 1.18.1 |
| pandas | 3.0.5 |
| matplotlib | 3.11.2 |
| OR-Tools | 9.15.6755 |
| stable-baselines3 / sb3-contrib | 2.9.0 |
| PyTorch | 2.14.0+cpu |
| FastAPI | 0.141.1 |
| Next.js | 14.2.35 |
| Node | 20+ |

Package versions for every experiment are also written to `runs/<E>/run.json`.

## From a clean checkout

```bash
python -m venv .venv
.venv/Scripts/pip install -U pip
.venv/Scripts/pip install -e packages/sga-core -e packages/sga-synth \
  -e packages/sga-llm -e packages/sga-rl -e apps/api
.venv/Scripts/python -m pytest
```

The E3 run needs `torch`, `stable-baselines3`, and `sb3-contrib` (declared by `sga-rl`). The CPU
wheel is sufficient; no GPU is used.

## Demo experiments

```bash
make eval-demo
# equivalent:
for e in E1 E2 E3 E4 E5 E6; do
  .venv/Scripts/python -m eval.cli --experiment "$e" --config demo --out "runs/demo/$e" --seed 7
done
```

Expected wall time on the reference laptop: E1 ~10 s, E2 ~62 s, E3 ~32 s, E4 ~1 s, E5 ~48 s,
E6 <1 s. The 10 s A* time limit dominates E2.

Each output directory contains:

- `results.csv` — one row per instance/method/case;
- `figure.pdf` — 300 DPI, vector;
- `run.json` — config, seed, versions, platform, git revision, elapsed time, summary.

`eval/runner.py` records the git revision as `null` when the working tree is not a git repository.

## Seeds

- Demo/full configs use seed 7.
- Instance identifiers are SHA-256 of canonicalised parameters, so a given
  `(family, n, rho, rho_wp, seed)` always maps to the same instance.
- E3 uses `seed + budget` for each PPO model.
- E4b uses `seed * 1000 + case`.
- Bootstrap intervals use seed 0 by default.

## Full configurations

`eval/configs/full/` increases instance counts, `n` ranges, and PPO budgets. These are the
manuscript settings. They were **not** run as part of the recorded demo and their numbers must not
be inferred from the demo table.

## Determinism caveats

- A* respects a wall-clock limit; results at the limit can vary slightly with machine load. The
  demo reports mean/p95 latency with a bootstrap interval for this reason.
- PPO training is seeded and CPU-only, but PyTorch kernels are not bitwise deterministic on every
  platform. Treat E3 as seed-level reproducible, not bitwise reproducible.
- SQLite and PostgreSQL can order ties differently; API contract tests assert content, not row
  order.

## Artifact

```bash
make package
```

writes `dist/skillgapai-research-2.0.0.zip` and a SHA-256 sidecar. The archive excludes `.venv`,
`node_modules`, `.next`, caches, databases, and `runs/`, and includes `MANIFEST.json` with a hash per
file. `docs/results/demo-summary.json` is committed separately so the reported demo numbers survive
outside the ignored `runs/` directory.
