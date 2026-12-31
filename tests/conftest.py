from base64 import b64decode
from contextlib import closing
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app import main
from app.agents import tools
from app.core import dependencies
from app.core.security import hash_token
from app.db import auth
from app.db.database import KST, connect
from app.services import auth as sessions
from app.services import chat
from tests.mock_model import MockModel


@pytest.fixture
def fixed_time(monkeypatch):
    now = datetime(2027, 1, 10, 12, tzinfo=KST)

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now.astimezone(tz)

    for module in (sessions, chat, tools):
        monkeypatch.setattr(module, "datetime", Clock)
    return now


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "test.db"


@pytest.fixture
def photo_dir(tmp_path):
    return tmp_path / "photos"


@pytest.fixture
def mock_model():
    return MockModel(calls=Mock())


@pytest.fixture
def fake_photo(monkeypatch, photo_dir):
    def save(reference, scene, destination):
        assert destination.parent == photo_dir
        destination.write_bytes(
            b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
        )

    monkeypatch.setattr(tools, "generate_photo", save)
    monkeypatch.setattr(tools, "uuid4", lambda: SimpleNamespace(hex="test"))


@pytest.fixture
def client(monkeypatch, db_path, photo_dir, mock_model, fake_photo, fixed_time):
    for key in (
        "IDOL_PHOTOS_ENABLED",
        "UPSTAGE_API_KEY",
        "LANGSMITH_TRACING",
        "LANGCHAIN_TRACING_V2",
        "LANGCHAIN_TRACING",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(main, "DB_PATH", db_path)
    monkeypatch.setattr(main, "PHOTO_DIR", photo_dir)
    monkeypatch.setattr(
        main,
        "load_settings",
        lambda: SimpleNamespace(
            upstage_api_key=SecretStr("offline"),
            service_api_key=SecretStr("test-key"),
            manager_password=SecretStr("test-manager-password"),
        ),
    )
    monkeypatch.setattr(main, "build_model", lambda key: mock_model)

    def test_db():
        with closing(connect(db_path)) as db:
            yield db

    monkeypatch.setitem(main.app.dependency_overrides, dependencies.get_db, test_db)
    monkeypatch.setattr(main.app, "state", type(main.app.state)())
    with TestClient(main.app) as http:
        http.headers["X-API-Key"] = "test-key"
        yield http


@pytest.fixture
def db(client, db_path):
    with closing(connect(db_path)) as connection:
        yield connection


def make_fan(db, name, expires):
    auth.insert_user(db, name, name, "unused", "fan")
    uid = auth.find_user(db, name)["id"]
    auth.insert_session(db, hash_token(name), uid, expires)
    return SimpleNamespace(id=uid, headers={"Authorization": f"Bearer {name}"})


@pytest.fixture
def fan_a(db, fixed_time):
    return make_fan(db, "fanA", fixed_time.timestamp() + 1)


@pytest.fixture
def fan_b(db, fixed_time):
    return make_fan(db, "fanB", fixed_time.timestamp() + 3600)


@pytest.fixture
def expired_token(db, fixed_time):
    return make_fan(db, "expired", fixed_time.timestamp()).headers
