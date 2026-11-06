from __future__ import annotations

import app.routers.benchmark as benchmark_router
from fastapi.testclient import TestClient


def test_launch_and_list_run(
    client: TestClient, auth: dict[str, str], monkeypatch
) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(benchmark_router, "execute_run", lambda run_id: None)
    response = client.post(
        "/api/v1/benchmark/runs",
        headers=auth,
        json={"experiment": "E1", "config": {"config": "demo"}, "seed": 7},
    )
    assert response.status_code == 202
    body = response.json()
    assert body["experiment"] == "E1"
    assert body["status"] == "queued"
    run_id = body["id"]

    status = client.get(f"/api/v1/benchmark/runs/{run_id}", headers=auth)
    assert status.status_code == 200
    listing = client.get("/api/v1/benchmark/runs", headers=auth)
    assert listing.status_code == 200
    assert any(item["id"] == run_id for item in listing.json()["runs"])

    missing_results = client.get(f"/api/v1/benchmark/runs/{run_id}/results.csv", headers=auth)
    assert missing_results.status_code == 404


def test_invalid_experiment(client: TestClient, auth: dict[str, str]) -> None:
    response = client.post(
        "/api/v1/benchmark/runs",
        headers=auth,
        json={"experiment": "E9"},
    )
    assert response.status_code == 422
