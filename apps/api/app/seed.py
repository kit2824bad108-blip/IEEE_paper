"""Seed the curated dataset.

Run after creating the schema: ``python -m app.seed``.  The function is
idempotent; ``seed_if_empty`` is called on application startup.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .db import Base, get_engine, get_session_factory
from .models import (
    EvidenceRecord,
    Learner,
    PrereqEdge,
    Role,
    Skill,
)

SEED_DIR = Path(__file__).resolve().parents[3] / "infra" / "seed"


def _load(name: str) -> Any:
    return json.loads((SEED_DIR / name).read_text(encoding="utf-8"))


def seed(session: Session) -> dict[str, int]:
    """Insert missing seed rows; safe to call repeatedly."""
    skills = cast(list[dict[str, Any]], _load("skills.json"))
    for payload in skills:
        skill_id = str(payload["id"])
        if session.get(Skill, skill_id) is None:
            session.add(
                Skill(
                    id=skill_id,
                    name=str(payload["name"]),
                    aliases=list(payload.get("aliases", [])),
                    taxonomy_code=str(payload.get("taxonomy_code", "")),
                    difficulty=float(payload.get("difficulty", 1.0)),
                    base_hours=float(payload.get("base_hours", 10.0)),
                )
            )
    session.flush()

    for payload in cast(list[dict[str, Any]], _load("roles.json")):
        role_id = str(payload["id"])
        if session.get(Role, role_id) is None:
            session.add(
                Role(
                    id=role_id,
                    title=str(payload["title"]),
                    description=str(payload.get("description", "")),
                    skill_weights=dict(payload.get("skill_weights", {})),
                )
            )

    for prereq, successor in cast(list[list[str]], _load("edges.json")):
        edge_row = session.scalars(
            select(PrereqEdge).where(
                PrereqEdge.prereq_id == str(prereq),
                PrereqEdge.successor_id == str(successor),
            )
        ).first()
        if edge_row is None:
            session.add(
                PrereqEdge(
                    prereq_id=str(prereq),
                    successor_id=str(successor),
                    source="curated",
                    confidence=1.0,
                    status="approved",
                    rationale="Curated prerequisite.",
                    audit={"source": "seed"},
                )
            )

    for payload in cast(list[dict[str, Any]], _load("learners.json")):
        learner_id = str(payload["id"])
        if session.get(Learner, learner_id) is None:
            session.add(
                Learner(
                    id=learner_id,
                    name=str(payload["name"]),
                    weekly_hours_budget=float(payload.get("weekly_hours_budget", 8.0)),
                    deadline_weeks=payload.get("deadline_weeks"),
                    cost_budget=payload.get("cost_budget"),
                    masteries=dict(payload.get("masteries", {})),
                    profile=dict(payload.get("profile", {})),
                )
            )

    for payload in cast(list[dict[str, Any]], _load("evidence.json")):
        evidence_row = session.scalars(
            select(EvidenceRecord).where(
                EvidenceRecord.learner_id == str(payload["learner_id"]),
                EvidenceRecord.skill_id == str(payload["skill_id"]),
                EvidenceRecord.source_document_id == str(payload["source_document_id"]),
            )
        ).first()
        if evidence_row is None:
            session.add(
                EvidenceRecord(
                    learner_id=str(payload["learner_id"]),
                    skill_id=str(payload["skill_id"]),
                    quote=str(payload["quote"]),
                    span=dict(payload.get("span", {})),
                    source_document_id=str(payload["source_document_id"]),
                    similarity=float(payload.get("similarity", 1.0)),
                )
            )
    session.commit()
    return {
        "skills": session.scalar(select(func.count()).select_from(Skill)) or 0,
        "roles": session.scalar(select(func.count()).select_from(Role)) or 0,
        "edges": session.scalar(select(func.count()).select_from(PrereqEdge)) or 0,
        "learners": session.scalar(select(func.count()).select_from(Learner)) or 0,
    }


def seed_if_empty(session: Session) -> dict[str, int] | None:
    count = session.scalar(select(func.count()).select_from(Skill)) or 0
    if count:
        return None
    return seed(session)


def main() -> int:
    Base.metadata.create_all(get_engine())
    with get_session_factory()() as session:
        counts = seed(session)
    print(
        "seeded: "
        + ", ".join(f"{key}={value}" for key, value in counts.items())
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
