from __future__ import annotations

import pytest
from sga_llm import FixtureLLM, from_env


def test_from_env_is_none_without_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    assert from_env() is None


def test_from_env_builds_client_when_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    client = from_env()
    assert client is not None
    assert client.model == "test-model"


def test_fixture_client_returns_copy() -> None:
    client = FixtureLLM({"extract": {"skills": []}})
    first = client.complete_json("system", "user", stage="extract")
    first["skills"].append({"bad": True})
    second = client.complete_json("system", "user", stage="extract")
    assert second == {"skills": []}
    assert client.calls[0].stage == "extract"
