# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# CO2排出量算出

## プロジェクト概要
Claude Codeのマルチエージェント機能を学習する実習プロジェクト

## 技術スタック
- Python 3.14.5
- パッケージ管理: uv（pipは使用しない）
- テスト: pytest
- フレームワーク: FastAPI
- DB: SQLite / SQLAlchemy / alembic（マスターデータ管理）

## 開発ルール

### ❌ 絶対禁止
- `pip install` は絶対に使わない（必ず `uv add` を使う）
- ファイルの全量読み込み禁止（必ず offset/limit を指定する）
- 調査・実装前に CLAUDE.md のアーキテクチャ概要を参照せずに着手することを禁止

### 実行コマンド
- パッケージ追加: `uv add`
- スクリプト実行: `uv run python`
- テスト実行: `uv run pytest`

### その他
- コメントとドキュメントは日本語で記述する
- ドキュメントは常に最新のコードに準拠させる（コード変更時は同時に更新）
- 該当するサブエージェントが存在する場合は、そのサブエージェントにタスクを委任する

## エージェント実行ログ ⚠️ タスク完了条件
コード変更またはテスト実行を伴う場合、**`logs/agent_execution.md` への記録が完了するまでタスクは終了していない**。

### 記録対象
- メインエージェントによる直接実装・修正
- `test-specialist`（テスト実行）
- `documenter`（ドキュメント作成）
- ※ `reviewer`（調査・読み取りのみ）は対象外

### 記録タイミング
- 開始時間：タスク着手時に即記録
- 終了時間：全作業完了後に記録

## テストルール
- ❌ メインエージェントが直接テストを実行することを禁止する
- ✅ テストの実行・結果確認は **test-specialist サブエージェント** にのみ委託すること
- 実行範囲は **変更に関連するテストのみ**（例: `src/app.py` や `src/route_distance.py` を変更した場合は `tests/test_api.py` のみ実行）
- 無関係なモジュールのテスト（例: CO2算出変更時の `test_loading_simulator.py`）は実行不要
- 既存テストで NG が出ている場合は、新機能のテスト追加と同時に修正し、全件 OK になるまでテストを繰り返すこと
- テストコードは常に最新のコードに対応させること（UI変更・API追加のたびに対応テストを追加）
- テストファイルは機能単位で分割すること（共通フィクスチャは `tests/conftest.py` の1ファイルでOK）
- コードを更新・修正した場合は、影響のある個所のテストを最新コードに合わせて追加・修正した上でテストを実施すること
- UIテスト実行手順（順番厳守）:
  1. サーバー起動: `uv run uvicorn src.app:app --port 8000`
  2. 別ターミナルでテスト実行: `uv run python tests/test_ui.py`

## UI実装ルール
- エラー時の赤枠表示など共通UI仕様は **`docs/ui-spec.md`** を参照すること
- 新しい入力フォームを追加した場合は `docs/ui-spec.md` のチェックリストに従って実装すること

## DBセットアップ・運用コマンド

```
# 初回セットアップ（DBマイグレーション＋マスターデータ投入）
uv run alembic upgrade head
uv run python -m src.seed

# スキーマ変更時（ORMモデル変更後に実行）
uv run alembic revision --autogenerate -m "変更内容"
uv run alembic upgrade head
```

- DBファイル: `co2.db`（SQLite）
- 接続先は環境変数 `DATABASE_URL` で切替可能（未設定時は `co2.db` を使用）

## 環境変数

| 変数名 | デフォルト値 | 説明 |
|---|---|---|
| `DATABASE_URL` | `co2.db` | SQLite DB ファイルパス（またはDB接続URL） |
| `SECURE_COOKIE` | `true` | セッションCookieのSecure属性。本番環境ではデフォルトで有効。開発環境でHTTPを使う場合は `false` を明示設定すること |
| `SMTP_HOST` | `smtp.gmail.com` | メール送信SMTPサーバーホスト |
| `SMTP_PORT` | `587` | SMTPポート番号 |
| `SMTP_USER` | （必須）| Gmail アカウント（例: `yourname@gmail.com`） |
| `SMTP_PASSWORD` | （必須）| Gmail アプリパスワード |
| `MAIL_FROM` | `SMTP_USER` と同値 | 送信元メールアドレス |

