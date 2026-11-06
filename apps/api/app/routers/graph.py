"""Approved skill graph and the human review queue."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sga_llm import ReviewItem
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_token
from ..schemas import EdgeReviewRequest, EdgeReviewResponse, GraphResponse
from ..services.review import graph_for_role, list_review_items, review_edges

router = APIRouter(tags=["graph"], dependencies=[Depends(require_token)])


@router.get("/graph/{role_id}", response_model=GraphResponse, summary="Role skill graph")
def graph(role_id: str, session: Session = Depends(get_db)) -> GraphResponse:
    return graph_for_role(session, role_id)


@router.post(
    "/graph/edges/review",
    response_model=EdgeReviewResponse,
    summary="Approve or reject pending edges",
)
def review(
    request: EdgeReviewRequest, session: Session = Depends(get_db)
) -> EdgeReviewResponse:
    return review_edges(session, request)


@router.get("/review-items", response_model=list[ReviewItem], summary="Pending review items")
def pending(session: Session = Depends(get_db)) -> list[ReviewItem]:
    return list_review_items(session)
