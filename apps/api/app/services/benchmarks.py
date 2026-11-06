"""Benchmark run orchestration.

A run is a subprocess of ``eval.cli`` so a long experiment never blocks the
API event loop.  The database row is the durable status record.
"""

from __future__ import annotations

import subprocess
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_session_factory
from ..models import EvalRunRecord
from ..problems import ProblemError
from ..schemas import BenchmarkRunRequest, BenchmarkRunResponse
from ..settings import get_settings


def _response(row: EvalRunRecord) -> BenchmarkRunResponse:
    return BenchmarkRunResponse(
        id=row.id,
        experiment=row.experiment,
        status=row.status,
        results_path=row.results_path,
        message=row.message,
        created_at=row.created_at,
        finished_at=row.finished_at,
    )


def create_run(session: Session, request: BenchmarkRunRequest) -> tuple[EvalRunRecord, bool]:
    """Create a queued run; returns the row and whether it already existed."""
    run_id = f"run_{uuid.uuid4().hex[:12]}"
    results_dir = get_settings().benchmark_dir / run_id
    row = EvalRunRecord(
        id=run_id,
        experiment=request.experiment,
        config=request.config,
        seed=request.seed,
        results_path=str(results_dir),
        status="queued",
    )
    session.add(row)
    session.commit()
    session.refresh(row)
    return row, True


def execute_run(run_id: str) -> None:
    """Execute a queued run in a fresh session (called from a background task)."""
    factory = get_session_factory()
    with factory() as session:
        row = session.get(EvalRunRecord, run_id)
        if row is None or row.status not in {"queued", "running"}:
            return
        row.status = "running"
        session.commit()
        config_name = str((row.config or {}).get("config", "demo"))
        command = [
            sys.executable,
            "-m",
            "eval.cli",
            "--experiment",
            row.experiment,
            "--config",
            config_name,
            "--out",
            row.results_path,
            "--seed",
            str(row.seed),
        ]
        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=3_600,
                check=False,
            )
            if completed.returncode == 0:
                row.status = "succeeded"
                row.message = completed.stdout.strip()[-2000:]
            else:
                row.status = "failed"
                row.message = (completed.stderr or completed.stdout).strip()[-2000:]
        except Exception as error:  # noqa: BLE001 - persisted for the UI
            row.status = "failed"
            row.message = f"{type(error).__name__}: {error}"
        row.finished_at = datetime.now(UTC)
        session.commit()


def run_response(session: Session, run_id: str) -> BenchmarkRunResponse:
    row = session.get(EvalRunRecord, run_id)
    if row is None:
        raise ProblemError(404, "Run not found", f"No benchmark run {run_id!r}.")
    return _response(row)


def list_runs(session: Session, experiment: str | None = None) -> list[BenchmarkRunResponse]:
    query = select(EvalRunRecord).order_by(EvalRunRecord.created_at.desc()).limit(50)
    if experiment:
        query = query.where(EvalRunRecord.experiment == experiment)
    return [_response(row) for row in session.scalars(query).all()]


def results_path(session: Session, run_id: str) -> Path:
    row = session.get(EvalRunRecord, run_id)
    if row is None:
        raise ProblemError(404, "Run not found", f"No benchmark run {run_id!r}.")
    path = Path(row.results_path) / "results.csv"
    if not path.exists():
        raise ProblemError(
            404, "Results not available", "This run has not produced results.csv yet."
        )
    return path
