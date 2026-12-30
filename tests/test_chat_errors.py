import pytest

from tests.mock_model import GREETING
from tests.test_chat_stream import complete, events

pytestmark = pytest.mark.parametrize("suffix", ["", "/stream"], ids=["json", "sse"])


def rejected(client, db, mock_model, suffix, status, headers=None, idol=4, message="안녕"):
    response = client.post(f"/idols/{idol}/chat{suffix}", headers=headers, json={"message": message})
    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/json")
    assert "detail" in response.json()
    mock_model.calls.assert_not_called()
    assert db.execute("SELECT count(*) FROM chat_messages").fetchone()[0] == 0


def test_chat_without_token(client, db, mock_model, suffix):
    rejected(client, db, mock_model, suffix, 401)


def test_chat_unknown_idol(client, db, mock_model, suffix, fan_a):
    rejected(client, db, mock_model, suffix, 404, fan_a.headers, idol=999)


@pytest.mark.parametrize("message", ["", "   "], ids=["empty", "spaces"])
def test_chat_invalid_message(client, db, mock_model, suffix, fan_a, message):
    rejected(client, db, mock_model, suffix, 422, fan_a.headers, message=message)


@pytest.mark.parametrize("expired", [True, False], ids=["expired", "one-second-left"])
def test_chat_token_expiration(client, db, mock_model, suffix, fan_a, expired_token, expired):
    if expired:
        rejected(client, db, mock_model, suffix, 401, expired_token)
        return
    response = client.post("/idols/4/chat" + suffix, headers=fan_a.headers, json={"message": "안녕"})
    assert response.status_code == 200
    if suffix:
        assert complete(events(response), None) == GREETING
        mock_model.calls.assert_any_call("final")
    else:
        assert response.json() == {"reply": GREETING, "photo_url": None}
    mock_model.calls.assert_any_call("agent")
