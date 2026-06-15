"""GET /api/taxonomy — returns the editorial fixture for the FE."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_get_taxonomy_returns_full_fixture(client: TestClient) -> None:
    resp = client.get("/api/taxonomy")
    assert resp.status_code == 200
    body = resp.json()

    assert len(body["departments"]) == 14
    assert len(body["priorities"]) == 8
    assert len(body["tasks"]) >= 10  # global vocab; we have 56

    sd = next(d for d in body["departments"] if d["key"] == "software_development")
    role_keys = {r["key"] for r in sd["roles"]}
    assert {"frontend", "backend", "fullstack", "devops"}.issubset(role_keys)

    # Spot-check a role's task list resolves into the global tasks vocab.
    backend = next(r for r in sd["roles"] if r["key"] == "backend")
    global_task_keys = {t["key"] for t in body["tasks"]}
    assert all(t in global_task_keys for t in backend["tasks"])
    assert len(backend["tasks"]) >= 10


def test_get_taxonomy_sets_cache_headers(client: TestClient) -> None:
    resp = client.get("/api/taxonomy")
    assert resp.status_code == 200
    cache_control = resp.headers.get("cache-control", "").lower()
    assert "public" in cache_control
    assert "max-age" in cache_control


def test_get_taxonomy_is_public(client: TestClient) -> None:
    """No auth header → still 200. The FE calls this from /onboarding before
    the user has fully landed on a session-cookied surface."""
    resp = client.get("/api/taxonomy")
    assert resp.status_code == 200
