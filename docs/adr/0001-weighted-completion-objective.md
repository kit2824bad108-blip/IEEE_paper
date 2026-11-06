# ADR-0001: Replace `Σ p_j` with weighted completion time

**Status:** accepted (2026-10-16)

## Context

The published formulation scored a roadmap by the sum of its task durations. Every complete
roadmap contains the same tasks, so the value is identical for every feasible order. The search
therefore had no signal: all linear extensions tied, and any reported improvement was noise or a
different objective in disguise.

## Decision

Use single-machine weighted completion time,

```
Z(π) = Σ_j w_j C_j(π),  C_j(π) = Σ_{k ≤_π j} p_k,
```

where `w_j` is the role-relevance weight. Keep `Σ p_j` only as a diagnostic in
`old_objective_invariance_check`.

## Consequences

- The objective is order-sensitive whenever weights vary.
- `Z` is additive over scheduled positions, which gives an admissible and consistent A* heuristic
  from the WSPT relaxation.
- The API must expose weights and explain them; a zero-weight skill can be scheduled last without
  changing `Z`, which is intentional.
- `Σ p_j` remains the makespan and is still reported as a secondary quantity, never as the
  optimisation target.

## Evidence

E4a: published variance exactly 0 on 20/20 instances; `Z` varies on 20/20. Unit tests assert the
same-order agreement and the zero variance of the old quantity.
