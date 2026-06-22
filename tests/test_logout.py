"""ログアウト機能テスト（POST /api/auth/logout）"""
from tests.conftest import make_user
from src.auth import create_session


def test_ログアウト成功_セッション無効化しloginへリダイレクト(client, db):
    user = make_user(db)
    session_id = create_session(db, user.id, "127.0.0.1")

    client.cookies.set("session_id", session_id)
    res = client.post("/api/auth/logout")

    assert res.status_code == 303
    assert res.headers["location"].endswith("/login")
    # Cookie が空になっていること
    assert res.cookies.get("session_id", "") == ""


def test_ログアウト_セッションなしでも正常に動作(client, db):
    res = client.post("/api/auth/logout")
    assert res.status_code == 303
    assert res.headers["location"].endswith("/login")
