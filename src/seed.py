"""初期ユーザーデータ投入スクリプト"""
from datetime import datetime, timedelta

from src.db_models import SessionLocal, User

NOW = datetime.now()
EXPIRED_AT = NOW - timedelta(days=181)  # パスワード期限切れ（180日超過）

USERS = [
    # --- admin ユーザー ---
    {
        "login_id": "admin1",
        "password": "Admin1pass",
        "role": "admin",
        "password_changed_at": NOW,
    },
    {
        "login_id": "admin2",
        "password": "Admin2pass",
        "role": "admin",
        "password_changed_at": EXPIRED_AT,  # パスワード期限切れ
    },
    # --- 一般ユーザー ---
    {
        "login_id": "user01",
        "password": "User01pass",
        "role": "user",
        "password_changed_at": NOW,
    },
    {
        "login_id": "user02",
        "password": "User02pass",
        "role": "user",
        "password_changed_at": NOW,
    },
    {
        "login_id": "user03",
        "password": "User03pass",
        "role": "user",
        "password_changed_at": NOW,
    },
    {
        "login_id": "user04",
        "password": "User04pass",
        "role": "user",
        "password_changed_at": NOW,
    },
    {
        "login_id": "user05",
        "password": "User05pass",
        "role": "user",
        "password_changed_at": NOW,
    },
    {
        "login_id": "user06",
        "password": "User06pass",
        "role": "user",
        "password_changed_at": NOW,
    },
    {
        "login_id": "user07",
        "password": "User07pass",
        "role": "user",
        "password_changed_at": NOW,
    },
    {
        "login_id": "user08",
        "password": "User08pass",
        "role": "user",
        "password_changed_at": NOW,
    },
    {
        "login_id": "user09",
        "password": "User09pass",
        "role": "user",
        "password_changed_at": NOW,
    },
    {
        "login_id": "user10",
        "password": "User10pass",
        "role": "user",
        "password_changed_at": EXPIRED_AT,  # パスワード期限切れ
    },
]


def run():
    db = SessionLocal()
    try:
        inserted = 0
        for data in USERS:
            exists = db.query(User).filter(User.login_id == data["login_id"]).first()
            if exists:
                print(f"  スキップ（既存）: {data['login_id']}")
                continue
            user = User(
                login_id=data["login_id"],
                password=data["password"],
                password_prev=None,
                password_changed_at=data["password_changed_at"],
                password_change_count=0,
                failed_login_count=0,
                failed_login_at=None,
                locked_at=None,
                lock_count=0,
                last_login_at=None,
                role=data["role"],
                delete_flg=0,
                created_at=NOW,
                updated_at=NOW,
            )
            db.add(user)
            inserted += 1
            print(f"  追加: {data['login_id']} ({data['role']})"
                  + (" ※PW期限切れ" if data["password_changed_at"] == EXPIRED_AT else ""))
        db.commit()
        print(f"\n投入完了: {inserted} 件追加")
    finally:
        db.close()


if __name__ == "__main__":
    run()
