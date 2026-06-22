"""認証ユーティリティ：パスワード照合関数・セッション検証 Depends"""
import os
import secrets
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session as DBSession

from src.db_models import Session, SessionLocal, User

SESSION_TIMEOUT_MINUTES = 90
SECURE_COOKIE = os.getenv("SECURE_COOKIE", "true").lower() == "true"


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- パスワード関数（将来ハッシュ化対応のため分離） ---

def hash_password(plain: str) -> str:
    """パスワードを保存形式に変換する（現時点は平文のまま返す）"""
    return plain


def verify_password(plain: str, stored: str) -> bool:
    """入力値と保存値を照合する（タイミング攻撃対策のため compare_digest を使用）"""
    return secrets.compare_digest(plain, stored)


# --- セッション生成 ---

def create_session(db: DBSession, user_id: int, ip_address: Optional[str]) -> str:
    """新規セッションを生成して sessions テーブルに保存し session_id を返す"""
    session_id = secrets.token_urlsafe(64)
    now = datetime.now()
    session = Session(
        session_id=session_id,
        user_id=user_id,
        created_at=now,
        ip_address=ip_address,
        last_activity_at=now,
        delete_flg=0,
        deleted_at=None,
    )
    db.add(session)
    db.commit()
    return session_id


def invalidate_sessions(db: DBSession, user_id: int) -> None:
    """指定ユーザーの有効なセッションを全て論理削除する（パスワード変更時）"""
    now = datetime.now()
    sessions = (
        db.query(Session)
        .filter(Session.user_id == user_id, Session.delete_flg == 0)
        .all()
    )
    for s in sessions:
        s.delete_flg = 1
        s.deleted_at = now
    db.commit()


# --- セッション検証 Depends ---

def get_current_user(request: Request, db: DBSession = Depends(get_db)):
    """
    保護ルート用の依存性注入。
    セッションが有効なら User を返し、last_activity_at を更新する。
    無効・タイムアウトの場合は /login へリダイレクト。
    """
    session_id = request.cookies.get("session_id")
    if not session_id:
        return RedirectResponse(url="/login", status_code=302)

    session = (
        db.query(Session)
        .filter(Session.session_id == session_id, Session.delete_flg == 0)
        .first()
    )
    if not session:
        return RedirectResponse(url="/login", status_code=302)

    # 90 分タイムアウト判定
    if datetime.now() - session.last_activity_at > timedelta(minutes=SESSION_TIMEOUT_MINUTES):
        session.delete_flg = 1
        session.deleted_at = datetime.now()
        db.commit()
        return RedirectResponse(url="/login", status_code=302)

    # last_activity_at を更新
    session.last_activity_at = datetime.now()
    db.commit()

    user = db.query(User).filter(User.id == session.user_id, User.delete_flg == 0).first()
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    return user


def set_session_cookie(response, session_id: str) -> None:
    """レスポンスにセッション Cookie をセットする"""
    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        secure=SECURE_COOKIE,
        samesite="strict",
    )


def clear_session_cookie(response) -> None:
    """セッション Cookie を無効化する"""
    response.set_cookie(
        key="session_id",
        value="",
        max_age=0,
        httponly=True,
        secure=SECURE_COOKIE,
        samesite="strict",
    )
