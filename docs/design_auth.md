# 認証画面 詳細設計書

バージョン：4.0（現行実装準拠）
最終更新：2026-06-22

---

## 目次

1. [ログイン画面](#1-ログイン画面)
2. [パスワードリセット画面（期限切れ時）](#2-パスワードリセット画面期限切れ時)
3. [ログアウト](#3-ログアウト)
4. [メニュー画面](#4-メニュー画面)
5. [アカウントロック仕様](#5-アカウントロック仕様)
6. [パスワード変更画面](#6-パスワード変更画面)
7. [パスワードお忘れ画面](#7-パスワードお忘れ画面)
8. [DB設計](#8-db設計)
9. [技術スタック・セキュリティ](#9-技術スタックセキュリティ)

---

## 1. ログイン画面

### 1.1 画面概要

| 項目 | 内容 |
|---|---|
| URL | `GET /login` |
| テンプレート | `templates/login.html` |
| セッション認証 | 不要 |
| キャッシュ制御 | なし（ログイン画面自体はキャッシュ許可） |

### 1.2 入力フォーム

| フィールド | 型 | autocomplete | 説明 |
|---|---|---|---|
| ログインID | text | `username` | ユーザーのログインID |
| パスワード | password | `current-password` | 表示/非表示トグルボタン（SVGアイコン）付き |

フォーム送信は `POST /api/auth/login` へ JSON で行う。

### 1.3 API仕様：`POST /api/auth/login`

**リクエスト**

| フィールド | 型 | 必須 | 説明 |
|---|---|---|---|
| `loginId` | string | 必須 | ログインID |
| `password` | string | 必須 | パスワード |

**レスポンス（成功）**

| ステータス | フィールド | 内容 |
|---|---|---|
| 200 | `redirect` | 遷移先URL（通常は `/menu`） |
| 200 | `redirect`, `reason` | `"PASSWORD_EXPIRED"` の場合は `/password-reset` へ誘導 |

成功時は `session_id` Cookie がセットされる。

**レスポンス（エラー）**

| ステータス | code | message |
|---|---|---|
| 401 | `AUTH_FAILED` | `"IDまたはパスワードが違います"` |
| 423 | `ACCOUNT_LOCKED` | `"そのアカウントはロックされています。"` |

### 1.4 ログインフロー

```mermaid
flowchart TD
    A[ログインID・PW入力] --> B{ユーザー存在?}
    B -- No --> E[401 AUTH_FAILED]
    B -- Yes --> C{ロック中?}
    C -- Yes --> F[423 ACCOUNT_LOCKED]
    C -- No --> D{PW照合}
    D -- 不一致 --> G[失敗カウント増加]
    G --> H{3回失敗?}
    H -- Yes --> I[ロック設定 → 401]
    H -- No --> E
    D -- 一致 --> J[成功カウントリセット・last_login_at更新]
    J --> K{PW有効期限切れ?}
    K -- Yes --> L[リダイレクト /password-reset]
    K -- No --> M[リダイレクト /menu]
```

### 1.5 パスワード有効期限

- 有効期間：`password_changed_at` から **180日**
- 期限切れの場合、ログイン成功後に `/password-reset` へリダイレクトされる（セッションは発行済み）

---

## 2. パスワードリセット画面（期限切れ時）

### 2.1 画面概要

| 項目 | 内容 |
|---|---|
| URL | `GET /password-reset` |
| テンプレート | `templates/password_reset.html` |
| セッション認証 | 不要（tokenパラメータで認証） |

この画面は以下の2つの用途を兼ねる。
1. パスワード有効期限切れ時（ログイン後にリダイレクト）
2. パスワードお忘れメールのリセットリンク（`?token=...`付きURL）

### 2.2 入力フォーム

| フィールド | 型 | 説明 |
|---|---|---|
| 新しいパスワード | password | 強度インジケーター・表示/非表示トグル付き |
| 新しいパスワード（確認） | password | 一致チェックあり |

### 2.3 パスワード強度インジケーター仕様

| 強度レベル | 条件 | 表示色 |
|---|---|---|
| 弱い | 8文字未満 or 英字のみ or 数字のみ | 赤 |
| 普通 | 英数字混在・8〜12文字 | 黄 |
| 強い | 英数字混在・13文字以上 | 緑 |

### 2.4 API仕様：`POST /api/auth/reset-password-by-token`

**リクエスト**

| フィールド | 型 | 必須 | 説明 |
|---|---|---|---|
| `token` | string | 必須 | URLから取得したリセットトークン |
| `newPassword` | string | 必須 | 新しいパスワード |

**レスポンス（成功）**

| ステータス | フィールド | 内容 |
|---|---|---|
| 200 | `message` | `"パスワードを変更しました"` |

成功時は新しい `session_id` Cookie がセットされ、旧セッションはすべて無効化される。

**レスポンス（エラー）**

| ステータス | code | フィールド | 内容 |
|---|---|---|---|
| 400 | `INVALID_TOKEN` | `message` | `"URLが無効または期限切れです"` |
| 400 | `VALIDATION_ERROR` | `errors`（配列） | バリデーションエラー詳細 |

**バリデーションルール**

| 順序 | チェック内容 | エラーメッセージ |
|---|---|---|
| 1 | トークン無効・期限切れ（used_flg=1 or expires_at超過） | `"URLが無効または期限切れです"` |
| 2 | 新PW = 1つ前のPW | `"1つ前と同じパスワードは使用できません"` |
| 3 | パスワードポリシー違反（英数字混在・8〜16文字） | `"パスワードポリシーを満たしていません（英数字混在・8〜16文字）"` |

---

## 3. ログアウト

### 3.1 API仕様：`POST /api/auth/logout`

| 項目 | 内容 |
|---|---|
| セッション認証 | 不要（Cookieを直接参照） |
| 処理 | 現在のセッションを論理削除（`delete_flg=1`, `deleted_at`を記録） |
| レスポンス | `303 Redirect → /login` |
| Cookie | `session_id` を削除（Max-Age=0） |
| キャッシュ制御ヘッダー | `Cache-Control: no-store`, `Pragma: no-cache`, `Expires: 0` |

ログアウト後はブラウザの戻るボタンでメニューへ戻れないようにキャッシュ制御ヘッダーを付与する。

---

## 4. メニュー画面

### 4.1 画面概要

| 項目 | 内容 |
|---|---|
| URL | `GET /menu` |
| テンプレート | `templates/menu.html` |
| セッション認証 | 必須（未認証の場合 `/login` へリダイレクト） |
| キャッシュ制御 | `no-store, no-cache, must-revalidate, private` ほか |

### 4.2 セッションタイムアウト

- セッション有効期間：最終アクティビティから **90分**
- タイムアウト後のアクセスは `/login` へリダイレクト

### 4.3 テンプレート変数

| 変数名 | 内容 |
|---|---|
| `login_id` | ログイン中のユーザーID |
| `role` | ユーザーロール（`admin` / `user` 等） |

### 4.4 ヘッダー内ボタン

- 歯車（設定）アイコン：`/change-password` へ遷移
- ログアウトボタン：`POST /api/auth/logout` を呼び出す

---

## 5. アカウントロック仕様

### 5.1 ロック発動条件

| 設定値 | 内容 |
|---|---|
| `LOCK_FAIL_COUNT` | 3回（同一5分ウィンドウ内の失敗でカウント） |
| `LOCK_FAIL_WINDOW_MINUTES` | 5分（この期間外の失敗はカウントをリセット） |

### 5.2 ロック解除時間

| ロック回数 | 解除までの時間 |
|---|---|
| 初回（`lock_count = 1`） | 15分 |
| 2回目以降 | 30分 |

### 5.3 自動解除フロー

解除時間を過ぎた後、ユーザーがログインに成功すると `locked_at` がリセットされる。ロック中の場合は `423 ACCOUNT_LOCKED` を返す。

### 5.4 usersテーブルのロック関連カラム

| カラム | 型 | 説明 |
|---|---|---|
| `failed_login_count` | INTEGER | 現在の失敗カウント |
| `failed_login_at` | DATETIME | 最初の失敗日時（ウィンドウ管理用） |
| `locked_at` | DATETIME | ロック発動日時（NULL = 非ロック） |
| `lock_count` | INTEGER | ロック累積回数 |

---

## 6. パスワード変更画面

### 6.1 画面概要

| 項目 | 内容 |
|---|---|
| URL | `GET /change-password` |
| テンプレート | `templates/change_password.html` |
| セッション認証 | 必須（未認証の場合 `/login` へリダイレクト） |
| キャッシュ制御 | `no-store, no-cache, must-revalidate, private` ほか |

ログイン済みユーザーが現在のパスワードを任意のタイミングで変更するための画面。

### 6.2 入力フォーム

| フィールド | 型 | 説明 |
|---|---|---|
| 現在のパスワード | password | SVGアイコンの表示/非表示トグルボタン付き（絵文字なし） |
| 新しいパスワード | password | 強度インジケーター・表示/非表示トグルボタン付き |
| 新しいパスワード（確認） | password | 表示/非表示トグルボタン付き |

### 6.3 フロントエンドバリデーション（送信前チェック）

- 現在のパスワード = 新しいパスワードの場合、送信を中止してエラー表示

### 6.4 エラー表示仕様

- `data.errors`（配列）が存在する場合：配列の全要素を連結して表示
- `data.errors` が存在しない場合：`data.message` を表示

### 6.5 API仕様：`POST /api/auth/change-password`

**リクエスト**

| フィールド | 型 | 必須 | 説明 |
|---|---|---|---|
| `loginId` | string | 必須 | ログインID（画面上は非表示で保持） |
| `currentPassword` | string | 必須 | 現在のパスワード |
| `newPassword` | string | 必須 | 新しいパスワード |

**レスポンス（成功）**

| ステータス | フィールド | 内容 |
|---|---|---|
| 200 | `message` | `"パスワードを変更しました"` |

成功時は旧セッションを全て無効化し、新しい `session_id` Cookie をセットする。  
また `locked_at`・`failed_login_count`・`failed_login_at` もリセットされる。

**レスポンス（エラー）**

| ステータス | code | フィールド | 内容 |
|---|---|---|---|
| 401 | `AUTH_FAILED` | `message` | `"IDまたは現在のパスワードが違います"` |
| 423 | `ACCOUNT_LOCKED` | `message` | `"アカウントがロックされているため変更できません"` |
| 400 | `VALIDATION_ERROR` | `errors`（配列） | バリデーションエラー詳細 |

**バリデーションルール**

| 順序 | チェック内容 | エラーメッセージ |
|---|---|---|
| 1 | ユーザー不在 | `"IDまたは現在のパスワードが違います"` |
| 2 | アカウントロック中 | `"アカウントがロックされているため変更できません"` |
| 3 | 現在PW不一致 | `"IDまたは現在のパスワードが違います"` |
| 4 | 新PW = 現在PW | `"現在のパスワードと同じパスワードは使用できません"` |
| 5 | 新PW = 1つ前のPW | `"1つ前と同じパスワードは使用できません"` |
| 6 | パスワードポリシー違反 | `"パスワードポリシーを満たしていません（英数字混在・8〜16文字）"` |

> 4〜6 のエラーは `errors` 配列として返す（複数エラーが同時に発生する可能性がある）。

---

## 7. パスワードお忘れ画面

### 7.1 画面概要

| 項目 | 内容 |
|---|---|
| URL | `GET /forgot-password` |
| テンプレート | `templates/forgot_password.html` |
| セッション認証 | 不要 |

ログインIDとメールアドレスを入力してリセット用URLをメール送信する。

### 7.2 入力フォーム

| フィールド | 型 | 説明 |
|---|---|---|
| ログインID | text | アカウントのログインID |
| メールアドレス | email | users.email に登録済みのアドレス |

### 7.3 API仕様：`POST /api/auth/forgot-password`

**リクエスト**

| フィールド | 型 | 必須 | 説明 |
|---|---|---|---|
| `loginId` | string | 必須 | ログインID |
| `email` | string | 必須 | メールアドレス |

**レスポンス**

| ステータス | フィールド | 内容 |
|---|---|---|
| 200 | `message` | `"sent"` |

> ユーザーが存在しない・メール不一致の場合も同じ 200 を返す（情報漏洩防止）。

**処理フロー**

1. ログインIDでユーザーを検索し、メールアドレスを照合する
2. 照合が成功した場合、既存の未使用トークンを無効化（`used_flg=1` に更新）する
3. 新しいリセットトークンを生成し `password_reset_tokens` テーブルに保存する（有効期限30分）
4. リセットURL（`/password-reset?token=...`）をメール送信する
5. メール送信失敗時もユーザーには同じ 200 レスポンスを返す

### 7.4 リセットURLの有効条件

| 条件 | 内容 |
|---|---|
| 有効期限 | 発行から30分以内（`expires_at` で管理） |
| 使い捨て | 使用後は `used_flg=1` に更新され再利用不可 |
| 新トークン発行時 | 同一ユーザーの旧トークンは即時無効化 |

---

## 8. DB設計

### 8.1 usersテーブル

| カラム名 | 型 | 制約 | 説明 |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `login_id` | VARCHAR(100) | UNIQUE, NOT NULL | ログインID |
| `password` | VARCHAR(100) | NOT NULL | パスワード（**現時点は平文保存**。将来ハッシュ化予定） |
| `password_prev` | VARCHAR(100) | NULL | 1つ前のパスワード（使い回しチェック用） |
| `password_changed_at` | DATETIME | NOT NULL | パスワード最終変更日時 |
| `password_change_count` | INTEGER | NOT NULL, DEFAULT 0 | 変更累積回数 |
| `failed_login_count` | INTEGER | NOT NULL, DEFAULT 0 | 現在の連続失敗回数 |
| `failed_login_at` | DATETIME | NULL | 失敗ウィンドウ開始日時 |
| `locked_at` | DATETIME | NULL | ロック発動日時 |
| `lock_count` | INTEGER | NOT NULL, DEFAULT 0 | ロック累積回数 |
| `last_login_at` | DATETIME | NULL | 最終ログイン日時 |
| `email` | VARCHAR(254) | NULL | パスワードリセット用メール送信先 |
| `role` | VARCHAR(50) | NOT NULL | ロール（`admin` / `user` 等） |
| `delete_flg` | INTEGER | NOT NULL, DEFAULT 0 | 論理削除フラグ（1=削除済み） |
| `created_at` | DATETIME | NOT NULL | 作成日時 |
| `updated_at` | DATETIME | NOT NULL | 更新日時 |

インデックス：`ix_users_locked_at`（locked_at）、`ix_users_delete_flg`（delete_flg）

> **注意**：`password` 列は現時点で平文保存。将来的にはハッシュ化（bcrypt等）への移行を予定。

### 8.2 sessionsテーブル

| カラム名 | 型 | 制約 | 説明 |
|---|---|---|---|
| `session_id` | VARCHAR(128) | PK | セッションID（urlsafe random 64bytes） |
| `user_id` | INTEGER | FK(users.id), NOT NULL | |
| `created_at` | DATETIME | NOT NULL | セッション生成日時 |
| `ip_address` | VARCHAR(45) | NULL | 接続元IPアドレス |
| `last_activity_at` | DATETIME | NOT NULL | 最終アクティビティ日時 |
| `delete_flg` | INTEGER | NOT NULL, DEFAULT 0 | 論理削除フラグ（1=ログアウト済み） |
| `deleted_at` | DATETIME | NULL | ログアウト・無効化日時 |

インデックス：`ix_sessions_user_id`、`ix_sessions_delete_flg`、`ix_sessions_deleted_at`、`ix_sessions_last_activity_at`

### 8.3 password_reset_tokensテーブル

| カラム名 | 型 | 制約 | 説明 |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `user_id` | INTEGER | FK(users.id), NOT NULL | |
| `token` | VARCHAR(128) | UNIQUE, NOT NULL | URLsafeトークン（secrets.token_urlsafe(32)） |
| `expires_at` | DATETIME | NOT NULL | 有効期限（発行から30分） |
| `used_flg` | INTEGER | NOT NULL, DEFAULT 0 | 使用済みフラグ（1=無効） |
| `created_at` | DATETIME | NOT NULL | 発行日時 |

インデックス：`ix_prt_token`（token）、`ix_prt_user_id`（user_id）

### 8.4 URLルーティング一覧

| URL | メソッド | セッション認証 | 説明 |
|---|---|---|---|
| `GET /` | GET | 不要 | `/login` へリダイレクト |
| `GET /login` | GET | 不要 | ログイン画面 |
| `GET /forgot-password` | GET | 不要 | パスワードお忘れ画面 |
| `GET /password-reset` | GET | 不要 | パスワードリセット画面（トークン検証はJS） |
| `GET /menu` | GET | 必須 | メニュー画面 |
| `GET /change-password` | GET | 必須 | パスワード変更画面 |
| `POST /api/auth/login` | POST | 不要 | ログイン |
| `POST /api/auth/logout` | POST | 不要（Cookie参照） | ログアウト |
| `POST /api/auth/change-password` | POST | 不要（loginId+PW） | パスワード変更 |
| `POST /api/auth/forgot-password` | POST | 不要 | リセットトークン発行＋メール送信 |
| `POST /api/auth/reset-password-by-token` | POST | 不要（token） | トークン検証＋パスワード更新 |

---

## 9. 技術スタック・セキュリティ

### 9.1 技術スタック

| 項目 | 内容 |
|---|---|
| フレームワーク | FastAPI |
| DB | SQLite（SQLAlchemy ORM / alembic でスキーマ管理） |
| テンプレートエンジン | Jinja2 |
| セッション管理 | DBセッション（Cookieに `session_id` を保存） |
| メール送信 | `src/mailer.py`（SMTP経由、Gmail対応） |

### 9.2 セキュリティ仕様

| 項目 | 実装内容 |
|---|---|
| パスワード照合 | `secrets.compare_digest` を使用してタイミング攻撃対策 |
| セッションCookie | `HttpOnly: true`、`SameSite: lax`、`Secure`: 環境変数 `SECURE_COOKIE` で制御（デフォルト `true`） |
| キャッシュ制御 | 認証必須ページに `Cache-Control: no-store` 等を付与 |
| 情報漏洩防止 | ログインエラーはIDとPWのどちらが誤りかを区別しない。パスワードお忘れAPIも存在しないユーザーと同じレスポンスを返す |
| パスワードポリシー | 英数字混在・8〜16文字必須 |
| パスワード履歴 | 1つ前のパスワードへの変更を禁止 |
| アカウントロック | 5分以内に3回失敗でロック（初回15分・繰り返し30分） |
| セッション無効化 | パスワード変更時に既存セッションを全て論理削除し新セッションを発行 |

### 9.3 環境変数

| 変数名 | デフォルト値 | 説明 |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./auth.db` | SQLite DB ファイルパス |
| `SECURE_COOKIE` | `true` | セッションCookieのSecure属性。開発環境（HTTP）では `false` を設定 |
| `SMTP_HOST` | `smtp.gmail.com` | メール送信SMTPサーバー |
| `SMTP_PORT` | `587` | SMTPポート番号 |
| `SMTP_USER` | （必須） | Gmail アカウント |
| `SMTP_PASSWORD` | （必須） | Gmail アプリパスワード |
| `MAIL_FROM` | `SMTP_USER` と同値 | 送信元メールアドレス |
