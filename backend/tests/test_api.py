"""Tests for system, suites and runs endpoints."""

from __future__ import annotations

from tests.conftest import FailingOllama, make_client


def test_health_and_servers(client):
    assert client.get("/api/health").json()["status"] == "ok"
    servers = client.get("/api/servers").json()
    assert servers[0]["kind"] == "local"


def test_models(client):
    models = client.get("/api/models").json()
    assert models[0]["name"] == "fake:3b"


def test_list_suites(client):
    suites = client.get("/api/suites").json()
    assert any(s["key"] == "core" for s in suites)
    assert client.get("/api/suites/core").status_code == 200
    assert client.get("/api/suites/missing").status_code == 404


def test_run_unknown_suite(client):
    resp = client.post("/api/runs", json={"suite": "missing", "models": ["fake:3b"]})
    assert resp.status_code == 404


def test_run_streams_and_persists(client):
    with client.stream(
        "POST",
        "/api/runs",
        json={"suite": "core", "models": ["fake:3b", "other:3b"], "unload_between": True},
    ) as r:
        assert r.status_code == 200
        text = "".join(r.iter_text())

    assert text.count('"type": "model_start"') == 2
    assert text.count('"type": "model_done"') == 2
    assert '"type": "all_done"' in text

    runs = client.get("/api/runs").json()
    assert len(runs) == 1
    run_id = runs[0]["id"]

    detail = client.get(f"/api/runs/{run_id}").json()
    assert detail["status"] == "done"
    assert len(detail["results"]) == 12  # 2 models x 6 core tasks
    assert len(detail["scores"]) == 2
    assert detail["scores"][0]["avg_score"] > 0
    assert detail["scores"][0]["vram_mb"] == 2500


def test_run_error_is_recorded(app_env, monkeypatch):
    with make_client(monkeypatch, FailingOllama()) as c:
        with c.stream("POST", "/api/runs", json={"suite": "code", "models": ["fake:3b"]}) as r:
            text = "".join(r.iter_text())
        assert '"type": "error"' in text
        run_id = c.get("/api/runs").json()[0]["id"]
        detail = c.get(f"/api/runs/{run_id}").json()
    assert detail["status"] == "done"
    assert all(r["error"] for r in detail["results"])


def test_export_formats(client):
    with client.stream("POST", "/api/runs", json={"suite": "core", "models": ["fake:3b"]}) as r:
        "".join(r.iter_text())
    run_id = client.get("/api/runs").json()[0]["id"]

    md = client.get(f"/api/runs/{run_id}/export", params={"format": "md"})
    assert md.status_code == 200 and "# ModelBench run" in md.text

    csv_resp = client.get(f"/api/runs/{run_id}/export", params={"format": "csv"})
    assert "model,task,category" in csv_resp.text

    js = client.get(f"/api/runs/{run_id}/export", params={"format": "json"}).json()
    assert js["id"] == run_id


def test_delete_run(client):
    with client.stream("POST", "/api/runs", json={"suite": "code", "models": ["fake:3b"]}) as r:
        "".join(r.iter_text())
    run_id = client.get("/api/runs").json()[0]["id"]
    assert client.delete(f"/api/runs/{run_id}").status_code == 204
    assert client.get(f"/api/runs/{run_id}").status_code == 404