## ディレクトリ構成
- src/ : メインのソースコード
- tests/ : テストコード
- docs/ : ドキュメント（`ui-spec.md` にUI共通仕様を記載）
- alembic/ : DBマイグレーション管理

## アーキテクチャ概要

### データフロー
```
DB (SQLite)
  ↓ alembic でスキーマ管理、src/seed.py でマスターデータ投入
src/db_models.py   … SQLAlchemy ORM テーブル定義
  ↓
src/db_store.py    … DB→dict への変換・lru_cache によるキャッシュ
  ↓
src/models.py      … Pydantic モデル定義 + マスターデータ定数（起動時に DB からロード）
  ↓
src/calculator.py / src/last_mile.py / src/loading_simulator.py 等  … 計算ロジック
  ↓
src/app.py         … FastAPI エンドポイント（テンプレートは templates/index.html）
```

### マスターデータの持ち方
`src/models.py` のモジュールトップレベルで `CO2_EMISSION_FACTORS`、`HUBS` などの定数を定義し、起動時に `db_store.py` 経由で DB からロードする。計算ロジックはこれら定数を直接参照する（リクエストごとに DB アクセスしない）。

### 主要テーブル（src/db_models.py）
| テーブル | 用途 |
|---|---|
| `hubs` | 港湾・空港マスタ（`hub_type`: port/airport） |
| `hub_distances` | ハブ間距離（海路・陸路） |
| `vehicle_specs` / `vehicle_fuel_specs` | 車両・燃料マスタ |
| `co2_emission_factors` | CO2排出係数 |
| `road_type_corrections` | 道路種別補正係数 |
| `modal_shift_specs` | モーダルシフト排出原単位 |
| `last_mile_vehicle_specs` / `last_mile_eval_thresholds` | ラストワンマイル専用マスタ |
| `users` | ユーザーマスタ（`email` 列でパスワードリセット用メール送信先を管理） |
| `password_reset_tokens` | パスワードリセット用トークン（有効期限30分・使い捨て） |

### 計算機能一覧（APIエンドポイントと対応モジュール）
| エンドポイント | モジュール | 内容 |
|---|---|---|
| `POST /calculate` | calculator.py | 燃費法によるCO2算出（区間合計） |
| `POST /calculate-multi` | calculator.py | 複数ルート一括算出 |
| `POST /calculate-intermodal` | calculator.py | 複合一貫輸送（港湾/空港経由）算出 |
| `POST /calculate-lastmile` | last_mile.py | ラストワンマイル配送CO2算出 |
| `POST /simulate-loading-rate` | loading_simulator.py | 積載率シミュレーション |
| `POST /optimize-delivery` | loading_simulator.py | 配送最適化（台数削減提案） |
| `POST /import-csv` | csv_importer.py | CSVバッチインポート |
| `POST /export-excel` | app.py | 計算結果をExcel出力 |
| `POST /suggest-route-optimization` | app.py | ルート最適化提案（巡回セールスマン） |
| `POST /compare-traffic-routes` | app.py | 渋滞回避ルート比較 |
| `POST /calculate-annual-target` | app.py | 年間CO2削減目標算出 |
| `POST /resolve-distances` | app.py | 区間距離の一括解決 |
| `GET /default-efficiency/{vehicle_type}` | app.py | 車両種別デフォルト燃費取得 |
| `GET /lastmile-default-efficiency/{vehicle_type}` | app.py | ラストワンマイル車両デフォルト効率取得 |
| `GET /hubs` | db_store.py | 港湾マスタ一覧（lat降順） |
| `GET /airports` | db_store.py | 空港マスタ一覧 |

## 既知の制約・設計上の決定事項（再指摘不要）
- **モーダルシフト比較は鉄道のみ対応**（内航海運は未実装）。意図的な設計制限のため再指摘不要。
