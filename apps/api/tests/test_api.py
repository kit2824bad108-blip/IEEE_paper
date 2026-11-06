from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_and_meta(client: TestClient) -> None:
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["solver_routing"] == {"dp_max_n": 18, "cpsat_max_n": 50}
    meta = client.get("/api/v1/meta")
    assert meta.status_code == 200
    assert meta.json()["name"] == "SkillGapAI"


def test_auth_is_required_and_problem_json(client: TestClient, auth: dict[str, str]) -> None:
    missing = client.get("/api/v1/roles")
    assert missing.status_code == 401
    assert missing.headers["content-type"].startswith("application/problem+json")
    body = missing.json()
    assert body["type"].endswith("/unauthorized")
    assert body["status"] == 401
    assert client.get("/api/v1/roles", headers=auth).status_code == 200
    bad = client.get("/api/v1/roles", headers={"Authorization": "Bearer nope"})
    assert bad.status_code == 401


def test_roles_and_graph(client: TestClient, auth: dict[str, str]) -> None:
    roles = client.get("/api/v1/roles", headers=auth).json()
    assert {role["id"] for role in roles} == {"r_da", "r_ds", "r_mle"}
    graph = client.get("/api/v1/graph/r_ds", headers=auth)
    assert graph.status_code == 200
    body = graph.json()
    assert len(body["nodes"]) == 8
    assert any(
        edge["prereq"] == "python" and edge["successor"] == "scikit-learn"
        for edge in body["edges"]
    )


def test_gap_analysis(client: TestClient, auth: dict[str, str]) -> None:
    response = client.post(
        "/api/v1/gap-analysis",
        headers=auth,
        json={"learner_id": "l_demo", "role_id": "r_ds"},
    )
    assert response.status_code == 200
    body = response.json()
    assert 0.0 <= body["readiness"] <= 1.0
    assert body["readiness_at_deadline"] >= body["readiness"]
    gaps = [item["gap"] for item in body["missing_skills"]]
    assert gaps == sorted(gaps, reverse=True)
    assert any(item["skill_id"] == "ml" for item in body["missing_skills"])


def test_gap_unknown_learner_is_problem(client: TestClient, auth: dict[str, str]) -> None:
    response = client.post(
        "/api/v1/gap-analysis",
        headers=auth,
        json={"learner_id": "nope", "role_id": "r_ds"},
    )
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")


def test_roadmap_lifecycle(client: TestClient, auth: dict[str, str]) -> None:
    created = client.post(
        "/api/v1/roadmaps",
        headers=auth,
        json={"learner_id": "l_demo", "role_id": "r_ds", "weekly_hours": 8},
    )
    assert created.status_code == 200
    body = created.json()
    roadmap_id = body["roadmap_id"]
    assert body["version"] == 1
    assert len(body["order"]) == 8
    assert body["solver"]["name"] == "dp-exact"
    assert body["objective"]["Z"] > 0
    assert body["objective"]["calendar_weeks"] > 0
    assert all(task["name"] for task in body["tasks"])

    fetched = client.get(f"/api/v1/roadmaps/{roadmap_id}", headers=auth)
    assert fetched.status_code == 200
    assert fetched.json()["order"] == body["order"]

    first = body["order"][0]
    preview = client.post(
        f"/api/v1/roadmaps/{roadmap_id}/events",
        headers=auth,
        json={"type": "skill_completed", "payload": {"skill_id": first}, "preview": True},
    )
    assert preview.status_code == 200
    assert preview.json()["roadmap"]["version"] == 2
    assert client.get(f"/api/v1/roadmaps/{roadmap_id}", headers=auth).json()["version"] == 1

    committed = client.post(
        f"/api/v1/roadmaps/{roadmap_id}/events",
        headers=auth,
        json={"type": "skill_completed", "payload": {"skill_id": first}},
    )
    assert committed.status_code == 200
    assert committed.json()["roadmap"]["version"] == 2
    assert first not in committed.json()["roadmap"]["order"]
    assert len(committed.json()["roadmap"]["order"]) == 7

    budget = client.post(
        f"/api/v1/roadmaps/{roadmap_id}/events",
        headers=auth,
        json={"type": "budget_change", "payload": {"weekly_hours": 12}},
    )
    assert budget.status_code == 200
    assert budget.json()["roadmap"]["version"] == 3
    assert budget.json()["roadmap"]["state"]["weekly_hours"] == 12


def test_roadmap_not_found(client: TestClient, auth: dict[str, str]) -> None:
    response = client.get("/api/v1/roadmaps/rm_missing", headers=auth)
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")


def test_cost_cap_selects_zero_cost_subset(client: TestClient, auth: dict[str, str]) -> None:
    response = client.post(
        "/api/v1/roadmaps",
        headers=auth,
        json={"learner_id": "l_demo", "role_id": "r_mle", "cost_cap": 0},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["objective"]["total_cost"] == 0.0
    assert "ml" not in body["selected_skills"]
    assert body["selected_skills"]


def test_validation_errors_are_problem_json(client: TestClient, auth: dict[str, str]) -> None:
    response = client.post("/api/v1/roadmaps", headers=auth, json={"learner_id": "l_demo"})
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["errors"]


def test_two_learners_are_isolated(client: TestClient, auth: dict[str, str]) -> None:
    first = client.post(
        "/api/v1/gap-analysis", headers=auth, json={"learner_id": "l_demo", "role_id": "r_ds"}
    ).json()
    second = client.post(
        "/api/v1/gap-analysis", headers=auth, json={"learner_id": "l_second", "role_id": "r_ds"}
    ).json()
    assert first["readiness"] != second["readiness"]
