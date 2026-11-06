from __future__ import annotations

from fastapi.testclient import TestClient

RESUME = """Jordan Lee
Data Analyst

Experience
- Built Python data pipelines for a retail forecasting team.
- Wrote SQL queries against a PostgreSQL warehouse.
- Created dashboards with data visualization tools.
"""


def test_parse_resume_curated(client: TestClient, auth: dict[str, str]) -> None:
    response = client.post(
        "/api/v1/resumes/parse",
        headers=auth,
        data={"learner_id": "l_demo", "use_llm": "false"},
        files={"file": ("resume.txt", RESUME.encode("utf-8"), "text/plain")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["engine"] == "curated"
    identifiers = {item["skill_id"] for item in body["accepted"]}
    assert {"python", "sql", "data-viz"} <= identifiers
    evidence = client.get("/api/v1/evidence/l_demo", headers=auth)
    assert evidence.status_code == 200
    assert any(item["source_document_id"] == body["source_document_id"] for item in evidence.json())


def test_parse_resume_rejects_unknown_type(client: TestClient, auth: dict[str, str]) -> None:
    response = client.post(
        "/api/v1/resumes/parse",
        headers=auth,
        data={"learner_id": "l_demo"},
        files={"file": ("resume.exe", b"binary", "application/octet-stream")},
    )
    assert response.status_code == 415
    assert response.headers["content-type"].startswith("application/problem+json")


def test_parse_resume_rejects_empty(client: TestClient, auth: dict[str, str]) -> None:
    response = client.post(
        "/api/v1/resumes/parse",
        headers=auth,
        data={"learner_id": "l_demo"},
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert response.status_code == 422


def test_parse_resume_unknown_learner(client: TestClient, auth: dict[str, str]) -> None:
    response = client.post(
        "/api/v1/resumes/parse",
        headers=auth,
        data={"learner_id": "nope"},
        files={"file": ("resume.txt", RESUME.encode("utf-8"), "text/plain")},
    )
    assert response.status_code == 404
