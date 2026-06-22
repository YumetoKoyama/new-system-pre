"""FastAPI アプリケーション：認証画面（ログイン / パスワードリセット / ログアウト / メニュー）"""
import os
import secrets

from dotenv import load_dotenv
load_dotenv()
from datetime import datetime, timedelta
from typing import Union

from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session as DBSession

from src.auth import (
    clear_session_cookie,
    create_session,
    get_current_user,
    get_db,
    hash_password,
    invalidate_sessions,
    set_session_cookie,
    verify_password,
)
from src.db_models import PasswordResetToken, Session, User
from src.mailer import send_password_reset_email

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# キャッシュ制御ヘッダー（認証済みページに付与）
NO_CACHE_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate, private",
    "Pragma": "no-cache",
    "Expires": "0",
}

# アカウントロック設定
LOCK_FAIL_COUNT = 3
LOCK_FAIL_WINDOW_MINUTES = 5
LOCK_DURATION_FIRST_MINUTES = 15
LOCK_DURATION_REPEAT_MINUTES = 30

# パスワード有効期間（日）
PASSWORD_EXPIRY_DAYS = 180


# --- ユーティリティ ---

def _is_locked(user: User) -> bool:
    """ロック中かつ解除時間未到達かどうか判定する"""
    if user.locked_at is None:
        return False
    unlock_minutes = (
        LOCK_DURATION_FIRST_MINUTES if user.lock_count == 1 else LOCK_DURATION_REPEAT_MINUTES
    )
    return datetime.now() < user.locked_at + timedelta(minutes=unlock_minutes)


def _is_password_expired(user: User) -> bool:
    return (datetime.now() - user.password_changed_at).days > PASSWORD_EXPIRY_DAYS


# --- ページルート ---

@app.get("/", response_class=RedirectResponse)
async def root():
    return RedirectResponse(url="/login", status_code=302)


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html")


@app.get("/forgot-password", response_class=HTMLResponse)
async def forgot_password_page(request: Request):
    return templates.TemplateResponse(request, "forgot_password.html")


@app.get("/password-reset", response_class=HTMLResponse)
async def password_reset_page(request: Request):
    return templates.TemplateResponse(request, "password_reset.html")


@app.get("/menu", response_class=HTMLResponse)
async def menu_page(
    request: Request,
    current_user: Union[User, RedirectResponse] = Depends(get_current_user),
):
    if isinstance(current_user, RedirectResponse):
        return current_user
    response = templates.TemplateResponse(
        request,
        "menu.html",
        {
            "login_id": current_user.login_id,
            "role": current_user.role,
        },
    )
    for k, v in NO_CACHE_HEADERS.items():
        response.headers[k] = v
    return response


@app.get("/change-password", response_class=HTMLResponse)
async def change_password_page(
    request: Request,
    current_user: Union[User, RedirectResponse] = Depends(get_current_user),
):
    if isinstance(current_user, RedirectResponse):
        return current_user
    response = templates.TemplateResponse(
        request,
        "change_password.html",
        {"login_id": current_user.login_id},
    )
    for k, v in NO_CACHE_HEADERS.items():
        response.headers[k] = v
    return response


# --- API ---

