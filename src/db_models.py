"""SQLAlchemy ORM モデル定義（users・sessions・password_reset_tokens テーブル）"""
import os
from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, relationship, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./auth.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    login_id = Column(String(100), unique=True, nullable=False)
    password = Column(String(100), nullable=False)
    password_prev = Column(String(100), nullable=True)
    password_changed_at = Column(DateTime, nullable=False)
    password_change_count = Column(Integer, nullable=False, default=0)
    failed_login_count = Column(Integer, nullable=False, default=0)
    failed_login_at = Column(DateTime, nullable=True)
    locked_at = Column(DateTime, nullable=True)
    lock_count = Column(Integer, nullable=False, default=0)
    last_login_at = Column(DateTime, nullable=True)
    email = Column(String(254), nullable=True)
    role = Column(String(50), nullable=False)
    delete_flg = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)

    sessions = relationship("Session", back_populates="user")
    password_reset_tokens = relationship("PasswordResetToken", back_populates="user")

    __table_args__ = (
        Index("ix_users_locked_at", "locked_at"),
        Index("ix_users_delete_flg", "delete_flg"),
    )


class Session(Base):
    __tablename__ = "sessions"

    session_id = Column(String(128), primary_key=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    ip_address = Column(String(45), nullable=True)
    last_activity_at = Column(DateTime, nullable=False, default=datetime.now)
    delete_flg = Column(Integer, nullable=False, default=0)
    deleted_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="sessions")

    __table_args__ = (
        Index("ix_sessions_user_id", "user_id"),
        Index("ix_sessions_delete_flg", "delete_flg"),
        Index("ix_sessions_deleted_at", "deleted_at"),
        Index("ix_sessions_last_activity_at", "last_activity_at"),
    )


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token = Column(String(128), unique=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used_flg = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    user = relationship("User", back_populates="password_reset_tokens")

    __table_args__ = (
        Index("ix_prt_token", "token"),
        Index("ix_prt_user_id", "user_id"),
    )
