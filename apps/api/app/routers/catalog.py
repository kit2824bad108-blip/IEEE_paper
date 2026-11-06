"""Catalogue endpoints used by onboarding and dashboards."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_token
from ..models import EvidenceRecord, Learner, Role, Skill
from ..problems import ProblemError
from ..schemas import EvidenceOut, LearnerOut, RoleOut, SkillOut

router = APIRouter(tags=["catalog"], dependencies=[Depends(require_token)])


@router.get("/roles", response_model=list[RoleOut], summary="List target roles")
def list_roles(session: Session = Depends(get_db)) -> list[RoleOut]:
    rows = session.scalars(select(Role).order_by(Role.title)).all()
    return [
        RoleOut(
            id=row.id,
            title=row.title,
            description=row.description,
            skill_weights=row.skill_weights or {},
        )
        for row in rows
    ]


@router.get("/roles/{role_id}", response_model=RoleOut, summary="Fetch one role")
def get_role(role_id: str, session: Session = Depends(get_db)) -> RoleOut:
    row = session.get(Role, role_id)
    if row is None:
        raise ProblemError(404, "Role not found", f"No role {role_id!r}.")
    return RoleOut(
        id=row.id,
        title=row.title,
        description=row.description,
        skill_weights=row.skill_weights or {},
    )


@router.get("/skills", response_model=list[SkillOut], summary="List taxonomy skills")
def list_skills(session: Session = Depends(get_db)) -> list[SkillOut]:
    rows = session.scalars(select(Skill).order_by(Skill.id)).all()
    return [
        SkillOut(
            id=row.id,
            name=row.name,
            aliases=list(row.aliases or []),
            taxonomy_code=row.taxonomy_code,
            difficulty=row.difficulty,
            base_hours=row.base_hours,
        )
        for row in rows
    ]


@router.get("/learners", response_model=list[LearnerOut], summary="List learners")
def list_learners(session: Session = Depends(get_db)) -> list[LearnerOut]:
    rows = session.scalars(select(Learner).order_by(Learner.id)).all()
    return [
        LearnerOut(
            id=row.id,
            name=row.name,
            weekly_hours_budget=row.weekly_hours_budget,
            deadline_weeks=row.deadline_weeks,
            cost_budget=row.cost_budget,
            masteries=row.masteries or {},
            profile=row.profile or {},
        )
        for row in rows
    ]


@router.get("/learners/{learner_id}", response_model=LearnerOut, summary="Fetch one learner")
def get_learner(learner_id: str, session: Session = Depends(get_db)) -> LearnerOut:
    row = session.get(Learner, learner_id)
    if row is None:
        raise ProblemError(404, "Learner not found", f"No learner {learner_id!r}.")
    return LearnerOut(
        id=row.id,
        name=row.name,
        weekly_hours_budget=row.weekly_hours_budget,
        deadline_weeks=row.deadline_weeks,
        cost_budget=row.cost_budget,
        masteries=row.masteries or {},
        profile=row.profile or {},
    )


@router.get(
    "/evidence/{learner_id}",
    response_model=list[EvidenceOut],
    summary="Evidence spans for a learner",
)
def list_evidence(
    learner_id: str, session: Session = Depends(get_db)
) -> list[EvidenceOut]:
    if session.get(Learner, learner_id) is None:
        raise ProblemError(404, "Learner not found", f"No learner {learner_id!r}.")
    rows = session.scalars(
        select(EvidenceRecord)
        .where(EvidenceRecord.learner_id == learner_id)
        .order_by(EvidenceRecord.id.desc())
        .limit(100)
    ).all()
    return [
        EvidenceOut(
            skill_id=row.skill_id,
            quote=row.quote,
            span=row.span or {},
            source_document_id=row.source_document_id,
            similarity=row.similarity,
        )
        for row in rows
    ]
