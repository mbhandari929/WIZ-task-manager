# 株式会社WIZ 社内タスク管理システム

Flask、SQLAlchemy、Jinja2 で構築した社内向けタスク管理システムです。認証、タスク管理、コメント、ユーザー権限管理をコンポーネント単位で分離しています。

## 主な機能

- 初回 Admin 登録、Admin による社員アカウント作成
- ログイン、ログアウト、セッション認証、パスワード変更
- アカウント有効化／無効化、Admin パスワード再設定
- ログイン失敗回数による一時ロック
- パスワードのハッシュ化
- タスクの作成、詳細表示、編集、削除
- 登録ユーザーから担当者を選択
- 検索、優先度・ステータスによる絞り込み
- サマリー、カンバン、カレンダー、期限表示
- タスクごとのコメント投稿・削除
- Member／Admin の権限制御
- Admin によるユーザーロール管理
- CSRF 対策、入力値検証、DB 制約
- Flask-Migrate によるマイグレーション
- pytest による自動テスト
- JST 表示、監査ログ、検証付き DB バックアップ
- Waitress による Windows 本番起動

## 権限

| ロール | 権限 |
|---|---|
| Member | すべてのタスクを閲覧・コメントできます。自分が作成したタスクだけ編集・削除できます。自分のコメントだけ削除できます。自分のパスワードを変更できます。 |
| Admin | すべてのタスクとコメントを管理できます。社員アカウントの作成、有効化／無効化、ロール変更、パスワード再設定、監査ログ確認ができます。 |

権限は画面表示だけでなく、各ルートのバックエンドでも確認します。権限がない操作には `403 Forbidden` を返します。

## 使用技術

- Python / Flask / Jinja2
- Flask-SQLAlchemy / SQLAlchemy / SQLite
- Flask-Migrate / Alembic
- Flask-WTF
- Werkzeug
- pytest
- Waitress
- HTML / CSS

## プロジェクト構成

```text
new-python-project/
├── app.py
├── extensions.py
├── commands/
├── migrations/
├── models/
├── routes/
├── services/
├── utils/
├── templates/
│   └── components/
├── static/
│   └── css/
└── tests/
```

処理を Model、Route、Service、Utility、Jinja Component、CSS Component に分割しています。

## セットアップ（PowerShell）

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

アプリケーション実行だけの場合は `requirements.txt` を使用できます。

## 環境変数

開発環境の例:

```powershell
$env:APP_ENV = "development"
$env:SECRET_KEY = "replace-with-a-long-random-secret"
$env:FLASK_DEBUG = "1"
$env:SESSION_COOKIE_SECURE = "0"
$env:APP_TIMEZONE = "Asia/Tokyo"
```

本番環境では必ず安全な `SECRET_KEY` を設定してください。`APP_ENV=production` で開発用キーを使用すると、アプリは起動しません。HTTPS 環境では `SESSION_COOKIE_SECURE=1` を設定します。

デフォルトの DB は `instance/tasks.db` です。別の DB を使う場合:

```powershell
$env:DATABASE_URL = "sqlite:///tasks.db"
```

## データベース準備

```powershell
python -m flask --app app db upgrade
python -m flask --app app db current
python -m flask --app app db check
```

マイグレーション前に DB をバックアップしてください。モデル変更時は次の順番で確認します。

```powershell
python -m flask --app app db migrate -m "Describe the change"
python -m flask --app app db upgrade
python -m flask --app app db check
```

## 最初の Admin と社員アカウント

開発環境では、ユーザーが0人の場合だけ `/auth/register` を利用できます。最初に登録したユーザーは自動的に Admin になります。その後の公開登録は拒否され、Admin が「ユーザー管理」画面から社員アカウントを作成します。

本番環境では公開の初期登録も無効です。最初の Admin は、パスワードをコマンドライン引数に残さない次の対話式コマンドで作成します。

```powershell
.\.venv\Scripts\python.exe -m flask --app app users create-admin
```

名前、メールアドレス、パスワードを順番に入力します。2人目以降は Admin がアプリの「ユーザー管理」画面から作成します。

既存 DB のユーザーを Admin に変更する場合だけ CLI を使用します。

```powershell
python -m flask --app app users set-role `
    --email "your-email@example.com" `
    --role Admin
```

Admin でログインすると、サイドバーの「ユーザー管理」からアカウント作成、Member／Admin 変更、有効化／無効化、パスワード再設定ができます。自分自身の無効化／Admin解除と、最後の有効な Admin の無効化／解除は禁止しています。

## 起動

```powershell
python -m flask --app app run --debug
```

