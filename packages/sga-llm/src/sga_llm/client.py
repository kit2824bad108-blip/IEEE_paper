"""Provider-agnostic OpenAI-compatible client.

Configuration is entirely environmental: ``LLM_BASE_URL``, ``LLM_API_KEY`` and
``LLM_MODEL``.  When they are absent, :func:`from_env` returns ``None`` and the
rest of the system uses curated data.  Tests use :class:`FixtureLLM`, which
never touches the network.
"""

from __future__ import annotations

import copy
import os
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol

import httpx

from .prompts import prompt_hash
from .schemas import AuditRecord


class LLMError(RuntimeError):
    """Raised when the provider returns an unusable response."""


class LLMClient(Protocol):
    """Minimal surface the pipeline needs."""

    model: str

    def complete_json(self, system: str, user: str, *, stage: str) -> dict[str, Any]:
        """Return a JSON object for the prompt."""

    def embed(self, texts: list[str]) -> list[list[float]] | None:
        """Return embeddings, or ``None`` when the endpoint has no embedding API."""


@dataclass
class FixtureLLM:
    """Deterministic fixture-backed client used by every test."""

    responses: dict[str, dict[str, Any]]
    model: str = "fixture"
    calls: list[AuditRecord] = field(default_factory=list)

    def complete_json(self, system: str, user: str, *, stage: str) -> dict[str, Any]:
        if stage not in self.responses:
            raise LLMError(f"no fixture recorded for stage {stage!r}")
        self.calls.append(
            AuditRecord(
                model=self.model,
                prompt_hash=prompt_hash(system),
                stage=stage,
            )
        )
        return copy.deepcopy(self.responses[stage])

    def embed(self, texts: list[str]) -> list[list[float]] | None:
        return None


@dataclass
class OpenAICompatibleClient:
    """A small JSON-mode client that works with any compatible endpoint."""

    base_url: str
    api_key: str
    model: str
    timeout_s: float = 30.0
    max_retries: int = 2
    calls: list[AuditRecord] = field(default_factory=list)

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def complete_json(self, system: str, user: str, *, stage: str) -> dict[str, Any]:
        started = time.perf_counter()
        payload = {
            "model": self.model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = httpx.post(
                    f"{self.base_url.rstrip('/')}/chat/completions",
                    headers=self._headers(),
                    json=payload,
                    timeout=self.timeout_s,
                )
                if response.status_code in {429, 500, 502, 503, 504} and attempt < self.max_retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                response.raise_for_status()
                body = response.json()
                content = body["choices"][0]["message"]["content"]
                if isinstance(content, list):
                    content = "".join(part.get("text", "") for part in content)
                if not isinstance(content, str):
                    raise LLMError("provider returned non-text content")
                cleaned = content.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0]
                import json

                parsed = json.loads(cleaned)
                if not isinstance(parsed, dict):
                    raise LLMError("provider returned JSON that is not an object")
                usage = body.get("usage", {})
                self.calls.append(
                    AuditRecord(
                        model=self.model,
                        prompt_hash=prompt_hash(system),
                        created_at=datetime.now(UTC).isoformat(),
                        latency_ms=(time.perf_counter() - started) * 1000.0,
                        prompt_tokens=int(usage.get("prompt_tokens", 0)),
                        completion_tokens=int(usage.get("completion_tokens", 0)),
                        stage=stage,
                    )
                )
                return parsed
            except Exception as error:  # noqa: BLE001 - retried below, re-raised as LLMError
                last_error = error
                if attempt < self.max_retries:
                    time.sleep(0.5 * (2**attempt))
        raise LLMError(f"LLM call failed for stage {stage!r}: {last_error}")

    def embed(self, texts: list[str]) -> list[list[float]] | None:
        try:
            response = httpx.post(
                f"{self.base_url.rstrip('/')}/embeddings",
                headers=self._headers(),
                json={"model": self.model, "input": texts},
                timeout=self.timeout_s,
            )
            if response.status_code >= 400:
                return None
            data = response.json().get("data", [])
            vectors = [item.get("embedding") for item in data]
            if len(vectors) != len(texts) or any(not isinstance(vec, list) for vec in vectors):
                return None
            return [[float(value) for value in vec] for vec in vectors]
        except Exception:  # noqa: BLE001 - embeddings are optional
            return None


def from_env() -> OpenAICompatibleClient | None:
    """Build a live client only when all three variables are configured."""
    base_url = os.environ.get("LLM_BASE_URL", "").strip()
    api_key = os.environ.get("LLM_API_KEY", "").strip()
    model = os.environ.get("LLM_MODEL", "").strip()
    if not (base_url and api_key and model):
        return None
    timeout = float(os.environ.get("LLM_TIMEOUT_S", "30"))
    return OpenAICompatibleClient(
        base_url=base_url,
        api_key=api_key,
        model=model,
        timeout_s=timeout,
    )
