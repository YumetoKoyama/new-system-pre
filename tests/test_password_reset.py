"""パスワード変更機能テスト（POST /api/auth/change-password）"""
from datetime import datetime

from tests.conftest import make_user


def test_パスワード変更成功(client, db):
    make_user(db)
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "testuser", "currentPassword": "Pass1234", "newPassword": "NewPass56"},
    )
    assert res.status_code == 200
    assert "パスワードを変更しました" in res.json()["message"]
    assert "session_id" in res.cookies


def test_パスワード変更失敗_ユーザー不在(client, db):
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "nobody", "currentPassword": "Pass1234", "newPassword": "New5678"},
    )
    assert res.status_code == 401


def test_パスワード変更失敗_現在PW誤り(client, db):
    make_user(db)
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "testuser", "currentPassword": "wrong", "newPassword": "New5678"},
    )
    assert res.status_code == 401


def test_パスワード変更失敗_直前と同じPW(client, db):
    make_user(db, password_prev="Old1111")
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "testuser", "currentPassword": "Pass1234", "newPassword": "Old1111"},
    )
    assert res.status_code == 400
    assert res.json()["code"] == "VALIDATION_ERROR"


def test_パスワード変更失敗_ポリシー違反_短すぎ(client, db):
    make_user(db)
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "testuser", "currentPassword": "Pass1234", "newPassword": "ab1"},
    )
    assert res.status_code == 400
    assert res.json()["code"] == "VALIDATION_ERROR"


def test_パスワード変更失敗_ポリシー違反_数字のみ(client, db):
    make_user(db)
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "testuser", "currentPassword": "Pass1234", "newPassword": "12345678"},
    )
    assert res.status_code == 400


def test_パスワード変更失敗_ロック中(client, db):
    make_user(db, locked_at=datetime.now(), lock_count=1)
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "testuser", "currentPassword": "Pass1234", "newPassword": "New5678"},
    )
    assert res.status_code == 423
    assert res.json()["code"] == "ACCOUNT_LOCKED"
