from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from app import main
from app.agents import photo, tools
from app.core.security import hash_password
from app.db.database import connect
from tests.mock_model import PHOTO
from tests.test_chat_stream import complete, events

CHAT = "/idols/4/chat"
SCHEDULE = {"idol_number": 4, "title": "테스트", "starts_at": "2031-01-10T20:00:00+09:00"}


@pytest.mark.parametrize("key", [None, "wrong"])
@pytest.mark.parametrize("path", [CHAT, CHAT + "/stream", "/manager/schedules"])
def test_service_key_required(client, fan_a, mock_model, path, key, db):
    del client.headers["X-API-Key"]
    if key:
        client.headers["X-API-Key"] = key
    response = client.post(path, headers=fan_a.headers, json=SCHEDULE if "manager" in path else {"message": "안녕"})
    assert response.status_code == 401
    mock_model.calls.assert_not_called()
    assert db.execute("SELECT count(*) FROM chat_messages").fetchone()[0] == 0


def test_manager_login_and_permissions(client, fan_a, db, fixed_time):
    path = "/manager/schedules"
    assert client.post(path, headers=fan_a.headers, json=SCHEDULE).status_code == 403
    login = client.post("/auth/login", json={"username": "manager", "password": "test-manager-password"})
    assert login.status_code == 200
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    expires = db.execute(
        "SELECT expires_at FROM sessions JOIN users ON users.id=sessions.user_id WHERE role='manager'"
    ).fetchone()[0]
    assert expires == fixed_time.timestamp() + 3600
    assert client.post(path, headers=headers, json=SCHEDULE).status_code == 201
    del client.headers["X-API-Key"]
    assert client.post(path, headers=headers, json=SCHEDULE).status_code == 401


def test_restart_preserves_history_and_rotates_manager(client, fan_a, db_path, monkeypatch):
    monkeypatch.setenv("GIT_SHA", "abc123")
    monkeypatch.setenv("DEPLOYED_AT", "2026-12-30T12:00:00Z")
    assert client.post(CHAT, headers=fan_a.headers, json={"message": "안녕"}).status_code == 200
    history = client.get(CHAT, headers=fan_a.headers).json()
    assert len(history) == 2
    with closing(connect(db_path)) as db, db:
        db.execute("UPDATE users SET password_hash=? WHERE username='manager'", (hash_password("manager1234"),))
    old = {"username": "manager", "password": "manager1234"}
    token = client.post("/auth/login", json=old).json()["access_token"]
    with TestClient(main.app) as restarted:
        assert restarted.get("/health").json() == {"status": "ok"}
        assert restarted.get("/version").json() == {"git_sha": "abc123", "deployed_at": "2026-12-30T12:00:00Z"}
        assert restarted.get(CHAT, headers=fan_a.headers).json() == history
        assert restarted.get("/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 401
        assert restarted.post("/auth/login", json=old).status_code == 401
        assert (
            restarted.post("/auth/login", json={"username": "manager", "password": "test-manager-password"}).status_code
            == 200
        )


@pytest.mark.parametrize("disabled", [True, False], ids=["vm", "no-codex"])
@pytest.mark.parametrize("suffix", ["", "/stream"])
def test_photo_without_generator(client, fan_a, db, photo_dir, monkeypatch, disabled, suffix):
    monkeypatch.setenv("IDOL_PHOTOS_ENABLED", "0" if disabled else "1")
    monkeypatch.setattr(tools, "generate_photo", photo.generate_photo)
    monkeypatch.setattr(photo.shutil, "which", lambda *args, **kwargs: None)
    response = client.post(CHAT + suffix, headers=fan_a.headers, json={"message": PHOTO})
    assert response.status_code == 200
    if suffix:
        status, *parts = events(response)
        assert status[0] == "status" and status[1]["tool"] == "send_photo"
        assert complete(parts, None)
    else:
        assert response.json()["reply"] and response.json()["photo_url"] is None
    assert not list(photo_dir.iterdir())
    assert db.execute("SELECT count(*) FROM photo_deliveries").fetchone()[0] == 0
    assert client.get(CHAT, headers=fan_a.headers).json()[-1]["photo_url"] is None
