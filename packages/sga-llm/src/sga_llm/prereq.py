"""Stage 2: LLM-proposed prerequisite edges, deterministic validation.

Cycle rejection, transitive pruning and curated-conflict flagging happen here,
not in the model.  Low-confidence edges go to the human review queue.
"""

from __future__ import annotations

import networkx as nx

from .client import LLMClient, LLMError
from .prompts import PROMPT_PREREQ, prompt_hash
from .schemas import (
    ApprovedEdge,
    AuditRecord,
    PrereqEdgeProposal,
    PrereqOutcome,
    PrereqResponse,
    RejectedEdge,
    ReviewItem,
    TaxonomySkill,
)

DEFAULT_EDGE_THRESHOLD = 0.70


def _audit(llm: LLMClient, system_prompt: str) -> list[AuditRecord]:
    calls = getattr(llm, "calls", None)
    if calls:
        latest = calls[-1]
        if isinstance(latest, AuditRecord):
            return [latest.model_copy(update={"stage": "prereq"})]
    return [AuditRecord(model=llm.model, prompt_hash=prompt_hash(system_prompt), stage="prereq")]


def _lookup(taxonomy: list[TaxonomySkill]) -> dict[str, str]:
    lookup: dict[str, str] = {}
    for skill in taxonomy:
        for key in [skill.skill_id, skill.name, *skill.aliases]:
            lookup[key.casefold().strip()] = skill.skill_id
    return lookup


def validate_edge_proposals(
    proposals: list[PrereqEdgeProposal],
    taxonomy: list[TaxonomySkill],
    curated_edges: list[tuple[str, str]] | None = None,
    *,
    confidence_threshold: float = DEFAULT_EDGE_THRESHOLD,
    audit: list[AuditRecord] | None = None,
) -> PrereqOutcome:
    """Filter proposals; only safe, confident edges are approved."""
    lookup = _lookup(taxonomy)
    graph = nx.DiGraph()
    graph.add_nodes_from(skill.skill_id for skill in taxonomy)
    for curated_prereq, curated_successor in curated_edges or []:
        graph.add_edge(curated_prereq, curated_successor)

    approved: list[ApprovedEdge] = []
    review: list[ReviewItem] = []
    rejected: list[RejectedEdge] = []
    candidates: list[ApprovedEdge] = []

    for proposal in sorted(proposals, key=lambda item: -item.confidence):
        prereq_id = lookup.get(proposal.prereq.casefold().strip())
        successor_id = lookup.get(proposal.successor.casefold().strip())
        if prereq_id is None or successor_id is None:
            review.append(
                ReviewItem(
                    kind="edge",
                    reason="unknown_skill",
                    confidence=proposal.confidence,
                    payload=proposal.model_dump(),
                    prompt_hash=prompt_hash(PROMPT_PREREQ),
                )
            )
            continue
        if prereq_id == successor_id:
            rejected.append(
                RejectedEdge(
                    prereq=prereq_id,
                    successor=successor_id,
                    reason="self_loop",
                    confidence=proposal.confidence,
                )
            )
            continue
        if graph.has_edge(successor_id, prereq_id):
            review.append(
                ReviewItem(
                    kind="edge",
                    reason="conflicts_with_approved_edge",
                    confidence=proposal.confidence,
                    payload={
                        **proposal.model_dump(),
                        "prereq": prereq_id,
                        "successor": successor_id,
                    },
                    prompt_hash=prompt_hash(PROMPT_PREREQ),
                )
            )
            continue
        if proposal.confidence < confidence_threshold:
            review.append(
                ReviewItem(
                    kind="edge",
                    reason="below_confidence_threshold",
                    confidence=proposal.confidence,
                    payload={
                        **proposal.model_dump(),
                        "prereq": prereq_id,
                        "successor": successor_id,
                    },
                    prompt_hash=prompt_hash(PROMPT_PREREQ),
                )
            )
            continue
        if nx.has_path(graph, successor_id, prereq_id):
            path = nx.shortest_path(graph, source=successor_id, target=prereq_id)
            rejected.append(
                RejectedEdge(
                    prereq=prereq_id,
                    successor=successor_id,
                    reason="cycle: " + " -> ".join([*path, successor_id]),
                    confidence=proposal.confidence,
                )
            )
            continue

        graph.add_edge(prereq_id, successor_id)
        candidates.append(
            ApprovedEdge(
                prereq=prereq_id,
                successor=successor_id,
                confidence=proposal.confidence,
                source="llm",
                rationale=proposal.rationale,
            )
        )

    # Transitive reduction after all confident candidates are known, so the
    # result does not depend on the model's output order.  If an edge is still
    # reachable without itself, it is redundant.
    for edge in candidates:
        graph.remove_edge(edge.prereq, edge.successor)
        if nx.has_path(graph, edge.prereq, edge.successor):
            rejected.append(
                RejectedEdge(
                    prereq=edge.prereq,
                    successor=edge.successor,
                    reason="transitive_redundant",
                    confidence=edge.confidence,
                )
            )
        else:
            graph.add_edge(edge.prereq, edge.successor)
            approved.append(edge)

    return PrereqOutcome(approved=approved, review=review, rejected=rejected, audit=audit or [])


def propose_edges(
    skill_ids: list[str],
    taxonomy: list[TaxonomySkill],
    curated_edges: list[tuple[str, str]] | None,
    llm: LLMClient,
    *,
    confidence_threshold: float = DEFAULT_EDGE_THRESHOLD,
) -> PrereqOutcome:
    """Ask the model for edges, then validate them deterministically."""
    names = {skill.skill_id: skill.name for skill in taxonomy}
    listing = "\n".join(f"- {names.get(skill_id, skill_id)}" for skill_id in skill_ids)
    try:
        payload = llm.complete_json(
            PROMPT_PREREQ,
            f"Candidate skills:\n{listing}",
            stage="prereq",
        )
        parsed = PrereqResponse.model_validate(payload)
    except (LLMError, ValueError) as error:
        return PrereqOutcome(
            review=[
                ReviewItem(
                    kind="edge",
                    reason=f"prereq_failed: {error}",
                    payload={"skills": skill_ids},
                    prompt_hash=prompt_hash(PROMPT_PREREQ),
                )
            ],
            audit=_audit(llm, PROMPT_PREREQ),
        )
    return validate_edge_proposals(
        parsed.edges,
        taxonomy,
        curated_edges,
        confidence_threshold=confidence_threshold,
        audit=_audit(llm, PROMPT_PREREQ),
    )