@app.post("/api/auth/login")
async def login(request: Request, db: DBSession = Depends(get_db)):
    body = await request.json()
    login_id = body.get("loginId", "")
    password = body.get("password", "")

    user = db.query(User).filter(User.login_id == login_id, User.delete_flg == 0).first()

    # ユーザーが存在しない場合も同じエラーを返す（情報漏洩防止）
    if not user:
        return JSONResponse(
            status_code=401,
            content={"code": "AUTH_FAILED", "message": "IDまたはパスワードが違います"},
        )

    # ロック状態チェック（自動解除判定含む）
    if user.locked_at is not None:
        if _is_locked(user):
            return JSONResponse(
                status_code=423,
                content={"code": "ACCOUNT_LOCKED", "message": "そのアカウントはロックされています。"},
            )
        # 解除時間到達済み → 正常フローへ進む（locked_at リセットは成功時）

    # パスワード照合
    if not verify_password(password, user.password):
        # 失敗カウント処理
        now = datetime.now()
        if (
            user.failed_login_at is None
            or (now - user.failed_login_at) > timedelta(minutes=LOCK_FAIL_WINDOW_MINUTES)
        ):
            # 5 分ウィンドウ外 → カウントをリセットして新しいウィンドウ開始
            user.failed_login_at = now
            user.failed_login_count = 1
        else:
            user.failed_login_count += 1

        # ロック判定
        if user.failed_login_count >= LOCK_FAIL_COUNT:
            user.locked_at = now
            user.lock_count += 1

        db.commit()
        return JSONResponse(
            status_code=401,
            content={"code": "AUTH_FAILED", "message": "IDまたはパスワードが違います"},
        )

    # 照合成功
    now = datetime.now()
    user.failed_login_count = 0
    user.failed_login_at = None
    if user.locked_at is not None:
        user.locked_at = None  # ロック解除後の初回成功時にリセット
    user.last_login_at = now
    db.commit()  # ユーザー情報を先にコミットしてからセッション生成

    # セッション生成
    session_id = create_session(db, user.id, request.client.host if request.client else None)

    # パスワード有効期限チェック
    if _is_password_expired(user):
        response = JSONResponse(
            content={"redirect": "/password-reset", "reason": "PASSWORD_EXPIRED"}
        )
    else:
        response = JSONResponse(content={"redirect": "/menu"})

    set_session_cookie(response, session_id)
    return response


@app.post("/api/auth/change-password")
async def change_password(request: Request, db: DBSession = Depends(get_db)):
    body = await request.json()
    login_id = body.get("loginId", "")
    current_password = body.get("currentPassword", "")
    new_password = body.get("newPassword", "")

    user = db.query(User).filter(User.login_id == login_id, User.delete_flg == 0).first()

    if not user:
        return JSONResponse(
            status_code=401,
            content={"code": "AUTH_FAILED", "message": "IDまたは現在のパスワードが違います"},
        )

    # ロック中チェック
    if user.locked_at is not None and _is_locked(user):
        return JSONResponse(
            status_code=423,
            content={
                "code": "ACCOUNT_LOCKED",
                "message": "アカウントがロックされているため変更できません",
            },
        )

    # 本人確認
    if not verify_password(current_password, user.password):
        return JSONResponse(
            status_code=401,
            content={"code": "AUTH_FAILED", "message": "IDまたは現在のパスワードが違います"},
        )

    # バリデーション
    errors = []
    if verify_password(new_password, user.password):
        errors.append("現在のパスワードと同じパスワードは使用できません")
    elif user.password_prev and verify_password(new_password, user.password_prev):
        errors.append("1つ前と同じパスワードは使用できません")
    if not _validate_password_policy(new_password):
        errors.append("パスワードポリシーを満たしていません（英数字混在・8〜16文字）")
    if errors:
        return JSONResponse(
            status_code=400,
            content={"code": "VALIDATION_ERROR", "errors": errors},
        )

    # パスワード更新
    now = datetime.now()
    user.password_prev = user.password
    user.password = hash_password(new_password)
    user.password_changed_at = now
    user.password_change_count += 1
    # ロック解除後のパスワード変更成功時は locked_at をリセット
    user.failed_login_count = 0
    user.failed_login_at = None
    user.locked_at = None
    db.commit()  # ユーザー情報を先にコミットしてからセッション操作

    # 既存セッションを破棄して新セッション発行
    invalidate_sessions(db, user.id)
    session_id = create_session(db, user.id, request.client.host if request.client else None)

    response = JSONResponse(content={"message": "パスワードを変更しました"})
    set_session_cookie(response, session_id)
    return response


