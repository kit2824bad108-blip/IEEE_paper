# Design

## 1. Problem

A learner has a set of skills to acquire. Each skill `j` has an expected learning time `p_j > 0`,
a non-negative value weight `w_j`, and an optional monetary cost. A prerequisite DAG `G = (V, E)`
says that `(a, b) ∈ E` requires `a` before `b`. A roadmap is a linear extension `π` of `G`.

The planner minimises weighted completion time:

```
C_j(π) = Σ_{k at or before j in π} p_k
Z(π)   = Σ_j w_j C_j(π)
```

Single-machine, non-preemptive, no idle time. Idle time never helps a regular objective, so the
schedule is fully described by the order.

### Why the published objective was replaced

The earlier formulation scored `Z_old(π) = Σ_j p_j`. Every linear extension contains exactly the
same tasks, so `Z_old` is constant; it cannot rank two valid roadmaps. `old_objective_invariance_check`
samples linear extensions, recomputes both objectives, and returns the population variance of each.
The old variance is exactly `0.0` by construction; the new variance is positive whenever weights
are heterogeneous. E4a measures this on generated instances.

The replacement is not cosmetic. `Z` is additive over positions, which enables the admissible
A* heuristic below.

## 2. Solvers

| Solver | Use | Guarantee |
| --- | --- | --- |
| `solve_dp` | `n ≤ 18` | Exact; `O(2^n · n)` |
| `solve_cpsat` | `n ≤ 50` | Exact within the CP-SAT time limit; reports optimality |
| `solve_astar` | `n ≤ 18` | Exact |
| `solve_astar_anytime` | any `n` | Incumbent plus a certified lower-bound gap; beam- and time-bounded |
| `wspt_dispatch` | baseline / warm start | No optimality claim |
| `wspt_successor_aware` | baseline / incumbent | No optimality claim |

`solve(instance, method="auto")` routes by size: DP for very small instances, CP-SAT for medium,
anytime A* for large. The route is recorded in `Solution.solver`.

### A* heuristic

Dropping precedence yields the precedence-free single-machine problem, solved optimally by Smith's
rule (descending `w_j / p_j`). Starting from the current elapsed time, the weighted completion cost
of that relaxed order is a lower bound on any completion of the current state. It is also
consistent: scheduling any available task first is one feasible order of the relaxation. The
anytime variant keeps a bounded beam, seeds the incumbent with successor-aware WSPT, and certifies

```
gap = (incumbent − min f(open)) / incumbent
```

When the open set empties, the gap is zero and the incumbent is proven optimal.

### Replanning

`residual_instance` removes completed tasks and inflates failed durations by `failure_factor`
(default 1.5). `compare_replans` solves the residual twice: suffix repair freezes the in-progress
task, full replan may reorder everything remaining. Regret is `Z(repair) − Z(full) ≥ 0`; the
relative regret triggers a version bump above `ε_r = 0.03`. Kendall's τ between the two orders
measures stability. E5 reports both.

## 3. Multi-objective layer

With a constant weekly budget `B`, calendar completion is `C_j / B`, so `Z_calendar = Z / B`. The
same order is optimal. With variable weekly budgets, `calendar_time` is a monotone piecewise-linear
slot-filling map; monotonicity preserves the order for the weighted sum but is evaluated explicitly.

A cost cap on a **complete** roadmap is vacuous: every task is scheduled, so total cost is
constant. The implementation therefore treats the cap as a **selection** budget. `select_under_cap`
greedily adds prerequisite-closed, high-value task sets while the cap allows, then plans the
selected subset. `pareto_front` sweeps caps and returns the non-dominated `(cost, weeks, coverage)`
points. This interpretation is explicit in ADR-0004 and in the API response.

## 4. Grounded LLM pipeline

The model never writes to the database directly. Each stage has a Pydantic schema and a
deterministic gate:

1. **Extraction** — the model returns `raw_term`, `normalized_candidate`, `confidence`, and an
   evidence span. The span must be inside the source document and its quote must occur at that
   offset. Low confidence, unknown taxonomy terms, and failed spans are dropped or queued for
   review.
2. **Prerequisites** — edge proposals are normalized through the taxonomy lookup. Self-loops are
   rejected; unknown skills and low confidence go to review; edges that would create a cycle are
   rejected; edges implied by an already accepted path are rejected as transitive; contradictory
   reverse edges are rejected once one direction is accepted.
3. **Role weights** — values are clipped to `[0, 1]`, normalized, and low-confidence items are
   reviewed.

Every decision produces an `AuditRecord` with model name, prompt hash, timestamp, latency, and
token counts. When no LLM is configured, the API uses curated data and deterministic fixtures; it
does not fabricate model output.

## 5. API and persistence

FastAPI with SQLAlchemy 2.0. SQLite by default (`DATABASE_URL` can point at PostgreSQL). The
schema is created on startup for local use and is also available as an Alembic migration under
`infra/migrations`.

Errors are RFC 7807 `application/problem+json` with a stable `type`, `title`, `status`, `detail`,
and `instance`. Every route except `/health` requires `Authorization: Bearer $SGA_TOKEN` in the
default configuration.

Key resources:

| Method | Path | Meaning |
| --- | --- | --- |
| `POST` | `/api/v1/resumes/parse` | Upload a resume, extract grounded skills |
| `POST` | `/api/v1/gap-analysis` | Compare learner evidence with a role |
| `POST` | `/api/v1/roadmaps` | Create roadmap v1 |
| `GET` | `/api/v1/roadmaps/{id}` | Fetch a roadmap and its versions |
| `POST` | `/api/v1/roadmaps/{id}/events` | Preview/apply completion, failure, budget or deadline events |
| `GET` | `/api/v1/graph/{role_id}` | Role graph with edge status |
| `POST` | `/api/v1/graph/edges/review` | Approve/reject a queued edge |
| `GET` | `/api/v1/review-items` | Pending human review |
| `POST` | `/api/v1/benchmark/runs` | Run an evaluation configuration |
| `GET` | `/api/v1/benchmark/runs/{id}/results.csv` | Download per-instance results |

Responses that contain learner data are private and must not be cached by intermediaries.

## 6. Web client

Next.js 14 App Router, TypeScript, Tailwind. Seven pages:

- `/` — landing and system status
- `/onboarding` — learner profile and target role
- `/dashboard` — gap radar and recommended next steps
- `/roadmap` — ordered plan, prerequisites, costs
- `/roadmap/simulate` — failure/budget/deadline events and replan comparison
- `/admin/graph` — prerequisite review queue and edge decisions
- `/admin/benchmark` — evaluation runs and CSV download

The browser talks to the API through a same-origin catch-all route (`/api/[...path]`) so the
server-side token is never exposed to the client. The typed client lives in `src/lib/api.ts`.

## 7. Deliberate non-goals

- No learned policy is presented as a contribution; E3 is a baseline.
- No human-subject outcome is claimed; E6 is a power analysis.
- No claim is made that a particular commercial LLM passes the gates; E4b tests the validator with
  injected errors.
- No distributed or multi-machine scheduling; the model is explicitly single-machine.
