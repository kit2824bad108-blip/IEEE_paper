"""Benchmark experiment orchestration."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_token
from ..schemas import (
    BenchmarkRunList,
    BenchmarkRunRequest,
    BenchmarkRunResponse,
)
from ..services.benchmarks import (
    create_run,
    execute_run,
    list_runs,
    results_path,
    run_response,
)

router = APIRouter(tags=["benchmark"], dependencies=[Depends(require_token)])


@router.post(
    "/benchmark/runs",
    response_model=BenchmarkRunResponse,
    status_code=202,
    summary="Launch an E1-E6 experiment",
)
def launch(
    request: BenchmarkRunRequest,
    background: BackgroundTasks,
    session: Session = Depends(get_db),
) -> BenchmarkRunResponse:
    row, _ = create_run(session, request)
    background.add_task(execute_run, row.id)
    return run_response(session, row.id)


@router.get("/benchmark/runs", response_model=BenchmarkRunList, summary="List recent runs")
def list_all(
    experiment: str | None = Query(default=None, pattern=r"^E[1-6]$"),
    session: Session = Depends(get_db),
) -> BenchmarkRunList:
    return BenchmarkRunList(runs=list_runs(session, experiment))


@router.get(
    "/benchmark/runs/{run_id}",
    response_model=BenchmarkRunResponse,
    summary="Fetch one run",
)
def get_run(run_id: str, session: Session = Depends(get_db)) -> BenchmarkRunResponse:
    return run_response(session, run_id)


@router.get("/benchmark/runs/{run_id}/results.csv", summary="Download results.csv")
def download(run_id: str, session: Session = Depends(get_db)) -> FileResponse:
    path = results_path(session, run_id)
    return FileResponse(path, media_type="text/csv", filename=f"{run_id}-results.csv")
