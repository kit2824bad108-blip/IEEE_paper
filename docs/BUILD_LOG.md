# Build log

A chronological record of what was built, what broke, and how it was verified. Dates are local.

## 2026-10-15 — foundation

- Created the monorepo layout: `packages/sga-core`, `packages/sga-synth`, `packages/sga-llm`,
  `apps/api`, `apps/web`, `eval`, `infra`.
- Implemented the `Instance` / `Solution` contracts and recomputed `Z` from the returned order, so
  no solver can report bookkeeping that disagrees with its plan.
- Implemented DP, CP-SAT, exact A*, anytime beam A*, WSPT, successor-aware WSPT, and the
  precedence-free lower bound.
- Added invariant and property tests for linear extensions, completion times, objective
  recomputation, and solver agreement on small instances.

## 2026-10-16 — replanning, multi-objective, grounding

- Added residual-instance replanning, suffix repair vs full replan, regret, Kendall τ, and the
  3% trigger.
- Added calendar mapping and the selection interpretation of cost caps; documented why a cap on a
  complete plan is vacuous.
- Implemented extraction, prerequisite and role-weight stages with Pydantic schemas, evidence
  spans, taxonomy normalization, confidence gates, cycle rejection, transitive pruning, and review
  queues.
- Fixed an over-strict schema that rejected out-of-range role weights instead of clipping them.

## 2026-10-17 — API, web, harness

- FastAPI service with SQLAlchemy models, RFC 7807 errors, bearer auth, seed data, and the Alembic
  migration. API contract tests cover auth, problem+json, gap analysis, roadmaps, review, and
  benchmark runs.
- Next.js client with seven pages and a same-origin API proxy; `tsc --noEmit` and `next build`
  pass.
- E1–E6 harness with shared statistics, bootstrap intervals, Holm correction, and per-run
  metadata.
- Added masked PPO (`sb3-contrib`) after an unmasked PPO run produced **zero valid plans** at the
  demo budget. Masking is not a cosmetic change: it makes the baseline comparable.

## 2026-10-18 — integration and verification

Problems found and fixed:

1. **pytest module collisions.** Every package had `tests/__init__.py`, so `tests.conftest` from
   `apps/api` shadowed the package conftests. Removed the `__init__.py` files and set
   `--import-mode=importlib`. Result: 389 tests collect and pass.
2. **Mypy strictness against untyped libraries.** `gymnasium` is untyped, so subclassing `gym.Env`
   produced `Cannot subclass Any`. Set `disallow_subclassing_any = false` and excluded test
   directories from the mypy file set; all production modules remain strictly typed.
3. **E4b produced no cycles.** The injected direction error replaced the true edge, leaving a DAG.
   Changed the injection to emit a contradictory reverse edge at confidence 0.8, which is what a
   model actually does. Raw cycle rate became 0.40 and validated cycle rate 0.00.
4. **E5 produced zero regret.** The in-progress task was always the next task in the original plan,
   so suffix repair was not a restriction. Changed the scenario to a learner who jumps to a
   low-priority runnable task; regret is now ~2% and the trigger rate 40%.
5. **E3 figure crash.** All valid-rate or gap values can be zero; log scale rejects that. Switched
   the gap axis to symlog.
6. **E3 initial run had zero valid plans.** Fixed by masked PPO, not by relaxing the metric.
7. **`bootstrap_ci` missing.** E2 imported a helper that had not been written. Implemented it and
   added tests.
8. **`SolverInfo.timed_out` does not exist.** E2 inferred timeout from wall time instead of
   inventing a field.

## Verification snapshot

| Check | Result |
| --- | --- |
| `pytest` | **389 passed**, 143 s |
| `pytest --cov` | **92%** core coverage |
| `ruff check .` | clean |
| `mypy` | clean (64 source files checked) |
| `apps/web`: `tsc --noEmit` | clean |
| `apps/web`: `next build` | clean |
| `python scripts/tasks.py eval-demo` | E1–E6 complete, seed 7 (make is not installed on the reference Windows host) |
| Alembic upgrade | applies to an empty SQLite database |

## Known gaps

- Full experiment configurations were not run.
- PostgreSQL path is configured but not covered by the default CI job.
- E4b uses an offline injected-edge surrogate; no live LLM precision/recall is claimed.
- E6 collected no human data.
- Windows-only local verification; CI covers Ubuntu with the same commands.
