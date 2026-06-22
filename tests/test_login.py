"""ログイン機能テスト（POST /api/auth/login）"""
from datetime import datetime, timedelta

from tests.conftest import make_user


def test_ログイン成功_メニューへリダイレクト(client, db):
    make_user(db)
    res = client.post("/api/auth/login", json={"loginId": "testuser", "password": "Pass1234"})
    assert res.status_code == 200
    assert res.json()["redirect"] == "/menu"
    assert "session_id" in res.cookies


def test_ログイン失敗_ユーザー不在(client, db):
    res = client.post("/api/auth/login", json={"loginId": "nobody", "password": "Pass1234"})
    assert res.status_code == 401
    assert res.json()["code"] == "AUTH_FAILED"


def test_ログイン失敗_パスワード誤り(client, db):
    make_user(db)
    res = client.post("/api/auth/login", json={"loginId": "testuser", "password": "wrong"})
    assert res.status_code == 401
    assert res.json()["code"] == "AUTH_FAILED"


def test_ログイン失敗_論理削除ユーザー(client, db):
    make_user(db, delete_flg=1)
    res = client.post("/api/auth/login", json={"loginId": "testuser", "password": "Pass1234"})
    assert res.status_code == 401


def test_ロック中ユーザーはログイン拒否(client, db):
    make_user(db, locked_at=datetime.now(), lock_count=1)
    res = client.post("/api/auth/login", json={"loginId": "testuser", "password": "Pass1234"})
    assert res.status_code == 423
    assert res.json()["code"] == "ACCOUNT_LOCKED"


def test_3回失敗でアカウントロック(client, db):
    make_user(db)
    for _ in range(2):
        client.post("/api/auth/login", json={"loginId": "testuser", "password": "wrong"})
    res = client.post("/api/auth/login", json={"loginId": "testuser", "password": "wrong"})
    assert res.status_code == 401
    # 次回ログインでロック確認
    res2 = client.post("/api/auth/login", json={"loginId": "testuser", "password": "Pass1234"})
    assert res2.status_code == 423


def test_パスワード有効期限切れ_リセット画面へ(client, db):
    expired_date = datetime.now() - timedelta(days=181)
    make_user(db, password_changed_at=expired_date)
    res = client.post("/api/auth/login", json={"loginId": "testuser", "password": "Pass1234"})
    assert res.status_code == 200
    assert res.json()["redirect"] == "/password-reset"
    assert res.json()["reason"] == "PASSWORD_EXPIRED"
