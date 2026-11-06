# Claim–evidence map

Use this table when drafting the manuscript. Each claim points to the code and the experiment that
can falsify it. "Supported (demo)" means the demo artifact is consistent with the claim; it does not
mean a full-scale study has been run.

| # | Claim | Evidence | Status |
| --- | --- | --- | --- |
| C1 | The published `Σ p_j` objective cannot rank roadmaps of the same skill set. | `old_objective_invariance_check`; E4a (variance 0 on 20/20). | Proven constructively. |
| C2 | `Z = Σ w_j C_j` is order-sensitive and admits an admissible, consistent WSPT relaxation. | Proof in `docs/design.md`; `astar.py`; exact solver agreement tests. | Proven. |
| C3 | Exact search closes the small-instance gap; dispatch is close but not optimal. | E1: A* 0.00% vs WSPT 4.97% mean, n = 8–16. | Supported (demo). |
| C4 | Anytime A* respects a wall-clock budget with small memory at n up to 1000. | E2: ~10.1 s, 2.33 MB at n = 100; 100% timed-out by design. | Supported (demo). |
| C5 | Quality at large n is limited; the bound gap is not near-optimality. | E2: 68–98% gap to the precedence-free bound. | Reported as a limitation. |
| C6 | Masked PPO is a valid but data-inefficient baseline. | E3: 100% valid, 38.1% / 36.7% gap at 100 / 500 episodes vs WSPT 4.62%. | Supported (demo, n = 8, one seed). |
| C7 | Deterministic gates remove cycles and false edges without losing recoverable true edges. | E4b: precision 0.864 → 1.000, cycles 0.40 → 0.00, recall 0.944. | Supported on an offline injected-edge benchmark. |
| C8 | Suffix repair is close to full replanning and stable under failures. | E5: ~2% relative regret, τ ≈ 0.945, 40% trigger rate at ε = 3%. | Supported (demo, 5 seeds). |
| C9 | Budget and deadline shocks do not change the optimal order. | Derivation; E5 records zero regret as a consistency check. | Proven for the stated model. |
| C10 | The planned 12-learner study is underpowered for dz ≤ 0.8. | E6: 17.1 / 35.0 / 71.1% power; n = 34 for dz = 0.5. | Supported as a power calculation. |

## Explicit non-claims

- **No human treatment effect.** E6 collected no data. Do not write "learners improved".
- **No live-LLM precision/recall.** E4b is an offline surrogate with injected errors.
- **No state-of-the-art RL claim.** E3 is a small baseline, not a tuned agent.
- **No near-optimality at n ≥ 100.** E2 measures against a loose lower bound.
- **No cost-constrained complete plan.** The cap selects tasks; see ADR-0004.
- **No multi-machine or preemption model.** The formulation is single-machine, non-preemptive.
- **No production security audit.** Bearer auth and per-user scoping are implemented, but the
  deployment has not been penetration-tested.

## Suggested figure order

1. E4a — the motivating failure of the published objective.
2. E1 — optimality gap on small instances.
3. E2 — anytime scaling and the bound gap.
4. E4b — validator precision/recall and cycles.
5. E5 — replanning regret and stability.
6. E3 — RL data efficiency.
7. E6 — prospective power (clearly labelled, no data).
