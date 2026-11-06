from __future__ import annotations

from sga_synth import SKILL_POOL, distractor_terms, role_skill_matrix, synthetic_resume


def test_resume_is_deterministic_and_contains_skills() -> None:
    first = synthetic_resume(4)
    second = synthetic_resume(4)
    assert first == second
    assert "Experience" in first
    assert any(skill in first for skill in SKILL_POOL)


def test_distractors_are_present() -> None:
    terms = distractor_terms(1)
    resume = synthetic_resume(2, distractors=terms)
    assert all(term in resume for term in terms)


def test_role_matrix_normalizes_max_to_one() -> None:
    matrix = role_skill_matrix("Data Scientist", list(SKILL_POOL), seed=3)
    weights = matrix["Data Scientist"]
    assert max(weights.values()) == 1.0
    assert all(0.0 <= value <= 1.0 for value in weights.values())
    assert sum(1 for value in weights.values() if value > 0) == 8
