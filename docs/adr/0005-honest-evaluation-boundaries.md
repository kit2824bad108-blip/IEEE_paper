# ADR-0005: Label surrogates and do not report uncollected data

**Status:** accepted (2026-10-18)

## Context

The artifact contains an LLM pipeline and a planned human study. Running a live model is
non-deterministic and requires credentials; running a human study requires ethics approval and
participants. It is tempting to fill the resulting gaps with plausible numbers.

## Decision

- E4b runs an **offline injected-edge benchmark** and says so in the summary, figure, CSV, and
  documentation. It measures the validator, not a model.
- E6 is a **prospective power analysis**. Every row carries `prospective: true`; the summary states
  `data_collected: false`. No treatment effect is reported.
- E3 is a baseline, not a tuned contribution; its small demo budget is stated.
- E2 reports the gap to a lower bound, not to an optimum, and names the bound.
- Demo results are separated from full configurations; full configurations were not run.

## Consequences

- The artifact is reproducible and honest, but some claims remain open until a live-model study and
  a human study are run.
- Reviewers can distinguish validator behaviour from model quality and planning results from
  treatment effects.
- Any future live run must add its own config, seed, audit records, and results; it must not
  overwrite the surrogate labels.

## Evidence

`eval/experiments/e4.py`, `eval/experiments/e6.py`, `eval/experiments/e3.py`, `docs/evaluation.md`,
and `docs/protocol.md`.
