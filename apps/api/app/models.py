"""SQLAlchemy 2.0 models mirroring the domain schemas."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base, JSONType


def _now() -> datetime:
    return datetime.now(UTC)


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    aliases: Mapped[list[str]] = mapped_column(JSONType, default=list)
    taxonomy_code: Mapped[str] = mapped_column(String(80), default="")
    difficulty: Mapped[float] = mapped_column(Float, default=1.0)
    base_hours: Mapped[float] = mapped_column(Float, default=10.0)


class PrereqEdge(Base):
    __tablename__ = "prereq_edges"
    __table_args__ = (UniqueConstraint("prereq_id", "successor_id", name="uq_edge"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    prereq_id: Mapped[str] = mapped_column(ForeignKey("skills.id"), index=True)
    successor_id: Mapped[str] = mapped_column(ForeignKey("skills.id"), index=True)
    source: Mapped[str] = mapped_column(String(16), default="curated")
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    status: Mapped[str] = mapped_column(String(16), default="approved", index=True)
    rationale: Mapped[str] = mapped_column(Text, default="")
    audit: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    skill_weights: Mapped[dict[str, float]] = mapped_column(JSONType, default=dict)


class Learner(Base):
    __tablename__ = "learners"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    weekly_hours_budget: Mapped[float] = mapped_column(Float, default=8.0)
    deadline_weeks: Mapped[float | None] = mapped_column(Float, nullable=True)
    cost_budget: Mapped[float | None] = mapped_column(Float, nullable=True)
    masteries: Mapped[dict[str, float]] = mapped_column(JSONType, default=dict)
    profile: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)


class EvidenceRecord(Base):
    __tablename__ = "evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learner_id: Mapped[str] = mapped_column(ForeignKey("learners.id"), index=True)
    skill_id: Mapped[str] = mapped_column(ForeignKey("skills.id"), index=True)
    quote: Mapped[str] = mapped_column(Text)
    span: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)
    source_document_id: Mapped[str] = mapped_column(String(120), default="")
    similarity: Mapped[float] = mapped_column(Float, default=1.0)


class ReviewRecord(Base):
    __tablename__ = "review_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String(24), index=True)
    reason: Mapped[str] = mapped_column(String(120))
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)
    prompt_hash: Mapped[str] = mapped_column(String(80), default="")
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Roadmap(Base):
    __tablename__ = "roadmaps"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    learner_id: Mapped[str] = mapped_column(ForeignKey("learners.id"), index=True)
    role_id: Mapped[str] = mapped_column(ForeignKey("roles.id"), index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    selected_skills: Mapped[list[str]] = mapped_column(JSONType, default=list)
    tasks: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, default=list)
    order: Mapped[list[str]] = mapped_column(JSONType, default=list)
    objective: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)
    edges: Mapped[list[list[str]]] = mapped_column(JSONType, default=list)
    solver: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)
    state: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)
    replan_history: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now
    )


class PlanEventRecord(Base):
    __tablename__ = "plan_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    roadmap_id: Mapped[str] = mapped_column(ForeignKey("roadmaps.id"), index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    type: Mapped[str] = mapped_column(String(32))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)
    resulting_version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class BenchmarkInstanceRecord(Base):
    __tablename__ = "benchmark_instances"

    sha256_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    family: Mapped[str] = mapped_column(String(40), index=True)
    n: Mapped[int] = mapped_column(Integer)
    p: Mapped[list[float]] = mapped_column(JSONType, default=list)
    w: Mapped[list[float]] = mapped_column(JSONType, default=list)
    edges: Mapped[list[list[int]]] = mapped_column(JSONType, default=list)
    params: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)
    ground_truth_Z: Mapped[float | None] = mapped_column(Float, nullable=True)


class EvalRunRecord(Base):
    __tablename__ = "eval_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    experiment: Mapped[str] = mapped_column(String(8), index=True)
    config: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)
    seed: Mapped[int] = mapped_column(Integer, default=0)
    results_path: Mapped[str] = mapped_column(String(300), default="")
    status: Mapped[str] = mapped_column(String(20), default="queued")
    message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
