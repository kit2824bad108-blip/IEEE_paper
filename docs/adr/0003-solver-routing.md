# ADR-0003: Route by size; certify whenever exactness is impossible

**Status:** accepted (2026-10-15)

## Context

The problem is NP-hard. Exact DP is practical only for small `n`; CP-SAT scales further but can
consume an unbounded budget; beam A* is fast but not exact. Reporting a single heuristic order
without a bound would make quality claims unfalsifiable.

## Decision

`solve(instance, method="auto")` routes:

- `n ≤ 18`: DP (exact);
- `18 < n ≤ 50`: CP-SAT with a time limit;
- `n > 50`: anytime beam A* with a wall-clock limit and a certified lower bound.

Explicit methods remain available for experiments. Every `Solution` carries `SolverInfo` with
`name`, `gap`, `bound`, `expanded`, and `wall_ms`. `gap = (incumbent − bound) / incumbent`; a zero
gap is a proof of optimality for the A* path only when the open set is exhausted or the bound
reaches the incumbent.

## Consequences

- Interactive requests stay bounded; the response states whether the plan is proven optimal.
- Large-instance quality is measured against a lower bound, not against an unavailable optimum.
- The E2 gap can be large because the precedence-free bound is loose; this is reported rather than
  hidden.
- Exact cross-checks between DP, CP-SAT and A* are part of the test suite for small `n`.

## Evidence

`sga_core.routing`, `sga_core.astar`, `sga_core.cpsat`, `packages/sga-core/tests`. E1: A* closes the
gap to 0 on `n ≤ 16`; E2 reports the bound gap at 100–1000.
