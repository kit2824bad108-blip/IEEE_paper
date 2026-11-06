"""Pydantic schemas for the grounded pipeline.

Every LLM response is validated against one of these models.  Anything that
does not parse is a pipeline error, never a silently accepted skill.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class TaxonomySkill(BaseModel):
    """One locally curated skill taxonomy entry."""

    model_config = ConfigDict(frozen=True, extra="ignore")

    skill_id: str
    name: str
    aliases: list[str] = Field(default_factory=list)
    taxonomy_code: str = ""
    difficulty: float = 1.0
    base_hours: float = 10.0


class EvidenceSpan(BaseModel):
    """A verbatim or near-verbatim span in the source document."""

    model_config = ConfigDict(extra="ignore")

    start: int = Field(ge=0)
    end: int = Field(ge=0)
    quote: str
    score: float = 1.0


class SkillExtraction(BaseModel):
    """One model-proposed skill with its evidence."""

    model_config = ConfigDict(extra="ignore")

    raw_term: str
    normalized_candidate: str
    confidence: float = Field(ge=0.0, le=1.0)
    span: EvidenceSpan


class ExtractionResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    skills: list[SkillExtraction]


class PrereqEdgeProposal(BaseModel):
    model_config = ConfigDict(extra="ignore")

    prereq: str
    successor: str
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str = ""


class PrereqResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    edges: list[PrereqEdgeProposal]


class RoleWeight(BaseModel):
    model_config = ConfigDict(extra="ignore")

    skill: str
    # Accept out-of-range values here and clip them in ``normalize_weights``;
    # the specification requires clipping, not rejection.
    relevance: float
    justification: str = ""


class RoleWeightResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    weights: list[RoleWeight]


class AuditRecord(BaseModel):
    """Audit trail for every automated decision."""

    model_config = ConfigDict(extra="ignore")

    model: str
    prompt_hash: str
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    latency_ms: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    stage: str = ""


class AcceptedSkill(BaseModel):
    raw_term: str
    skill_id: str
    confidence: float
    evidence: EvidenceSpan


class ReviewItem(BaseModel):
    """A decision that requires a human; it is never auto-approved."""

    kind: Literal["skill", "edge", "role_weight"]
    reason: str
    confidence: float = 0.0
    payload: dict[str, Any] = Field(default_factory=dict)
    prompt_hash: str = ""


class DroppedSkill(BaseModel):
    raw_term: str
    reason: str
    confidence: float = 0.0


class ExtractionOutcome(BaseModel):
    source_document_id: str
    accepted: list[AcceptedSkill] = Field(default_factory=list)
    review: list[ReviewItem] = Field(default_factory=list)
    dropped: list[DroppedSkill] = Field(default_factory=list)
    audit: list[AuditRecord] = Field(default_factory=list)


class ApprovedEdge(BaseModel):
    prereq: str
    successor: str
    confidence: float
    source: Literal["curated", "llm", "mined"] = "llm"
    rationale: str = ""


class RejectedEdge(BaseModel):
    prereq: str
    successor: str
    reason: str
    confidence: float = 0.0


class PrereqOutcome(BaseModel):
    approved: list[ApprovedEdge] = Field(default_factory=list)
    review: list[ReviewItem] = Field(default_factory=list)
    rejected: list[RejectedEdge] = Field(default_factory=list)
    audit: list[AuditRecord] = Field(default_factory=list)


class RoleWeightOutcome(BaseModel):
    role: str = ""
    weights: dict[str, float] = Field(default_factory=dict)
    review: list[ReviewItem] = Field(default_factory=list)
    audit: list[AuditRecord] = Field(default_factory=list)
