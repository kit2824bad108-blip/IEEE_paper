# ADR-0002: Deterministic gates around every LLM output

**Status:** accepted (2026-10-16)

## Context

The pipeline uses a model for extraction, prerequisite proposals and role weights. Model output is
probabilistic, may reference skills outside the curated taxonomy, may propose cycles, and may
attach evidence that is not in the source document. Trusting it directly would make the planner's
graph unsound and the audit trail meaningless.

## Decision

Every model response must parse into a Pydantic schema, then pass deterministic gates:

1. evidence spans must lie inside the document and the quote must match the span;
2. taxonomy terms must resolve, with aliases;
3. confidence below 0.70 goes to human review, not to the graph;
4. self-loops are rejected;
5. edges that would create a cycle are rejected;
6. edges implied by an existing path are rejected as transitive;
7. contradictory reverse edges are resolved in favour of the higher-confidence direction;
8. unknown terms and schema failures are recorded, never dropped silently.

The model never writes to the database. A human review action is required for queued items.

## Consequences

- Precision is prioritised over recall: valid but uncertain edges wait for review.
- A malformed model response cannot corrupt the graph; it becomes a review item or an audit record.
- Recall is bounded by what the model proposes and by schema validity. E4b shows recall stays at
  0.944 after validation because malformed/unknown injections destroy the true edge upstream.
- Prompt hashes and model metadata are stored for every decision.

## Evidence

`sga_llm.prereq.validate_edge_proposals`, `sga_llm.extract`, and the API review endpoints. E4b:
precision 0.864 → 1.000, cycles 0.40 → 0.00 on the offline injected-edge benchmark.
