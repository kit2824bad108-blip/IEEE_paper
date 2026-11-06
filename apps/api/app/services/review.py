"""Graph inspection and review-queue actions."""

from __future__ import annotations

from sga_llm import ReviewItem
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import PrereqEdge, ReviewRecord, Role, Skill
from ..problems import ProblemError
from ..schemas import (
    EdgeReviewRequest,
    EdgeReviewResponse,
    GraphEdgeOut,
    GraphNodeOut,
    GraphResponse,
)
from .planner import role_skill_ids


def graph_for_role(session: Session, role_id: str) -> GraphResponse:
    role = session.get(Role, role_id)
    if role is None:
        raise ProblemError(404, "Role not found", f"No role {role_id!r}.")
    ids = set(role_skill_ids(role))
    skills = {
        skill.id: skill
        for skill in session.scalars(select(Skill).where(Skill.id.in_(ids))).all()
    }
    nodes = [
        GraphNodeOut(
            id=skill.id,
            name=skill.name,
            aliases=list(skill.aliases or []),
            base_hours=skill.base_hours,
            difficulty=skill.difficulty,
        )
        for skill in sorted(skills.values(), key=lambda item: item.id)
    ]
    edges = session.scalars(
        select(PrereqEdge)
        .where(
            PrereqEdge.prereq_id.in_(ids),
            PrereqEdge.successor_id.in_(ids),
        )
        .order_by(PrereqEdge.id)
    ).all()
    review_rows = session.scalars(
        select(ReviewRecord)
        .where(ReviewRecord.kind == "edge", ReviewRecord.status == "pending")
        .order_by(ReviewRecord.id.desc())
        .limit(100)
    ).all()
    review_items = [
        ReviewItem(
            kind="edge",
            reason=row.reason,
            confidence=row.confidence,
            payload=row.payload or {},
            prompt_hash=row.prompt_hash,
        )
        for row in review_rows
    ]
    return GraphResponse(
        role_id=role.id,
        nodes=nodes,
        edges=[
            GraphEdgeOut(
                id=edge.id,
                prereq=edge.prereq_id,
                successor=edge.successor_id,
                source=edge.source,
                confidence=edge.confidence,
                status=edge.status,
                rationale=edge.rationale,
            )
            for edge in edges
        ],
        review_items=review_items,
    )


def review_edges(
    session: Session, request: EdgeReviewRequest
) -> EdgeReviewResponse:
    approved: list[str] = []
    rejected: list[str] = []
    pending: list[str] = []
    for decision in request.decisions:
        key = f"{decision.prereq}->{decision.successor}"
        edge = session.scalars(
            select(PrereqEdge).where(
                PrereqEdge.prereq_id == decision.prereq,
                PrereqEdge.successor_id == decision.successor,
            )
        ).first()
        if edge is None:
            edge = PrereqEdge(
                prereq_id=decision.prereq,
                successor_id=decision.successor,
                source="llm",
                confidence=0.0,
                status="pending",
                rationale=decision.rationale,
                audit={"reviewer": request.reviewer},
            )
            session.add(edge)
        if decision.action == "approve":
            edge.status = "approved"
            approved.append(key)
        else:
            edge.status = "rejected"
            rejected.append(key)
        edge.rationale = decision.rationale or edge.rationale
        edge.audit = {**(edge.audit or {}), "reviewer": request.reviewer}
    for row in session.scalars(
        select(ReviewRecord).where(ReviewRecord.status == "pending")
    ).all():
        payload = row.payload or {}
        key = f"{payload.get('prereq')}->{payload.get('successor')}"
        if key in approved or key in rejected:
            row.status = "approved" if key in approved else "rejected"
    for edge in session.scalars(
        select(PrereqEdge).where(PrereqEdge.status == "pending")
    ).all():
        pending.append(f"{edge.prereq_id}->{edge.successor_id}")
    session.commit()
    return EdgeReviewResponse(approved=approved, rejected=rejected, pending=pending)


def list_review_items(session: Session) -> list[ReviewItem]:
    rows = session.scalars(
        select(ReviewRecord)
        .where(ReviewRecord.status == "pending")
        .order_by(ReviewRecord.id.desc())
    ).all()
    return [
        ReviewItem(
            kind=row.kind,  # type: ignore[arg-type]
            reason=row.reason,
            confidence=row.confidence,
            payload=row.payload or {},
            prompt_hash=row.prompt_hash,
        )
        for row in rows
    ]
