"""Weighted readiness and skill-gap analysis."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_token
from ..schemas import GapAnalysisRequest, GapAnalysisResponse
from ..services.planner import gap_analysis

router = APIRouter(tags=["gap"], dependencies=[Depends(require_token)])


@router.post(
    "/gap-analysis",
    response_model=GapAnalysisResponse,
    summary="Weighted coverage, missing skills and deadline readiness",
)
def analyse(request: GapAnalysisRequest, session: Session = Depends(get_db)) -> GapAnalysisResponse:
    return gap_analysis(session, request)
