import json

from tests.mock_model import CAPTION, GREETING, PHOTO


def events(response):
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    result = []
    for block in response.text.replace("\r\n", "\n").split("\n\n"):
        lines = [line for line in block.splitlines() if line and not line.startswith(":")]
        if not lines:
            continue
        event, data = lines
        assert event.startswith("event:") and data.startswith("data:")
        result.append((event[6:].strip(), json.loads(data[5:])))
    return result


def complete(parts, url):
    assert parts[-1] == ("done", {"photo_url": url})
    assert len(parts) >= 2
    assert all(name == "delta" and data["text"] for name, data in parts[:-1])
    return "".join(data["text"] for _, data in parts[:-1])


def stream(client, fan, message):
    return events(client.post("/idols/4/chat/stream", headers=fan.headers, json={"message": message}))


def test_stream_greeting(client, fan_a):
    assert complete(stream(client, fan_a, "안녕"), None) == GREETING


def test_stream_photo(client, fan_a, photo_dir):
    status, *parts = stream(client, fan_a, PHOTO)
    assert status[0] == "status"
    assert status[1]["tool"] == "send_photo" and status[1]["message"].strip()
    assert complete(parts, "/photos/test.png") == CAPTION
    assert (photo_dir / "test.png").read_bytes().startswith(b"\x89PNG")


def test_stream_interrupted(client, fan_a, mock_model, db):
    mock_model.interrupt = True
    assert stream(client, fan_a, "안녕") == [("delta", {"text": GREETING[:3]})]
    assert db.execute("SELECT count(*) FROM chat_messages").fetchone()[0] == 0
    response = client.get("/idols/4/chat", headers=fan_a.headers)
    assert response.status_code == 200 and response.json() == []