ブラウザで `http://127.0.0.1:5000` を開きます。

この起動方法は開発・確認専用です。

## Windows 本番起動

Flask の開発サーバーを本番利用しないでください。`requirements.txt` に含まれる Waitress を使用します。

1. `production-env.ps1.example` を参考に、Git 管理外の `production-env.ps1` を作成します。
2. 強い SECRET_KEY を生成します。

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

3. 環境変数を読み込み、マイグレーションして起動します。

```powershell
. .\production-env.ps1
python -m flask --app app db upgrade
python -m flask --app app users create-admin
.\scripts\run_production.ps1
```

既に Admin が存在する DB では `users create-admin` は不要です。

Waitress は `127.0.0.1:8000` で待ち受けます。IIS、nginx 等の HTTPS リバースプロキシから接続してください。`SESSION_COOKIE_SECURE=1` のため、利用者は HTTPS URL からアクセスします。

SQLite を使う場合、DB を OneDrive／共有フォルダー内に置かず、例として `C:\WIZ-Task-Data\tasks.db` のようなローカル専用フォルダーに置いてください。同時更新が多い場合は PostgreSQL 等へ移行してください。

## バックアップ

手動作成と検証:

```powershell
python -m flask --app app backup create --retain-days 30
python -m flask --app app backup verify .\instance\backups\tasks_YYYYMMDD_HHMMSS.db
```

Windows の毎日2:00バックアップを登録:

```powershell
.\scripts\install_daily_backup_task.ps1
```

バックアップは SQLite backup API で取得し、`PRAGMA integrity_check` と必須テーブルを確認します。定期的に別環境への復元テストも行ってください。

## 自動テスト

```powershell
python -m pytest -q
```

認証、CSRF、タスク CRUD、リレーション、コメント、Member／Admin 権限、社員アカウント管理、パスワード変更／再設定、ログインロック、監査ログ、JST、バックアップ、テンプレート、CSS、SQLite 外部キーを確認します。

## 主なルート

| Method | URL | 内容 |
|---|---|---|
| GET / POST | `/auth/register` | ユーザー登録 |
| GET / POST | `/auth/login` | ログイン |
| GET / POST | `/auth/change-password` | パスワード変更 |
| POST | `/auth/logout` | ログアウト |
| GET | `/auth/me` | ログインユーザー情報 |
| GET | `/` | ダッシュボード |
| POST | `/tasks` | タスク作成 |
| GET | `/tasks/<id>` | タスク詳細・コメント一覧 |
| GET / POST | `/tasks/<id>/edit` | タスク編集 |
| POST | `/tasks/<id>/delete` | タスク削除 |
| POST | `/tasks/<id>/comments` | コメント投稿 |
| POST | `/comments/<id>/delete` | コメント削除 |
| GET | `/admin/users` | ユーザー管理（Admin のみ） |
| POST | `/admin/users/<id>/role` | ロール変更（Admin のみ） |
| POST | `/admin/users` | 社員アカウント作成（Admin のみ） |
| POST | `/admin/users/<id>/status` | 有効／無効変更（Admin のみ） |
| GET / POST | `/admin/users/<id>/reset-password` | パスワード再設定（Admin のみ） |
| GET | `/admin/audit-logs` | 監査ログ（Admin のみ） |

## セキュリティ

- パスワードは平文で保存せずハッシュ化
- セッション Cookie に `HttpOnly` と `SameSite=Lax` を設定
- 状態変更リクエストを CSRF で保護
- JSON 認証 API だけを明示的に CSRF 対象外に設定
- タスク、コメント、Admin 操作をサーバー側で権限確認
- 入力値の必須、文字数、優先度、ステータス、日付を検証
- SQLite の外部キー制約を接続時に有効化
- 一意制約、外部キー、チェック制約を DB に設定
- 開発環境では公開登録を初回 Admin 作成後に停止し、本番環境では最初から無効化
- 無効アカウントと旧セッションを拒否
- 5回のログイン失敗後に15分ロック（環境変数で変更可能）
- 本番環境で安全な Secret Key と Secure Cookie を強制
- CSP、Frame、Content-Type、Referrer のセキュリティヘッダー
- 更新操作を監査ログへ記録

`instance/`、`.env`、仮想環境、キャッシュ、バックアップは Git に追加しないでください。


## 開発フロー

1. mainブランチから作業用ブランチを作成します。
2. 作業用ブランチで変更・確認を行います。
3. 変更内容をコミットしてGitHubへPushします。
4. Pull Requestを作成します。
5. レビュー後にmainブランチへマージします。

mainブランチには直接Pushせず、Pull Requestを通して変更を反映します。