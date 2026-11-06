from __future__ import annotations

from sga_llm import FixtureLLM, TaxonomySkill, normalize_weights, weight_skills

from .conftest import load_fixture


def test_weights_are_clipped_and_normalized(taxonomy: list[TaxonomySkill]) -> None:
    client = FixtureLLM({"role": load_fixture("role_weights.json")})
    outcome = weight_skills(
        "Data Analyst",
        "Analyse product data.",
        ["python", "sql", "statistics", "data-viz"],
        taxonomy,
        client,
    )
    assert outcome.weights["statistics"] == 1.0
    assert outcome.weights["python"] < 1.0
    assert outcome.weights["data-viz"] == 0.0
    assert all(0.0 <= value <= 1.0 for value in outcome.weights.values())
    assert any(item.reason == "unknown_skill" for item in outcome.review)


def test_curated_fallback(taxonomy: list[TaxonomySkill]) -> None:
    outcome = weight_skills(
        "Data Analyst",
        "",
        ["python", "sql", "statistics"],
        taxonomy,
        None,
        curated_weights={"python": 0.8, "sql": 0.4, "statistics": 1.0},
    )
    assert outcome.weights == {"python": 0.8, "sql": 0.4, "statistics": 1.0}


def test_missing_curated_matrix_is_reviewed(taxonomy: list[TaxonomySkill]) -> None:
    outcome = weight_skills("Data Analyst", "", ["python"], taxonomy, None)
    assert outcome.weights == {"python": 0.0}
    assert outcome.review[0].reason == "no_curated_weights"


def test_normalize_zero_weights() -> None:
    assert normalize_weights({"a": 0.0, "b": 0.0}) == {"a": 0.0, "b": 0.0}
