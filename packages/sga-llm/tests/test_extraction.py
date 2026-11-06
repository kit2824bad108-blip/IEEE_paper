from __future__ import annotations

from sga_llm import FixtureLLM, TaxonomySkill, curated_extract, extract_skills

from .conftest import load_fixture


def _client(name: str) -> FixtureLLM:
    return FixtureLLM({"extract": load_fixture(name)})


def test_valid_extraction_is_accepted(resume_text: str, taxonomy: list[TaxonomySkill]) -> None:
    outcome = extract_skills(resume_text, taxonomy, _client("extract_ok.json"))
    assert {skill.skill_id for skill in outcome.accepted} == {"python", "sql", "data-viz"}
    assert not outcome.review
    assert all(skill.evidence.quote for skill in outcome.accepted)
    assert outcome.audit[0].stage == "extract"


def test_injected_skills_are_dropped_by_span_gate(
    resume_text: str, taxonomy: list[TaxonomySkill]
) -> None:
    outcome = extract_skills(resume_text, taxonomy, _client("extract_injected.json"))
    assert {skill.skill_id for skill in outcome.accepted} == {"python"}
    assert len(outcome.dropped) == 3
    assert {item.raw_term for item in outcome.dropped} == {
        "Quantum Spreadsheet Orchestration",
        "Neural SQL Telepathy",
        "Blockchain Regression Alchemy",
    }
    assert all("span_gate" in item.reason for item in outcome.dropped)


def test_low_confidence_is_dropped(resume_text: str, taxonomy: list[TaxonomySkill]) -> None:
    outcome = extract_skills(resume_text, taxonomy, _client("extract_low_confidence.json"))
    assert not outcome.accepted
    assert outcome.dropped[0].reason == "confidence_gate"


def test_unresolved_term_goes_to_review(
    resume_text: str, taxonomy: list[TaxonomySkill]
) -> None:
    payload = {
        "skills": [
            {
                "raw_term": "Python",
                "normalized_candidate": "Quantum Basket Weaving",
                "confidence": 0.95,
                "span": {"start": 0, "end": 6, "quote": "Python"},
            }
        ]
    }
    outcome = extract_skills(
        resume_text, taxonomy, FixtureLLM({"extract": payload})
    )
    assert not outcome.accepted
    assert outcome.review[0].reason == "unresolved_taxonomy"


def test_curated_fallback_extracts_without_an_llm(
    resume_text: str, taxonomy: list[TaxonomySkill]
) -> None:
    outcome = curated_extract(resume_text, taxonomy, "resume-1")
    identifiers = {skill.skill_id for skill in outcome.accepted}
    assert {"python", "sql", "statistics", "data-viz"} <= identifiers
    assert outcome.audit[0].model == "curated"
    for skill in outcome.accepted:
        span = resume_text[skill.evidence.start : skill.evidence.end].lower()
        assert span in skill.evidence.quote.lower()


def test_malformed_response_is_review_not_crash(
    resume_text: str, taxonomy: list[TaxonomySkill]
) -> None:
    outcome = extract_skills(
        resume_text, taxonomy, FixtureLLM({"extract": {"unexpected": True}})
    )
    assert not outcome.accepted
    assert "extraction_failed" in outcome.review[0].reason
