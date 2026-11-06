# SkillGapAI — Research Edition

A reproducible research artifact for **precedence-constrained, weighted learning-roadmap planning**:
grounded skill extraction, deterministic gap analysis, exact and anytime schedulers, event-driven
replanning, multi-objective selection, and a six-experiment evaluation harness.

The repository is deliberately split into a pure optimisation core, a grounded LLM layer, an API,
a web client, and an evaluation harness. Every reported number is produced by code in this
repository; there is no hand-entered result table.

## What is inside

| Path | Purpose |
| --- | --- |
| `packages/sga-core` | DAG validation, `Z = Σ w_j C_j`, DP / CP-SAT / A* / WSPT solvers, replanning, Pareto selection |
| `packages/sga-synth` | Seeded benchmark generator, four graph families, ground-truth export |
| `packages/sga-llm` | Schema-gated extraction, evidence-span checks, prerequisite validation, role weights |
| `packages/sga-rl` | Gymnasium environment and masked-PPO baseline used by E3 |
| `apps/api` | FastAPI + SQLAlchemy service, RFC 7807 errors, migrations, seed data |
| `apps/web` | Next.js 14 app: landing, onboarding, dashboard, roadmap, simulator, graph admin, benchmark admin |
| `eval` | E1–E6 harness, statistics, figures, demo/full configurations |
| `infra` | Alembic migration and curated seed JSON |
| `scripts` | Cross-platform task runner and artifact packaging |

## Quick start

Requirements: Python 3.11–3.12 and Node 20+. The task runner is plain Python; `make` is optional.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -U pip            # Windows
# .venv/bin/python -m pip install -U pip              # macOS/Linux

.venv/Scripts/pip install -e packages/sga-core -e packages/sga-synth \
  -e packages/sga-llm -e packages/sga-rl -e apps/api
# macOS/Linux: .venv/bin/pip install -e ...

cp .env.example .env
cd apps/web && npm ci && cd ../..
```

Run the API and the web client in two terminals:

```bash
.venv/Scripts/python -m uvicorn app.main:app --app-dir apps/api --reload --port 8000
cd apps/web && npm run dev
```

Open <http://localhost:3000>. The API docs are at <http://localhost:8000/docs>. On first start the
API creates the schema and seeds the curated taxonomy. Set `SGA_TOKEN` and send it as
`Authorization: Bearer …`; the bundled dev value is `dev-token`.

> `scripts/tasks.py` uses the interpreter that launches it; run it with your virtual environment's
> Python. The Makefile uses `.venv/Scripts/python` on Windows and `.venv/bin/python` elsewhere.

## Verification

```bash
python scripts/tasks.py test          # 389 tests
python scripts/tasks.py lint          # ruff + mypy (strict)
python scripts/tasks.py web-check     # tsc --noEmit + next build
python scripts/tasks.py eval-demo     # E1–E6, writes runs/demo/<E>
python scripts/tasks.py package       # dist/skillgapai-research-2.0.0.zip + SHA-256
```

Equivalent `make test`, `make lint`, `make web-check`, `make eval-demo`, and `make package`
targets exist for environments with make.

At the time of writing: **389 tests pass**, core coverage is **92%**, and ruff/mypy/typecheck/build
are clean. Exact commands and observed output are recorded in [docs/BUILD_LOG.md](docs/BUILD_LOG.md).

## Demo results (seed 7, 2026-10-18)

These are the output of `make eval-demo`, not literature values. The demo is sized for a laptop;
the full configurations in `eval/configs/full/` are the ones intended for the manuscript.

| Experiment | Demo result | Reading |
| --- | --- | --- |
| E1 optimality gap | A* anytime **0.00%** mean gap, 100% proven optimal (n = 8–16); WSPT **4.97%** | Exact search closes the small-instance gap; dispatch is close but not optimal. |
| E2 scalability | 10 s budget; gap to the precedence-free bound **68.4 / 97.7 / 91.7%** at n = 100 / 500 / 1000; peak traced memory 2.33 MB at n = 100 | The bound is loose on precedence-heavy graphs; large-instance quality is limited by the time budget, not by memory. |
| E3 masked PPO | **38.1%** gap after 100 episodes, **36.7%** after 500; WSPT **4.62%**; 100% valid plans | A model-free policy is far less data-efficient than dispatch on this small demo; this is a baseline, not a tuned result. |
| E4a objective invariance | Published `Σ p_j` variance **0.0** on 20/20 instances; new `Z` varies on 20/20, max spread **135.4** | The published objective cannot distinguish orders of the same skill set; the new objective can. |
| E4b edge validation | Precision **0.864 → 1.000**, cycles **0.40 → 0.00**, recall **0.944**, 1.8 review items/case | Deterministic validation removes cycles and false edges; recall loss comes from malformed/unknown proposals that no validator can recover. Offline injected edge cases, **no LLM call**. |
| E5 replanning | Relative regret **2.22%** (low failure) / **2.00%** (high failure); Kendall τ **0.948 / 0.944**; 40% trigger rate at ε = 3% | Suffix repair is close to full replanning and stable; budget/deadline shocks are order-invariant by construction (0% regret). |
| E6 power analysis | At 12 learners, power **17.1 / 35.0 / 71.1%** for dz = 0.3 / 0.5 / 0.8; n = 34 needed for dz = 0.5 | **No learner data were collected.** The protocol minimum of 12 is underpowered for all three effects. |

Full tables, per-instance CSV and 300-DPI figures are regenerated under `runs/demo/<E>/`; a
committed copy of the summary lives in [docs/results/demo-summary.json](docs/results/demo-summary.json).
Read [docs/evaluation.md](docs/evaluation.md) for the protocol and the limitations that qualify
each row.

## Design in one page

The planning problem is single-machine scheduling with precedence constraints. A roadmap is a
linear extension of the prerequisite DAG. Its cost is

```
Z(π) = Σ_j w_j C_j(π),    C_j(π) = Σ_{k at or before j in π} p_k
```

The published formulation used `Σ_j p_j`, which is constant for every linear extension and
therefore cannot rank plans. `sga_core.old_objective_invariance_check` demonstrates this
constructively. The new objective is additive in the schedule, so A* can use a WSPT relaxation as
an admissible and consistent heuristic. DP is exact for small `n`, CP-SAT is the exact fallback,
and anytime beam A* returns a certified gap when time binds.

The LLM layer is deliberately narrow: extraction, prerequisite proposals and role weights. Every
response is validated by Pydantic, normalized against a curated taxonomy, checked for verbatim
evidence, and passed through deterministic cycle/transitivity/confidence gates. Low-confidence or
unknown items go to a human review queue; they are never silently accepted.

See [docs/design.md](docs/design.md) and the ADRs in [docs/adr](docs/adr) for the decisions and
their trade-offs.

## Honest limitations

- The demo experiments are small. E2's bound gap and E3's PPO gap are not evidence of
  state-of-the-art performance; the full configurations must be run before any such claim.
- E4b is an **offline injected-edge benchmark**. It tests the validator, not a particular LLM.
- E6 is a **prospective power analysis**. No human-subject data were collected, and no treatment
  effect is reported.
- The cost cap is a **selection** budget, not a constraint on a complete plan: every complete
  roadmap schedules every task, so its total cost is constant. This interpretation is recorded in
  ADR-0004.
- SQLite is the default for local use; PostgreSQL is supported through `DATABASE_URL` but is not
  exercised by the default CI job.

## License

MIT — see [LICENSE](LICENSE).
