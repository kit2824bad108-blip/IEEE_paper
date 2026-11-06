from __future__ import annotations

from sga_llm import (
    FixtureLLM,
    PrereqEdgeProposal,
    TaxonomySkill,
    propose_edges,
    validate_edge_proposals,
)

from .conftest import load_fixture


def test_cycle_is_rejected_with_path(taxonomy: list[TaxonomySkill]) -> None:
    payload = load_fixture("prereq_cycle.json")
    client = FixtureLLM({"prereq": payload})
    outcome = propose_edges(
        ["python", "sql", "statistics"], taxonomy, curated_edges=[], llm=client
    )
    assert len(outcome.approved) == 2
    assert len(outcome.rejected) == 1
    assert "cycle" in outcome.rejected[0].reason
    assert "statistics -> python" in outcome.rejected[0].reason


def test_transitive_edge_is_pruned(taxonomy: list[TaxonomySkill]) -> None:
    client = FixtureLLM({"prereq": load_fixture("prereq_transitive.json")})
    outcome = propose_edges(["python", "sql", "statistics"], taxonomy, [], client)
    assert len(outcome.approved) == 2
    assert outcome.rejected[0].reason == "transitive_redundant"


def test_low_confidence_edge_goes_to_review(taxonomy: list[TaxonomySkill]) -> None:
    client = FixtureLLM({"prereq": load_fixture("prereq_low_confidence.json")})
    outcome = propose_edges(["python", "sql"], taxonomy, [], client)
    assert not outcome.approved
    assert outcome.review[0].reason == "below_confidence_threshold"


def test_curated_conflict_goes_to_review(taxonomy: list[TaxonomySkill]) -> None:
    proposals = [
        PrereqEdgeProposal(
            prereq="SQL", successor="Python", confidence=0.95, rationale="Reverse."
        )
    ]
    outcome = validate_edge_proposals(
        proposals, taxonomy, curated_edges=[("python", "sql")]
    )
    assert not outcome.approved
    assert outcome.review[0].reason == "conflicts_with_approved_edge"


def test_unknown_skill_goes_to_review(taxonomy: list[TaxonomySkill]) -> None:
    proposals = [
        PrereqEdgeProposal(
            prereq="Python", successor="Quantum Weaving", confidence=0.95, rationale="?"
        )
    ]
    outcome = validate_edge_proposals(proposals, taxonomy, [])
    assert outcome.review[0].reason == "unknown_skill"


def test_self_loop_is_rejected(taxonomy: list[TaxonomySkill]) -> None:
    proposals = [
        PrereqEdgeProposal(prereq="Python", successor="Python", confidence=1.0, rationale="")
    ]
    outcome = validate_edge_proposals(proposals, taxonomy, [])
    assert outcome.rejected[0].reason == "self_loop"


def test_valid_edge_is_approved(taxonomy: list[TaxonomySkill]) -> None:
    proposals = [
        PrereqEdgeProposal(
            prereq="Python", successor="SQL", confidence=0.88, rationale="Programming first."
        )
    ]
    outcome = validate_edge_proposals(proposals, taxonomy, [])
    assert len(outcome.approved) == 1
    assert outcome.approved[0].source == "llm"
