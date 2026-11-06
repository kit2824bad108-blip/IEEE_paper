# ADR-0004: A cost cap selects tasks; it does not constrain a complete plan

**Status:** accepted (2026-10-16)

## Context

A complete roadmap schedules every task in the goal set. Its total monetary cost is therefore the
sum of all task costs and does not depend on order. A "cost cap" applied to a complete plan is
either always satisfied or always violated; it cannot create a trade-off.

## Decision

Interpret the cap as a **selection budget**. `select_under_cap` builds a prerequisite-closed subset
by descending value density `w_j / (cost_j + ε)`, adding each task's unmet prerequisite closure when
the cap allows. The subset is then scheduled with the usual solver. `pareto_front` sweeps caps and
returns non-dominated `(total_cost, calendar_weeks, covered_weight)` points. The API includes the
selected task set and the interpretation note in the response.

Calendar mapping is separate: with a constant weekly budget `B`, `weeks = C / B`, so the same order
is optimal. With variable weekly budgets, `calendar_time` is a monotone piecewise-linear map.

## Consequences

- Dropping a task is explicit and auditable; it is never silently hidden inside a scheduling
  constraint.
- Coverage (fraction of role weight included) becomes a first-class objective.
- The model does not claim to solve a budget-constrained *complete* plan, which would be vacuous.
- Users who need "do everything under budget" must either raise the cap or accept partial coverage;
  the UI states which tasks were excluded.

## Evidence

`sga_core.multiobjective`, `packages/sga-core/tests/test_multiobjective.py`, and the roadmap API
response schema.
