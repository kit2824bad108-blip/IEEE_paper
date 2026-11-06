"""Roadmap creation, retrieval and event-driven replanning."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_token
from ..models import Roadmap
from ..problems import ProblemError
from ..schemas import (
    PlanEventRequest,
    PlanEventResponse,
    RoadmapCreateRequest,
    RoadmapResponse,
)
from ..services.planner import create_roadmap, handle_event, roadmap_response

router = APIRouter(tags=["roadmaps"], dependencies=[Depends(require_token)])


@router.post("/roadmaps", response_model=RoadmapResponse, summary="Create roadmap v1")
def create(request: RoadmapCreateRequest, session: Session = Depends(get_db)) -> RoadmapResponse:
    roadmap = create_roadmap(session, request)
    return roadmap_response(session, roadmap)


@router.get("/roadmaps/{roadmap_id}", response_model=RoadmapResponse, summary="Fetch a roadmap")
def get(roadmap_id: str, session: Session = Depends(get_db)) -> RoadmapResponse:
    roadmap = session.get(Roadmap, roadmap_id)
    if roadmap is None:
        raise ProblemError(404, "Roadmap not found", f"No roadmap {roadmap_id!r}.")
    return roadmap_response(session, roadmap)


@router.post(
    "/roadmaps/{roadmap_id}/events",
    response_model=PlanEventResponse,
    summary="Apply or preview a plan event",
)
def event(
    roadmap_id: str,
    request: PlanEventRequest,
    session: Session = Depends(get_db),
) -> PlanEventResponse:
    return handle_event(session, roadmap_id, request)
