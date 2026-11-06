"""Environment-driven settings.

Everything is read at call time so tests and containers can change the
environment without re-importing the application.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database_url: str
    token: str
    allowed_origins: list[str]
    benchmark_dir: Path
    llm_base_url: str
    llm_api_key: str
    llm_model: str


def get_settings() -> Settings:
    origins = os.environ.get("SGA_ALLOWED_ORIGINS", "http://localhost:3000")
    return Settings(
        database_url=os.environ.get("DATABASE_URL", "sqlite+pysqlite:///./skillgap.db"),
        token=os.environ.get("SGA_TOKEN", "dev-token"),
        allowed_origins=[origin.strip() for origin in origins.split(",") if origin.strip()],
        benchmark_dir=Path(os.environ.get("SGA_BENCHMARK_DIR", "runs")),
        llm_base_url=os.environ.get("LLM_BASE_URL", ""),
        llm_api_key=os.environ.get("LLM_API_KEY", ""),
        llm_model=os.environ.get("LLM_MODEL", ""),
    )
