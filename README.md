# 🚀 FastAPI + React + MySQL 開発環境セットアップガイド

このプロジェクトは、FastAPIバックエンド、Reactフロントエンド、MySQLデータベースを使用したフルスタックWebアプリケーションです。

## 📋 セットアップ手順の概要

1. **🐳 Docker Desktop のインストール** - MySQLコンテナの準備
2. **🐧 WSL2 の確認・インストール** - Windows環境の準備
3. **🐍 バックエンド（FastAPI）のセットアップ** - Python仮想環境とパッケージ
4. **🌐 フロントエンド（React）のセットアップ** - Node.jsパッケージ
5. **🚀 アプリケーションの起動** - 全サービスを起動

---

## ✅ 前提条件

- Windows 11 がインストールされていること
- WSL2（Windows Subsystem for Linux 2）に対応していること
- Python 3.8+ がインストールされていること
- Node.js 16+ がインストールされていること

---

## ✅ 前提条件

- Windows 11 がインストールされていること
- WSL2（Windows Subsystem for Linux 2）に対応していること

---

## 🐳 ① Docker Desktop のインストール

1. 公式サイトからDocker Desktopをダウンロード  
   👉 https://www.docker.com/products/docker-desktop/

2. インストーラーを実行し、以下にチェックが入っていることを確認  
   - ✅ 「Use WSL 2 instead of Hyper-V（推奨）」

3. インストール後、PCを再起動します。

4. スタートメニューから「Docker Desktop」を起動し、「Docker is running」と表示されていればOK。

---

## 🐧 ② WSL2 の確認・インストール（必要な場合）

### WSL2が未インストールの場合：

```powershell
wsl --install
```

バージョン確認：
```powershell
wsl -l -v
```
## 🚀 ④ MySQL を起動
```bash
docker compose up -d
```
起動後、localhost:3306 に MySQL が立ち上がります。

## 🐍 ③ バックエンド（FastAPI）開発環境のセットアップ

### 1. プロジェクトルートディレクトリで仮想環境を作成・有効化

```bash
# 仮想環境を作成
python -m venv .venv

# 仮想環境を有効化（Windows）
.venv\Scripts\activate

# 仮想環境を有効化（macOS/Linux）
source .venv/bin/activate
```

### 2. 必要なPythonパッケージをインストール

```bash
pip install -r requirements.txt
```

### 3. 環境変数ファイル `.env` を作成

プロジェクトルートに `.env` ファイルを作成し、データベース接続情報を設定します。

```env
DB_HOST=localhost
DB_PORT=3306
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/fastapi_tutorial
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
DEFAULT_PASSWORD=default123
```

### 4. バックエンドサーバーを起動

```bash
# 仮想環境が有効化されていることを確認（プロンプトに(.venv)が表示される）
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

起動後、http://localhost:8000 でFastAPIサーバーが立ち上がります。
APIドキュメントは http://localhost:8000/docs で確認できます。

---

## 🌐 ④ フロントエンド（Vite）開発環境のセットアップ

### 1. frontendディレクトリへ移動

```bash
cd frontend
```

### 2. 必要パッケージをインストール

```bash
npm install
```

### 3. 環境変数ファイル `.env` を作成

`frontend/.env` ファイルを作り、APIサーバーのURLを設定します。

```env
VITE_API_BASE_URL=http://localhost:8000
```

### 4. フロントエンド開発サーバーを起動

```bash
npm run dev
```

起動後、http://localhost:5173 でフロントエンドが立ち上がります。

---

## 🚀 ⑤ アプリケーションの起動

### 1. 全サービスを起動

以下の順序で各サービスを起動してください：

```bash
# 1. MySQLデータベースを起動（プロジェクトルートで）
docker compose up -d

# 2. バックエンドサーバーを起動（新しいターミナルで）
cd backend
.venv\Scripts\activate  # 仮想環境を有効化
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# 3. フロントエンド開発サーバーを起動（別の新しいターミナルで）
cd frontend
npm run dev
```

### 2. アクセスURL

- **フロントエンド**: http://localhost:5173
- **バックエンドAPI**: http://localhost:8000
- **API ドキュメント**: http://localhost:8000/docs
- **MySQL**: localhost:3306

---

## 💻 VS Code 拡張機能おすすめ

* Ruff - Python linter 👉 https://marketplace.visualstudio.com/items?itemName=charliermarsh.ruff
* SQLTools - SQL connector 👉 https://marketplace.visualstudio.com/items?itemName=mtxr.sqltools
* SQL Formatter - 👉 https://marketplace.visualstudio.com/items?itemName=ReneSaarsoo.sql-formatter-vsc

# 📄 注意

- `.env`ファイルは機密情報を含む可能性があるため、**必ず `.gitignore` に登録**してください。
- 本番環境では、フロントエンド・バックエンドともにCORS設定や環境変数を適切に切り替える必要があります。
