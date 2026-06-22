"""テスト共通フィクスチャ：インメモリ DB・テストクライアント・ユーザーファクトリ"""
import os
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.db_models import Base, User
from src.auth import get_db
from src.app import app

# StaticPool で全接続が同一のインメモリ DB を共有する（テーブルが消えない）
engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, follow_redirects=False) as c:
        yield c
    app.dependency_overrides.clear()


def make_user(
    db,
    login_id="testuser",
    password="Pass1234",
    role="user",
    locked_at=None,
    lock_count=0,
    failed_login_count=0,
    failed_login_at=None,
    password_changed_at=None,
    password_prev=None,
    delete_flg=0,
    email=None,
):
    user = User(
        login_id=login_id,
        password=password,
        password_prev=password_prev,
        password_changed_at=password_changed_at or datetime.now(),
        password_change_count=0,
        failed_login_count=failed_login_count,
        failed_login_at=failed_login_at,
        locked_at=locked_at,
        lock_count=lock_count,
        last_login_at=None,
        email=email,
        role=role,
        delete_flg=delete_flg,
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
