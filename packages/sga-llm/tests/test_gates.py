from __future__ import annotations

from sga_llm import TaxonomySkill, normalize_term, verify_span


def test_exact_span_is_verified() -> None:
    source = "Built Python pipelines and wrote SQL."
    check = verify_span(source, "Python", source.index("Python"), source.index("Python") + 6)
    assert check.span is not None
    assert check.score == 1.0


def test_fuzzy_span_tolerates_whitespace() -> None:
    source = "Created dashboards   with data visualization tools."
    check = verify_span(source, "created dashboards with data visualization")
    assert check.span is not None
    assert check.reason in {"verified_exact", "verified_fuzzy_window"}


def test_missing_span_is_rejected() -> None:
    check = verify_span("Built Python pipelines.", "Quantum Spreadsheet Orchestration")
    assert check.span is None
    assert check.reason == "span_not_found"


def test_span_outside_bounds_falls_back_to_search() -> None:
    source = "Built Python pipelines."
    check = verify_span(source, "Python", 999, 1005)
    assert check.span is not None


def test_alias_normalizes(taxonomy: list[TaxonomySkill]) -> None:
    result = normalize_term("py", taxonomy)
    assert result.skill_id == "python"
    assert result.score == 1.0


def test_unknown_term_is_unresolved(taxonomy: list[TaxonomySkill]) -> None:
    result = normalize_term("underwater basket weaving", taxonomy)
    assert result.skill_id is None
    assert result.reason == "below_threshold"


def test_near_tie_is_ambiguous() -> None:
    taxonomy = [
        TaxonomySkill(skill_id="a", name="data analysis"),
        TaxonomySkill(skill_id="b", name="data analyses"),
    ]
    result = normalize_term("data analys", taxonomy)
    assert result.ambiguous
    assert result.skill_id is None
