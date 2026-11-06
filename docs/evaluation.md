# Evaluation

All experiments are seeded and run through `python -m eval.cli`. Each run writes `results.csv`,
`figure.pdf`, and `run.json` (config, versions, platform, git revision, elapsed time, summary).
Demo configurations are for a laptop; full configurations are the manuscript configuration.

```bash
python -m eval.cli --experiment E1 --config demo --out runs/demo/E1 --seed 7
# or: make eval-demo
```

The results below are from `runs/demo` with seed 7 on 2026-10-18. They are **demo-scale** and must
not be presented as full-study estimates.

## E1 — Optimality gap against exact DP

**Question.** How far are dispatch heuristics from the exact optimum on small instances?

**Design.** 50 instances, `n ∈ {8, 10, 12, 14, 16}`, families `chains` and `layered`,
`rho_wp ∈ {−0.8, 0.0}`, `rho = 0.25`. Exact DP is the reference. Methods: WSPT, successor-aware
WSPT, anytime A* (beam 1024, 5 s). Paired Wilcoxon signed-rank with Holm correction over the two
comparisons; Cliff's delta as effect size.

**Demo result.**

| Method | Mean gap | Median gap | p95 gap | Proven optimal | Mean wall time |
| --- | ---: | ---: | ---: | ---: | ---: |
| WSPT | 4.97% | 3.09% | 13.84% | 100%* | 0.15 ms |
| WSPT successor-aware | 4.97% | 3.09% | 13.84% | 100%* | 0.19 ms |
| A* anytime | 0.00% | 0.00% | 0.00% | 100% | 0.86 ms |

\* The dispatch solvers report `gap=0` because they do not compute a bound; "proven optimal" for
those rows is not meaningful and should be ignored. A* vs WSPT: Holm-adjusted `p = 2.2e-8`,
Cliff's δ = −0.86 (A* better).

**Limitation.** `n ≤ 16` and only two families. The zero A* gap shows the exact search fits these
sizes; it says nothing about large instances. WSPT and successor-aware WSPT tie on this sample
because the tie-break rarely fires.

## E2 — Anytime scalability

**Question.** With a fixed 10 s budget, how does quality and memory scale?

**Design.** `n ∈ {100, 500, 1000}`, families `chains` and `layered`, one repeat each (6 runs).
Beam 1024, time limit 10 s. Quality is measured against `wspt_lower_bound`, the optimal
precedence-free relaxation. Peak memory is traced for the `n = 100` runs only.

**Demo result.**

| n | Mean wall time | p95 wall time | Mean gap to bound | Timed out | Peak traced memory |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 10.24 s | 10.45 s | 68.37% | 100% | 2.33 MB |
| 500 | 10.05 s | 10.06 s | 97.70% | 100% | not measured |
| 1000 | 10.13 s | 10.21 s | 91.66% | 100% | not measured |

**Reading.** The search reliably respects the wall-clock budget and memory stays small. The gap to
the bound is large because the precedence-free bound is weak on precedence-heavy graphs: dropping
chains lets high-value tasks run unrealistically early. This experiment does **not** establish
near-optimality at these sizes.

**Limitation.** One repeat per cell, no CP-SAT reference at n ≥ 100 (intractable), and memory
measured only at n = 100. The full config uses 3 repeats and n up to 5000.

## E3 — Masked PPO baseline

**Question.** How much experience does a model-free policy need to approach dispatch?

**Design.** 40 training instances, 10 held-out, `n = 8`, four graph families, `rho_wp = −0.4`.
Gymnasium environment exposes the scheduled mask, availability mask, and normalized task features.
Masked PPO (`sb3-contrib`) prevents invalid actions during both rollout and evaluation. Budgets are
training episodes (100 and 500). Exact DP is the gap reference.

**Demo result.**

| Method | Mean gap | Median gap | Valid plans | Training time |
| --- | ---: | ---: | ---: | ---: |
| WSPT | 4.62% | 0.00% | 100% | — |
| PPO, 100 episodes | 38.14% | 31.14% | 100% | 2.9 s |
| PPO, 500 episodes | 36.75% | 25.91% | 100% | 9.8 s |

**Reading.** On this tiny demo the policy is valid but far from dispatch, and 5× more experience
does not close the gap. This is a data-efficiency baseline, not a tuned RL result. Action masking
is what makes the valid rate 100%; without it the same budget produced zero valid plans.

**Limitation.** `n = 8` only; no hyperparameter search; one seed; 500 episodes is small. The full
configuration uses `n = 10`, 200 training instances, and budgets up to 20,000 episodes.

