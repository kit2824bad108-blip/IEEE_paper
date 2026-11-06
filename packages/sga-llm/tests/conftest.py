from __future__ import annotations

import json
from pathlib import Path

import pytest
from sga_llm import TaxonomySkill

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def resume_text() -> str:
    return (FIXTURES / "resume.txt").read_text(encoding="utf-8")


@pytest.fixture
def taxonomy() -> list[TaxonomySkill]:
    return [
        TaxonomySkill(
            skill_id="python",
            name="Python",
            aliases=["py"],
            taxonomy_code="ESCO:python",
            base_hours=40,
        ),
        TaxonomySkill(
            skill_id="sql",
            name="SQL",
            aliases=["postgresql"],
            taxonomy_code="ESCO:sql",
            base_hours=30,
        ),
        TaxonomySkill(
            skill_id="statistics",
            name="statistics",
            aliases=["stats"],
            taxonomy_code="ESCO:statistics",
            base_hours=35,
        ),
        TaxonomySkill(
            skill_id="data-viz",
            name="data visualization",
            aliases=["dashboards", "dataviz"],
            taxonomy_code="ESCO:data-viz",
            base_hours=20,
        ),
        TaxonomySkill(
            skill_id="ml",
            name="machine learning",
            aliases=["scikit-learn"],
            taxonomy_code="ESCO:ml",
            base_hours=60,
        ),
        TaxonomySkill(
            skill_id="docker",
            name="Docker",
            aliases=["containers"],
            taxonomy_code="ESCO:docker",
            base_hours=25,
        ),
    ]


def load_fixture(name: str) -> dict[str, object]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))
