"""Synthetic resumes, distractor skills and role-skill matrices.

These fixtures keep the grounding tests on the same input distribution as the
benchmark generator.
"""

from __future__ import annotations

import random

SKILL_POOL: tuple[str, ...] = (
    "Python",
    "SQL",
    "pandas",
    "scikit-learn",
    "statistics",
    "data visualization",
    "Docker",
    "AWS",
    "NLP",
    "Java",
    "Excel",
    "communication",
    "A/B testing",
    "Spark",
)

TEMPLATE_HEADER = "Jordan Lee\nData Analyst\njordan.lee@example.com\n\nExperience\n"
TEMPLATE_FOOTER = "\nEducation\nBSc Information Systems, 2021\n"


def synthetic_resume(seed: int, n_skills: int = 6, distractors: tuple[str, ...] = ()) -> str:
    """A deterministic resume whose skill sentences are easy to ground."""
    rng = random.Random(seed)
    chosen = rng.sample(SKILL_POOL, k=min(n_skills, len(SKILL_POOL)))
    lines = [
        f"- Used {skill} to deliver a measurable analytics project." for skill in chosen
    ]
    if distractors:
        lines.append("- Certifications: " + ", ".join(distractors) + ".")
    return TEMPLATE_HEADER + "\n".join(lines) + TEMPLATE_FOOTER


def role_skill_matrix(
    role: str,
    skills: list[str],
    seed: int,
    n_relevant: int = 8,
) -> dict[str, dict[str, float]]:
    """A deterministic role -> {skill: weight} matrix with max weight 1.0."""
    rng = random.Random(seed)
    relevant = rng.sample(skills, k=min(n_relevant, len(skills)))
    weights = {skill: 0.0 for skill in skills}
    for index, skill in enumerate(relevant):
        weights[skill] = round(1.0 - index * (0.8 / max(1, len(relevant))), 3)
    return {role: weights}


def distractor_terms(seed: int, count: int = 3) -> tuple[str, ...]:
    """Plausible-sounding but nonexistent skill names."""
    rng = random.Random(seed)
    candidates = [
        "Quantum Spreadsheet Orchestration",
        "Hyperdimensional Dashboard Weaving",
        "Autonomous Pipeline Whispering",
        "Neural SQL Telepathy",
        "Blockchain Regression Alchemy",
        "Zero-Shot Spreadsheet Divination",
    ]
    return tuple(rng.sample(candidates, k=min(count, len(candidates))))
