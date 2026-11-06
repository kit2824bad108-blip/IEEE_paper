"""Pydantic request and response contracts for ``/api/v1``."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field
from sga_llm import AcceptedSkill, DroppedSkill, ReviewItem


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SkillOut(BaseModel):
    id: str
    name: str
    aliases: list[str]
    taxonomy_code: str
    difficulty: float
    base_hours: float


class RoleOut(BaseModel):
    id: str
    title: str
    description: str
    skill_weights: dict[str, float]


class LearnerOut(BaseModel):
    id: str
    name: str
    weekly_hours_budget: float
    deadline_weeks: float | None
    cost_budget: float | None
    masteries: dict[str, float]
    profile: dict[str, Any]


class EvidenceOut(BaseModel):
    skill_id: str
    quote: str
    span: dict[str, Any]
    source_document_id: str
    similarity: float


class GapSkillOut(BaseModel):
    skill_id: str
    name: str
    relevance: float
    mastery: float
    gap: float


class GapAnalysisRequest(StrictModel):
    learner_id: str
    role_id: str


class GapAnalysisResponse(BaseModel):
    learner_id: str
    role_id: str
    role_title: str
    readiness: float
    readiness_at_deadline: float
    deadline_weeks: float | None
    missing_skills: list[GapSkillOut]
    mastered_skills: list[GapSkillOut]


class ResumeParseResponse(BaseModel):
    source_document_id: str
    filename: str
    engine: str
    accepted: list[AcceptedSkill]
    review: list[ReviewItem]
    dropped: list[DroppedSkill]


class RoadmapCreateRequest(StrictModel):
    learner_id: str
    role_id: str
    weekly_hours: float | None = Field(default=None, gt=0)
    deadline_weeks: float | None = Field(default=None, gt=0)
    cost_cap: float | None = Field(default=None, ge=0)
    solver: str = "auto"


class ScheduleSlot(BaseModel):
    week: int
    skill: str
    skill_id: str
    hours: float


class RoadmapTaskOut(BaseModel):
    skill_id: str
    name: str
    hours: float
    weight: float
    cost: float
    week_start: int
    week_end: int
    prerequisites: list[str]
    evidence: list[EvidenceOut]


class RoadmapObjectiveOut(BaseModel):
    Z: float
    calendar_weeks: float
    total_cost: float
    readiness: float
    readiness_at_deadline: float
    covered_weight: float


class RoadmapSolverOut(BaseModel):
    name: str
    gap: float
    expanded: int
    bound: float | None = None
    wall_ms: float = 0.0


class RoadmapResponse(BaseModel):
    roadmap_id: str
    learner_id: str
    role_id: str
    role_title: str
    version: int
    selected_skills: list[str]
    objective: RoadmapObjectiveOut
    order: list[str]
    schedule: list[ScheduleSlot]
    tasks: list[RoadmapTaskOut]
    edges: list[list[str]]
    solver: RoadmapSolverOut
    state: dict[str, Any]
    replan_history: list[dict[str, Any]]
    created_at: datetime | None = None
    updated_at: datetime | None = None


class PlanEventRequest(StrictModel):
    type: Literal[
        "skill_completed",
        "skill_failed",
        "budget_change",
        "deadline_change",
        "role_change",
    ]
    payload: dict[str, Any] = Field(default_factory=dict)
    preview: bool = False


class PlanDiff(BaseModel):
    added: list[str] = Field(default_factory=list)
    removed: list[str] = Field(default_factory=list)
    reordered: list[str] = Field(default_factory=list)


class PlanEventResponse(BaseModel):
    roadmap: RoadmapResponse
    diff: PlanDiff
    regret: float
    relative_regret: float
    tau: float
    strategy: str
    triggered: bool


class GraphNodeOut(BaseModel):
    id: str
    name: str
    aliases: list[str]
    base_hours: float
    difficulty: float


class GraphEdgeOut(BaseModel):
    id: int
    prereq: str
    successor: str
    source: str
    confidence: float
    status: str
    rationale: str


class GraphResponse(BaseModel):
    role_id: str
    nodes: list[GraphNodeOut]
    edges: list[GraphEdgeOut]
    review_items: list[ReviewItem]


class EdgeDecision(StrictModel):
    prereq: str
    successor: str
    action: Literal["approve", "reject"]
    rationale: str = ""


class EdgeReviewRequest(StrictModel):
    decisions: list[EdgeDecision]
    reviewer: str = "admin"


class EdgeReviewResponse(BaseModel):
    approved: list[str]
    rejected: list[str]
    pending: list[str]


class BenchmarkRunRequest(StrictModel):
    experiment: Literal["E1", "E2", "E3", "E4", "E5", "E6"]
    config: dict[str, Any] = Field(default_factory=dict)
    seed: int = 0


class BenchmarkRunResponse(BaseModel):
    id: str
    experiment: str
    status: str
    results_path: str
    message: str
    created_at: datetime | None = None
    finished_at: datetime | None = None


class BenchmarkRunList(BaseModel):
    runs: list[BenchmarkRunResponse]


class HealthResponse(BaseModel):
    status: str
    llm_configured: bool
    solver_routing: dict[str, int]


class MetaResponse(BaseModel):
    name: str
    version: str
    endpoints: list[str]
