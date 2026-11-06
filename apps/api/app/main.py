"""SkillGapAI FastAPI application."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401 - registers every table on Base.metadata
from .db import Base, get_engine, get_session_factory
from .problems import install_problem_handlers
from .routers import benchmark, catalog, gap, graph, health, resumes, roadmaps
from .schemas import HealthResponse, MetaResponse
from .seed import seed_if_empty
from .settings import get_settings

API_PREFIX = "/api/v1"


@asynccontextmanager
async def lifespan(_: FastAPI):  # type: ignore[no-untyped-def]
    Base.metadata.create_all(get_engine())
    with get_session_factory()() as session:
        seed_if_empty(session)
    yield


app = FastAPI(
    title="SkillGapAI API",
    version="2.0.0",
    description=(
        "Gap analysis, grounded skill extraction and optimised learning roadmaps. "
        "Errors are RFC 7807 problem+json."
    ),
    lifespan=lifespan,
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
install_problem_handlers(app)

app.include_router(health.router, prefix=API_PREFIX)
app.include_router(catalog.router, prefix=API_PREFIX)
app.include_router(resumes.router, prefix=API_PREFIX)
app.include_router(gap.router, prefix=API_PREFIX)
app.include_router(roadmaps.router, prefix=API_PREFIX)
app.include_router(graph.router, prefix=API_PREFIX)
app.include_router(benchmark.router, prefix=API_PREFIX)


@app.get("/health", response_model=HealthResponse, include_in_schema=False)
def root_health() -> HealthResponse:
    """Unprefixed liveness probe for container platforms."""
    return health.health()


@app.get(f"{API_PREFIX}/meta", response_model=MetaResponse, tags=["health"])
def meta() -> MetaResponse:
    return MetaResponse(
        name="SkillGapAI",
        version="2.0.0",
        endpoints=[
            "POST /resumes/parse",
            "POST /gap-analysis",
            "POST /roadmaps",
            "GET /roadmaps/{id}",
            "POST /roadmaps/{id}/events",
            "GET /roles",
            "GET /learners/{id}",
            "GET /graph/{role_id}",
            "POST /graph/edges/review",
            "POST /benchmark/runs",
            "GET /benchmark/runs/{id}",
            "GET /health",
        ],
    )


@app.get("/", include_in_schema=False)
def index() -> dict[str, str]:
    return {"name": "SkillGapAI", "docs": "/docs", "api": API_PREFIX}
