import importlib
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient


def _client(monkeypatch, token="", require="false"):
    monkeypatch.setenv("RUNNER_TOKEN", token)
    monkeypatch.setenv("REQUIRE_RUNNER_TOKEN", require)
    import main

    importlib.reload(main)
    return TestClient(main.app), main


def _db():
    db = MagicMock()
    db.get_run.return_value = {"status": "pending", "brand_id": 1}
    return db


BODY = {"engines": ["openai"], "samples_per_question": 1}


def test_execute_rejects_missing_token(monkeypatch):
    client, _ = _client(monkeypatch, token="s3cret")
    assert client.post("/runs/1/execute", json=BODY).status_code == 401


def test_execute_rejects_wrong_token(monkeypatch):
    client, _ = _client(monkeypatch, token="s3cret")
    r = client.post("/runs/1/execute", json=BODY, headers={"Authorization": "Bearer nope"})
    assert r.status_code == 401


def test_execute_accepts_right_token(monkeypatch):
    client, main = _client(monkeypatch, token="s3cret")
    with patch.object(main, "Database", return_value=_db()), patch.object(main, "execute_run"):
        r = client.post("/runs/1/execute", json=BODY, headers={"Authorization": "Bearer s3cret"})
    assert r.status_code == 202


def test_required_token_missing_refuses(monkeypatch):
    client, _ = _client(monkeypatch, token="", require="true")
    assert client.post("/runs/1/execute", json=BODY).status_code == 503


def test_rejects_unknown_engine_and_too_many_samples(monkeypatch):
    client, main = _client(monkeypatch)
    with patch.object(main, "Database", return_value=_db()):
        assert client.post("/runs/1/execute", json={"engines": ["evil"], "samples_per_question": 1}).status_code == 422
        assert client.post("/runs/1/execute", json={"engines": ["openai"], "samples_per_question": 50}).status_code == 422


def test_health_is_open(monkeypatch):
    client, _ = _client(monkeypatch, token="s3cret")
    assert client.get("/health").status_code == 200
