"""パスワード忘れ対応フローテスト

対象エンドポイント:
  POST /api/auth/forgot-password
  POST /api/auth/reset-password-by-token
"""
from datetime import datetime, timedelta
from unittest.mock import patch

import pytest

from src.db_models import PasswordResetToken
from tests.conftest import make_user

MOCK_SEND = "src.app.send_password_reset_email"


# =====================================================================
# POST /api/auth/forgot-password
# =====================================================================

class TestForgotPassword:
    """forgot-password エンドポイントの正常系・異常系テスト"""

    def test_正常_ユーザー存在かつメール一致でsentを返す(self, client, db):
        make_user(db, login_id="user1", email="user1@example.com")
        with patch(MOCK_SEND) as mock_send:
            res = client.post(
                "/api/auth/forgot-password",
                json={"loginId": "user1", "email": "user1@example.com"},
            )
        assert res.status_code == 200
        assert res.json()["message"] == "sent"
        mock_send.assert_called_once()

    def test_正常_メール送信にリセットURLが含まれる(self, client, db):
        make_user(db, login_id="user2", email="user2@example.com")
        captured = {}
        def capture(email, url):
            captured["email"] = email
            captured["url"] = url
        with patch(MOCK_SEND, side_effect=capture):
            client.post(
                "/api/auth/forgot-password",
                json={"loginId": "user2", "email": "user2@example.com"},
            )
        assert captured["email"] == "user2@example.com"
        assert "/password-reset?token=" in captured["url"]

    def test_正常_トークンがDBに登録される(self, client, db):
        make_user(db, login_id="user3", email="user3@example.com")
        with patch(MOCK_SEND):
            client.post(
                "/api/auth/forgot-password",
                json={"loginId": "user3", "email": "user3@example.com"},
            )
        tokens = db.query(PasswordResetToken).all()
        assert len(tokens) == 1
        assert tokens[0].used_flg == 0
        # 有効期限が約30分後
        assert tokens[0].expires_at > datetime.now() + timedelta(minutes=29)

    def test_正常_メール大文字小文字を区別しない(self, client, db):
        make_user(db, login_id="user4", email="User4@Example.com")
        with patch(MOCK_SEND) as mock_send:
            res = client.post(
                "/api/auth/forgot-password",
                json={"loginId": "user4", "email": "user4@EXAMPLE.COM"},
            )
        assert res.status_code == 200
        assert res.json()["message"] == "sent"
        mock_send.assert_called_once()

    def test_異常_ユーザー不在でも200を返す(self, client, db):
        """情報漏洩防止のため存在しないユーザーでも200"""
        with patch(MOCK_SEND) as mock_send:
            res = client.post(
                "/api/auth/forgot-password",
                json={"loginId": "nobody", "email": "nobody@example.com"},
            )
        assert res.status_code == 200
        assert res.json()["message"] == "sent"
        mock_send.assert_not_called()

    def test_異常_メール不一致でも200を返す(self, client, db):
        """情報漏洩防止のためメール不一致でも200"""
        make_user(db, login_id="user5", email="user5@example.com")
        with patch(MOCK_SEND) as mock_send:
            res = client.post(
                "/api/auth/forgot-password",
                json={"loginId": "user5", "email": "wrong@example.com"},
            )
        assert res.status_code == 200
        assert res.json()["message"] == "sent"
        mock_send.assert_not_called()

    def test_異常_メール未設定ユーザーでも200を返す(self, client, db):
        """emailカラムがNULLのユーザーは不一致扱いで200"""
        make_user(db, login_id="user6", email=None)
        with patch(MOCK_SEND) as mock_send:
            res = client.post(
                "/api/auth/forgot-password",
                json={"loginId": "user6", "email": "user6@example.com"},
            )
        assert res.status_code == 200
        assert res.json()["message"] == "sent"
        mock_send.assert_not_called()

    def test_正常_既存未使用トークンが無効化される(self, client, db):
        """2回リクエスト時に古いトークンがused_flg=1になる"""
        make_user(db, login_id="user7", email="user7@example.com")
        with patch(MOCK_SEND):
            client.post(
                "/api/auth/forgot-password",
                json={"loginId": "user7", "email": "user7@example.com"},
            )
        first_token = db.query(PasswordResetToken).first()
        first_token_value = first_token.token

        with patch(MOCK_SEND):
            client.post(
                "/api/auth/forgot-password",
                json={"loginId": "user7", "email": "user7@example.com"},
            )

        db.expire_all()
        tokens = db.query(PasswordResetToken).all()
        assert len(tokens) == 2
        old = next(t for t in tokens if t.token == first_token_value)
        new = next(t for t in tokens if t.token != first_token_value)
        assert old.used_flg == 1
        assert new.used_flg == 0

    def test_異常_メール送信失敗でも200を返す(self, client, db):
        """SMTPエラーが起きてもユーザーには同じレスポンス"""
        make_user(db, login_id="user8", email="user8@example.com")
        with patch(MOCK_SEND, side_effect=Exception("SMTP error")):
            res = client.post(
                "/api/auth/forgot-password",
                json={"loginId": "user8", "email": "user8@example.com"},
            )
        assert res.status_code == 200
        assert res.json()["message"] == "sent"