@app.post("/api/auth/forgot-password")
async def forgot_password(request: Request, db: DBSession = Depends(get_db)):
    body = await request.json()
    login_id = body.get("loginId", "")
    email = body.get("email", "")

    user = (
        db.query(User)
        .filter(User.login_id == login_id, User.delete_flg == 0)
        .first()
    )

    # ユーザーが存在しない・メール不一致でも同じ200を返す（情報漏洩防止）
    if not user or not user.email or user.email.lower() != email.lower():
        return JSONResponse(status_code=200, content={"message": "sent"})

    # 既存の未使用トークンを無効化
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_flg == 0,
    ).update({"used_flg": 1})

    # 新トークン生成（有効期限30分）
    token = secrets.token_urlsafe(32)
    prt = PasswordResetToken(
        user_id=user.id,
        token=token,
        expires_at=datetime.now() + timedelta(minutes=30),
        used_flg=0,
    )
    db.add(prt)
    db.commit()

    # リセットURL生成とメール送信
    base_url = str(request.base_url).rstrip("/")
    reset_url = f"{base_url}/password-reset?token={token}"
    try:
        send_password_reset_email(user.email, reset_url)
    except Exception:
        # メール送信失敗時もユーザーには同じレスポンスを返す
        pass

    return JSONResponse(status_code=200, content={"message": "sent"})


@app.post("/api/auth/reset-password-by-token")
async def reset_password_by_token(request: Request, db: DBSession = Depends(get_db)):
    body = await request.json()
    token = body.get("token", "")
    new_password = body.get("newPassword", "")

    prt = (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.token == token,
            PasswordResetToken.used_flg == 0,
        )
        .first()
    )

    if not prt or datetime.now() > prt.expires_at:
        return JSONResponse(
            status_code=400,
            content={"code": "INVALID_TOKEN", "message": "URLが無効または期限切れです"},
        )

    user = db.query(User).filter(User.id == prt.user_id, User.delete_flg == 0).first()
    if not user:
        return JSONResponse(
            status_code=400,
            content={"code": "INVALID_TOKEN", "message": "URLが無効または期限切れです"},
        )

    # バリデーション
    errors = []
    if user.password_prev and verify_password(new_password, user.password_prev):
        errors.append("1つ前と同じパスワードは使用できません")
    if not _validate_password_policy(new_password):
        errors.append("パスワードポリシーを満たしていません（英数字混在・8〜16文字）")
    if errors:
        return JSONResponse(
            status_code=400,
            content={"code": "VALIDATION_ERROR", "errors": errors},
        )

    # パスワード更新
    now = datetime.now()
    user.password_prev = user.password
    user.password = hash_password(new_password)
    user.password_changed_at = now
    user.password_change_count += 1
    user.failed_login_count = 0
    user.failed_login_at = None
    user.locked_at = None

    # トークンを使用済みにする
    prt.used_flg = 1
    db.commit()

    # 既存セッションを破棄して新セッション発行
    invalidate_sessions(db, user.id)
    session_id = create_session(db, user.id, request.client.host if request.client else None)

    response = JSONResponse(content={"message": "パスワードを変更しました"})
    set_session_cookie(response, session_id)
    return response


@app.post("/api/auth/logout")
async def logout(request: Request, db: DBSession = Depends(get_db)):
    session_id = request.cookies.get("session_id")

    if session_id:
        session = (
            db.query(Session)
            .filter(Session.session_id == session_id, Session.delete_flg == 0)
            .first()
        )
        if session:
            session.delete_flg = 1
            session.deleted_at = datetime.now()
            db.commit()

    response = RedirectResponse(url="/login", status_code=303)
    clear_session_cookie(response)
    for k, v in NO_CACHE_HEADERS.items():
        response.headers[k] = v
    return response


# --- パスワードポリシー検証 ---

def _validate_password_policy(password: str) -> bool:
    """英数字混在・8〜16 文字のポリシーチェック"""
    if len(password) < 8 or len(password) > 16:
        return False
    has_alpha = any(c.isalpha() and c.isascii() for c in password)
    has_digit = any(c.isdigit() for c in password)
    return has_alpha and has_digit
