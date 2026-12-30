from contextlib import closing

import pytest

from app.db import chat
from app.db.database import connect
from tests.mock_model import CAPTION, GREETING, PHOTO
from tests.test_chat_stream import complete, events


@pytest.mark.parametrize("suffix", ["", "/stream"], ids=["json", "sse"])
@pytest.mark.parametrize(
    "message,reply,url", [("안녕", GREETING, None), (PHOTO, CAPTION, "/photos/test.png")], ids=["greeting", "photo"]
)
def test_chat_saved_and_private(client, fan_a, fan_b, db_path, suffix, message, reply, url):
    path = "/idols/4/chat"
    response = client.post(path + suffix, headers=fan_a.headers, json={"message": message})
    assert response.status_code == 200
    if suffix:
        parts = events(response)
        assert complete(parts[1:] if url else parts, url) == reply
    else:
        assert response.json() == {"reply": reply, "photo_url": url}
    expected = [
        {"role": "user", "content": message, "photo_url": None},
        {"role": "assistant", "content": reply, "photo_url": url},
    ]
    with closing(connect(db_path)) as db:
        rows = db.execute("SELECT user_id,idol_number,role,content,photo_url FROM chat_messages ORDER BY id")
        assert [dict(row) for row in rows] == [dict(item, user_id=fan_a.id, idol_number=4) for item in expected]
    for fan, history in ((fan_a, expected), (fan_b, [])):
        result = client.get(path, headers=fan.headers)
        assert result.status_code == 200 and result.json() == history


def test_chat_separated_by_idol(db, fan_a):
    chat.save_exchange(db, fan_a.id, 4, "해온 질문", "해온 답변", None, None)
    chat.save_exchange(db, fan_a.id, 1, "다른 질문", "다른 답변", None, None)
    for query in (chat.history, chat.recent_messages):
        rows = query(db, fan_a.id, 4)
        assert [(row["role"], row["content"]) for row in rows] == [("user", "해온 질문"), ("assistant", "해온 답변")]