## E4 — Objective invariance and edge validation

### E4a: published objective is constant

**Design.** 20 instances, `n ∈ {8, 10, 12, 14}`, four families, 200 random topological orders each.
For every order recompute `Σ p_j` and `Z`.

**Demo result.** Published variance is **0.0** on 20/20 instances (and exactly 0 by construction).
`Z` varies on 20/20; maximum spread 135.40; mean variance 276.21.

This is a constructive refutation, not a statistical test: the old quantity is invariant for any
weight vector because the task multiset is fixed.

### E4b: deterministic edge validation

**Design.** 20 repeated cases over an 8-skill taxonomy with 8 verified direct edges. Each case
injects a contradictory reverse edge at confidence 0.8, an unknown skill, a malformed proposal, and
low-confidence reverse candidates. The raw accepted set is compared with the validated set.

**Important:** this is an **offline injected-edge benchmark**. No LLM is called. It measures the
validator, not model quality.

**Demo result.**

| Metric | Raw proposals | Validated |
| --- | ---: | ---: |
| Precision | 0.864 | **1.000** |
| Recall | 0.944 | **0.944** |
| Cycle rate | 0.400 | **0.000** |
| Review items per case | — | 1.8 |

Recall does not improve because malformed/unknown injections destroy the true edge; no validator
can recover a proposal that is absent. Precision and acyclicity improve without sacrificing the
recoverable true edges.

**Limitation.** The surrogate's error distribution is hand-designed. A real deployment must log
model outputs and measure precision/recall against expert-curated edges.

## E5 — Event-driven replanning

**Question.** How much objective quality is lost by freezing the in-progress task, and how stable
is the plan?

**Design.** 5 seeds, `n = 40`, layered family, 25% completed. A learner is modelled as having
jumped to a low-priority runnable task. Failure-low: one failed task; failure-high: 20% of remaining
tasks fail (duration ×1.5). Suffix repair vs full replan, anytime A* solver, threshold ε = 3%.
Budget-cut (weekly budget ×0.5) and deadline-shift (calendar origin +25% of total duration) are
derivation checks: both rescale or shift `Z` by an order-invariant constant.

**Demo result.**

| Profile | Mean relative regret | p95 regret | Mean Kendall τ | Trigger rate | Mean latency |
| --- | ---: | ---: | ---: | ---: | ---: |
| Failure-low | 2.22% | 4.47% | 0.948 | 40% | 2.78 s |
| Failure-high | 2.00% | 4.10% | 0.944 | 40% | 2.80 s |
| Budget-cut | 0.00% | 0.00% | 1.000 | 0% | 2.93 s |
| Deadline-shift | 0.00% | 0.00% | 1.000 | 0% | — |

**Reading.** Suffix repair loses about 2% versus full replanning while keeping the plan stable. At
a 3% threshold, 40% of failure cases cross the trigger; the rest keep the current version. The zero
regret for budget/deadline is a derivation check, not an empirical win.

**Limitation.** The jump-ahead scenario is a stress case. A learner who follows the plan exactly
produces even smaller regret. The demo uses 5 seeds and one family.

## E6 — Prospective power analysis

**Question.** Is the planned four-week within-subjects study adequately powered?

**Design.** Paired one-sample t-test on within-learner differences, α = 0.05, 2,000 simulated
samples per cell, effect sizes dz ∈ {0.3, 0.5, 0.8}, learners 8–40. **No learner data were
collected.** Every row is labelled `prospective: true`.

**Demo result.**

| dz | Power at 12 learners | Learners needed for 80% |
| ---: | ---: | ---: |
| 0.3 | 17.1% | not reached by n = 40 |
| 0.5 | 35.0% | 34 |
| 0.8 | 71.1% | 16 |

**Reading.** The protocol minimum of 12 learners is underpowered for all three effects. Either
recruit at least 34 learners for a medium effect, or pre-register a larger effect and accept the
corresponding risk. This is a planning result, not a treatment effect.

**Limitation.** The simulation assumes normal, independent differences and no attrition. The
protocol should add a dropout allowance (see `docs/protocol.md`).

## Statistical policy

- Paired comparisons: two-sided Wilcoxon signed-rank, α = 0.05.
- Multiple comparisons: Holm–Bonferroni within an experiment family.
- Effect size: Cliff's delta for paired methods.
- Uncertainty: percentile bootstrap (2,000 resamples) for latency quantiles.
- Every run records package versions, platform, git revision, seed, config, and elapsed time.