# =====================================================================
# POST /api/auth/reset-password-by-token
# =====================================================================

def _create_token(db, user_id, minutes=30, used_flg=0):
    """テスト用トークンをDBに直接生成する"""
    import secrets as _secrets
    token = _secrets.token_urlsafe(32)
    prt = PasswordResetToken(
        user_id=user_id,
        token=token,
        expires_at=datetime.now() + timedelta(minutes=minutes),
        used_flg=used_flg,
    )
    db.add(prt)
    db.commit()
    db.refresh(prt)
    return token


class TestResetPasswordByToken:
    """reset-password-by-token エンドポイントの正常系・異常系テスト"""

    def test_正常_有効なトークンでPW変更成功(self, client, db):
        user = make_user(db, login_id="reset1", email="reset1@example.com")
        token = _create_token(db, user.id)
        res = client.post(
            "/api/auth/reset-password-by-token",
            json={"token": token, "newPassword": "NewPass99"},
        )
        assert res.status_code == 200
        assert "パスワードを変更しました" in res.json()["message"]

    def test_正常_PW変更後に新セッションが発行される(self, client, db):
        user = make_user(db, login_id="reset2", email="reset2@example.com")
        token = _create_token(db, user.id)
        res = client.post(
            "/api/auth/reset-password-by-token",
            json={"token": token, "newPassword": "NewPass99"},
        )
        assert res.status_code == 200
        assert "session_id" in res.cookies

    def test_正常_使用済みトークンがused_flg1になる(self, client, db):
        user = make_user(db, login_id="reset3", email="reset3@example.com")
        token = _create_token(db, user.id)
        client.post(
            "/api/auth/reset-password-by-token",
            json={"token": token, "newPassword": "NewPass99"},
        )
        db.expire_all()
        prt = db.query(PasswordResetToken).filter(PasswordResetToken.token == token).first()
        assert prt.used_flg == 1

    def test_異常_存在しないトークンは400(self, client, db):
        make_user(db, login_id="reset4")
        res = client.post(
            "/api/auth/reset-password-by-token",
            json={"token": "invalid_token_value", "newPassword": "NewPass99"},
        )
        assert res.status_code == 400
        assert res.json()["code"] == "INVALID_TOKEN"

    def test_異常_使用済みトークンは400(self, client, db):
        user = make_user(db, login_id="reset5", email="reset5@example.com")
        token = _create_token(db, user.id, used_flg=1)
        res = client.post(
            "/api/auth/reset-password-by-token",
            json={"token": token, "newPassword": "NewPass99"},
        )
        assert res.status_code == 400
        assert res.json()["code"] == "INVALID_TOKEN"

    def test_異常_期限切れトークンは400(self, client, db):
        user = make_user(db, login_id="reset6", email="reset6@example.com")
        token = _create_token(db, user.id, minutes=-1)
        res = client.post(
            "/api/auth/reset-password-by-token",
            json={"token": token, "newPassword": "NewPass99"},
        )
        assert res.status_code == 400
        assert res.json()["code"] == "INVALID_TOKEN"

    def test_異常_ポリシー違反_短すぎる(self, client, db):
        user = make_user(db, login_id="reset7", email="reset7@example.com")
        token = _create_token(db, user.id)
        res = client.post(
            "/api/auth/reset-password-by-token",
            json={"token": token, "newPassword": "Ab1"},
        )
        assert res.status_code == 400
        assert res.json()["code"] == "VALIDATION_ERROR"

    def test_異常_ポリシー違反_数字のみ(self, client, db):
        user = make_user(db, login_id="reset8", email="reset8@example.com")
        token = _create_token(db, user.id)
        res = client.post(
            "/api/auth/reset-password-by-token",
            json={"token": token, "newPassword": "12345678"},
        )
        assert res.status_code == 400
        assert res.json()["code"] == "VALIDATION_ERROR"

    def test_異常_直前と同じPWはエラー(self, client, db):
        user = make_user(db, login_id="reset9", password_prev="OldPass1", email="reset9@example.com")
        token = _create_token(db, user.id)
        res = client.post(
            "/api/auth/reset-password-by-token",
            json={"token": token, "newPassword": "OldPass1"},
        )
        assert res.status_code == 400
        assert res.json()["code"] == "VALIDATION_ERROR"
