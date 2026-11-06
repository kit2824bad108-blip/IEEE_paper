from __future__ import annotations

from app.models import PrereqEdge, ReviewRecord
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker


def test_approve_edge_creates_and_updates_graph(
    client: TestClient, auth: dict[str, str]
) -> None:
    response = client.post(
        "/api/v1/graph/edges/review",
        headers=auth,
        json={
            "decisions": [
                {"prereq": "python", "successor": "docker", "action": "approve"}
            ],
            "reviewer": "test",
        },
    )
    assert response.status_code == 200
    assert "python->docker" in response.json()["approved"]
    graph = client.get("/api/v1/graph/r_mle", headers=auth).json()
    assert any(
        edge["prereq"] == "python"
        and edge["successor"] == "docker"
        and edge["status"] == "approved"
        for edge in graph["edges"]
    )


def test_reject_pending_edge(
    client: TestClient,
    auth: dict[str, str],
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as session:
        session.add(
            PrereqEdge(
                prereq_id="sql",
                successor_id="nlp",
                source="llm",
                confidence=0.4,
                status="pending",
                rationale="weak",
            )
        )
        session.add(
            ReviewRecord(
                kind="edge",
                reason="below_confidence_threshold",
                confidence=0.4,
                payload={"prereq": "sql", "successor": "nlp"},
            )
        )
        session.commit()
    pending = client.get("/api/v1/review-items", headers=auth)
    assert pending.status_code == 200
    assert any(item["reason"] == "below_confidence_threshold" for item in pending.json())
    response = client.post(
        "/api/v1/graph/edges/review",
        headers=auth,
        json={
            "decisions": [
                {"prereq": "sql", "successor": "nlp", "action": "reject", "rationale": "no"}
            ]
        },
    )
    assert response.status_code == 200
    assert "sql->nlp" in response.json()["rejected"]
    graph = client.get("/api/v1/graph/r_ds", headers=auth).json()
    edge = next(
        item
        for item in graph["edges"]
        if item["prereq"] == "sql" and item["successor"] == "nlp"
    )
    assert edge["status"] == "rejected"
