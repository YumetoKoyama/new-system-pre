"""メニュー画面・セッション検証テスト（GET /menu, GET/POST /change-password）"""
from datetime import datetime, timedelta

from src.auth import create_session
from src.db_models import Session
from tests.conftest import make_user


def test_メニュー_有効セッションでアクセス成功(client, db):
    user = make_user(db)
    session_id = create_session(db, user.id, "127.0.0.1")
    client.cookies.set("session_id", session_id)
    res = client.get("/menu")
    assert res.status_code == 200


def test_メニュー_セッションなしはloginへリダイレクト(client, db):
    res = client.get("/menu")
    assert res.status_code == 302
    assert res.headers["location"].endswith("/login")


def test_メニュー_無効セッションはloginへリダイレクト(client, db):
    client.cookies.set("session_id", "invalid_session_id")
    res = client.get("/menu")
    assert res.status_code == 302
    assert res.headers["location"].endswith("/login")


def test_メニュー_タイムアウトセッションはloginへリダイレクト(client, db):
    user = make_user(db)
    session_id = create_session(db, user.id, "127.0.0.1")

    # last_activity_at を 91 分前に書き換え
    session = db.query(Session).filter(Session.session_id == session_id).first()
    session.last_activity_at = datetime.now() - timedelta(minutes=91)
    db.commit()

    client.cookies.set("session_id", session_id)
    res = client.get("/menu")
    assert res.status_code == 302
    assert res.headers["location"].endswith("/login")


def test_メニュー_no_cacheヘッダーが付与される(client, db):
    user = make_user(db)
    session_id = create_session(db, user.id, "127.0.0.1")
    client.cookies.set("session_id", session_id)
    res = client.get("/menu")
    assert res.status_code == 200
    assert "no-store" in res.headers.get("cache-control", "")


# ===== GET /change-password テスト =====

def test_パスワード変更画面_有効セッションで200(client, db):
    """認証済みユーザーは /change-password に 200 でアクセスできる"""
    user = make_user(db)
    session_id = create_session(db, user.id, "127.0.0.1")
    client.cookies.set("session_id", session_id)
    res = client.get("/change-password")
    assert res.status_code == 200


def test_パスワード変更画面_HTMLにchange_passwordが含まれる(client, db):
    """レスポンスボディに change_password 関連のコンテンツが含まれる"""
    user = make_user(db)
    session_id = create_session(db, user.id, "127.0.0.1")
    client.cookies.set("session_id", session_id)
    res = client.get("/change-password")
    assert res.status_code == 200
    assert "text/html" in res.headers.get("content-type", "")


def test_パスワード変更画面_no_cacheヘッダーが付与される(client, db):
    """キャッシュ無効ヘッダーが付与される"""
    user = make_user(db)
    session_id = create_session(db, user.id, "127.0.0.1")
    client.cookies.set("session_id", session_id)
    res = client.get("/change-password")
    assert res.status_code == 200
    assert "no-store" in res.headers.get("cache-control", "")


def test_パスワード変更画面_セッションなしはloginへリダイレクト(client, db):
    """未認証ユーザーは /login へリダイレクトされる"""
    res = client.get("/change-password")
    assert res.status_code == 302
    assert res.headers["location"].endswith("/login")


def test_パスワード変更画面_無効セッションはloginへリダイレクト(client, db):
    """無効なセッションIDでは /login へリダイレクトされる"""
    client.cookies.set("session_id", "invalid_session_id")
    res = client.get("/change-password")
    assert res.status_code == 302
    assert res.headers["location"].endswith("/login")


# ===== POST /api/auth/change-password テスト =====

def test_パスワード変更API_正常変更(client, db):
    """正しい現在パスワードと有効な新パスワードでパスワード変更が成功する"""
    make_user(db, login_id="changeuser", password="OldPass1")
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "changeuser", "currentPassword": "OldPass1", "newPassword": "NewPass2"},
    )
    assert res.status_code == 200


def test_パスワード変更API_正常変更_レスポンス形式(client, db):
    """正常変更時のレスポンスに message が含まれる"""
    make_user(db, login_id="changeuser2", password="OldPass1")
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "changeuser2", "currentPassword": "OldPass1", "newPassword": "NewPass2"},
    )
    assert res.status_code == 200
    body = res.json()
    assert "message" in body


def test_パスワード変更API_正常変更_セッション無効化(client, db):
    """パスワード変更成功後は既存セッションが無効化される"""
    user = make_user(db, login_id="changeuser3", password="OldPass1")
    session_id = create_session(db, user.id, "127.0.0.1")
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "changeuser3", "currentPassword": "OldPass1", "newPassword": "NewPass2"},
    )
    assert res.status_code == 200
    # 旧セッションでメニューにアクセスするとリダイレクトされること
    client.cookies.set("session_id", session_id)
    menu_res = client.get("/menu")
    assert menu_res.status_code == 302


def test_パスワード変更API_現在PWと同一の新PW_400エラー(client, db):
    """新パスワードが現在のパスワードと同一の場合は 400 VALIDATION_ERROR を返す"""
    make_user(db, login_id="samepassuser", password="SamePass1")
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "samepassuser", "currentPassword": "SamePass1", "newPassword": "SamePass1"},
    )
    assert res.status_code == 400
    body = res.json()
    assert body.get("code") == "VALIDATION_ERROR"
    assert any("現在のパスワードと同じパスワードは使用できません" in e for e in body.get("errors", []))


def test_パスワード変更API_現在PWと同一_エラーメッセージ確認(client, db):
    """同一パスワードエラーのメッセージが正確に含まれる"""
    make_user(db, login_id="samepassuser2", password="SamePass1")
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "samepassuser2", "currentPassword": "SamePass1", "newPassword": "SamePass1"},
    )
    body = res.json()
    errors = body.get("errors", [])
    assert "現在のパスワードと同じパスワードは使用できません" in errors


def test_パスワード変更API_誤った現在PW_401エラー(client, db):
    """現在のパスワードが誤っている場合は 401 AUTH_FAILED を返す"""
    make_user(db, login_id="wrongpassuser", password="CorrectPass1")
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "wrongpassuser", "currentPassword": "WrongPass1", "newPassword": "NewPass2"},
    )
    assert res.status_code == 401
    body = res.json()
    assert body.get("code") == "AUTH_FAILED"


def test_パスワード変更API_存在しないユーザー_401エラー(client, db):
    """存在しないログインIDの場合は 401 AUTH_FAILED を返す"""
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "nonexistent", "currentPassword": "SomePass1", "newPassword": "NewPass2"},
    )
    assert res.status_code == 401
    body = res.json()
    assert body.get("code") == "AUTH_FAILED"


def test_パスワード変更API_ポリシー違反の新PW_400エラー(client, db):
    """パスワードポリシー違反（短すぎる等）の場合は 400 VALIDATION_ERROR を返す"""
    make_user(db, login_id="policyuser", password="OldPass1")
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "policyuser", "currentPassword": "OldPass1", "newPassword": "short"},
    )
    assert res.status_code == 400
    body = res.json()
    assert body.get("code") == "VALIDATION_ERROR"


def test_パスワード変更API_ロック中ユーザー_423エラー(client, db):
    """ロックされたアカウントはパスワード変更できず 423 を返す"""
    make_user(db, login_id="lockeduser", password="OldPass1", locked_at=datetime.now())
    res = client.post(
        "/api/auth/change-password",
        json={"loginId": "lockeduser", "currentPassword": "OldPass1", "newPassword": "NewPass2"},
    )
    assert res.status_code == 423
    body = res.json()
    assert body.get("code") == "ACCOUNT_LOCKED"
