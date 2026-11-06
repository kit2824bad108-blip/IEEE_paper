"""Liveness and configuration health."""

from __future__ import annotations

from fastapi import APIRouter
from sga_core import CPSAT_MAX_N, DP_MAX_N

from ..schemas import HealthResponse
from ..settings import get_settings

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Liveness and configuration")
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        llm_configured=bool(
            settings.llm_base_url and settings.llm_api_key and settings.llm_model
        ),
        solver_routing={"dp_max_n": DP_MAX_N, "cpsat_max_n": CPSAT_MAX_N},
    )
