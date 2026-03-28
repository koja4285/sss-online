# 🚀 動画学習プラットフォーム開発ロードマップ

**プロジェクト**: FastAPI + React 動画ストリーミングプラットフォーム  
**目標**: Netflix/YouTube品質の動画配信システムを構築  
**開発方針**: バックエンド優先開発 → フロントエンド統合

---

## 📅 開発計画（バックエンド先行アプローチ）

### フェーズ1: バックエンド開発（Week 1-5）
Week 1-3でコア機能を実装、Week 4-5でデプロイと最適化

### フェーズ2: フロントエンド開発（Week 6以降）
バックエンド完成後、フロントエンドをまとめて実装・統合

### **Week 1: S3マルチパートアップロード** ✅ **完了**

**実装期間**: 完了済み  
**ステータス**: ✅ バックエンド完了、フロントエンド完了（後で統合可能）

#### バックエンド実装済み:
- ✅ S3マルチパートアップロードサービス
  - ファイル自動分割（5MB-200MB/パーツ）
  - 3並列アップロード（従来の3-5倍速）
  - 失敗パーツの自動リトライ（最大3回）
  - ファイルサイズに応じた最適化
- ✅ バックエンドAPI（5エンドポイント）

#### フロントエンド実装済み（後で統合）:
- ✅ リアルタイム進捗表示UI
- ✅ フロントエンド統合コード

#### 成果物:
```
backend/
  services/s3_multipart_service.py
  routers/admin_upload.py (拡張)
frontend/
  services/multipartUpload.ts
  components/MultipartUploadProgress.tsx
  pages/admin/lectures/AdminLectureAdd.tsx (更新)
```

#### パフォーマンス:
- 500MB動画: 8-10分 → 3-4分 (60%短縮)
- 1.5GB動画: 15-20分 → 5-7分 (65%短縮)
- 5GB動画: 50-60分 → 15-20分 (67%短縮)

---

### **Week 2: 動画処理パイプライン** ✅ **完了**

**実装期間**: 完了済み  
**ステータス**: ✅ バックエンド完了・AWS設定待ち（フロントエンドは後で統合）

#### バックエンド実装済み:
- ✅ AWS MediaConvert統合
  - MediaConvertジョブ作成API
  - 複数品質設定（1080p, 720p, 480p, 360p）
  - HLS形式へのトランスコード
- ✅ 動画処理ステータス管理
  - VideoProcessingテーブル追加
  - 処理状態：待機中/処理中/完了/失敗
  - リアルタイム進捗取得API
- ✅ サムネイル自動生成
  - 動画から静止画抽出（5秒地点）
  - S3へサムネイル保存
- ✅ 完全なRESTful API
  - ジョブ開始、ステータス取得、リトライ、統計

#### フロントエンド実装済み（後で統合）:
- ✅ 処理ステータス表示UI
- ✅ 自動ポーリング機能
- ✅ リトライ機能UI

#### 成果物:
```
backend/
  models/video_processing.py
  services/mediaconvert_service.py
  crud/video_processing_crud.py
  routers/admin_video_processing.py
  migrations/versions/d8d8fd624827_add_video_processing_table.py
  docs/WEEK2_IMPLEMENTATION.md
  docs/AWS_MEDIACONVERT_SETUP.md
frontend/ (後で統合)
  types/videoProcessing.ts
  api/videoProcessingApi.ts
  components/VideoProcessingStatus.tsx
  pages/admin/lectures/AdminLecturePreview.tsx (更新)
```

#### HLS出力:
- 1080p: 5Mbps (H.264, AAC 128kbps)
- 720p: 3Mbps (H.264, AAC 128kbps)
- 480p: 1.5Mbps (H.264, AAC 96kbps)
- 360p: 800kbps (H.264, AAC 96kbps)
- サムネイル: 1280x720 JPEG

#### 次のステップ:
- AWS MediaConvert設定（IAMロール、エンドポイント）
- テスト実行と動作確認

---

### **Week 3: CloudFront CDN配信** ✅ **完了**

**実装期間**: 完了済み  
**ステータス**: ✅ バックエンド完了・フロントエンドは後で統合

#### バックエンド実装済み:
- ✅ CloudFront署名付きURL生成サービス
  - セキュアな動画アクセス制御API
  - 時間制限付きURL生成
- ✅ HLS配信用エンドポイント
  - 署名付きマスターplaylist取得
  - 視聴権限チェック
- ✅ CloudFrontディストリビューション設定済み

#### フロントエンド（後で実装）:
- HLSプレイヤー統合（Video.js / HLS.js）
- アダプティブストリーミングUI
- 品質選択UI

#### 成果物:
```
backend/
  services/cloudfront_service.py
  routers/video_streaming.py
  config.py (拡張: CloudFront設定追加)
```

---

### **Week 4: バックエンド本番デプロイ準備** ✅ **完了**

**実装期間**: 完了済み  
**ステータス**: ✅ Docker化・CI/CD・ヘルスチェック・ログ設定完了

#### 実装済み:
- ✅ ヘルスチェックエンドポイント
  - `GET /health` — ALB/ECS用軽量チェック
  - `GET /health/detailed` — DB/S3/CloudFront接続確認
- ✅ 構造化ログ設定
  - JSON形式ログ（CloudWatch Logs対応）
  - 環境変数 `LOG_LEVEL` で制御
- ✅ CORS環境変数化
  - `CORS_ORIGINS` でカンマ区切り複数指定可
- ✅ Dockerfile（マルチステージビルド）
  - Python 3.13-slimベース
  - 非 rootユーザー実行
  - ヘルスチェック付き
- ✅ docker-compose.yml更新
  - backendサービス追加
  - MySQL healthcheck付き依存関係
- ✅ 依存パッケージ分離
  - `requirements.txt` (本番用)
  - `requirements-dev.txt` (テスト・開発用)
- ✅ GitHub Actions CI
  - `backend-test.yml` — PR/push時にテスト自動実行
  - MySQLサービスコンテナでテスト
- ✅ GitHub Actions CD（骨組み）
  - `backend-deploy.yml` — ECRプッシュ + ECSデプロイ
  - AWSリソース作成は次フェーズ
- ✅ DB接続プール最適化
  - `pool_size=10`, `max_overflow=20`, `pool_recycle=3600`
  - `pool_pre_ping=True`（切断済み接続自動回復）
- ✅ 認証ミドルウェア改善
  - DBセッションのfinallyでの確実なclose
  - ログ追加

#### 成果物:
```
backend/
  Dockerfile
  .dockerignore
  logging_config.py
  routers/health.py
  config.py (拡張: CORS_ORIGINS, LOG_LEVEL)
  db.py (拡張: 接続プール設定)
  main.py (拡張: ログ初期化, CORS環境変数化)
  middleware/auth_middleware.py (改善)
requirements.txt (本番用に分離)
requirements-dev.txt (新規)
docker-compose.yml (拡張)
.github/workflows/backend-test.yml (新規)
.github/workflows/backend-deploy.yml (新規)
```

---

### **Week 5: AWSリソース作成・初回デプロイ** ☁️

**実装予定**: Week 4完了後  
**目標**: AWS上で実際に動作する環境を構築

#### 実装予定:
- [ ] AWSリソース作成
  - [ ] ECRリポジトリ作成
  - [ ] ECSクラスター + Fargateサービス
  - [ ] Application Load Balancer
  - [ ] セキュリティグループ設定
- [ ] 初回デプロイ
  - [ ] GitHub Secrets設定 (AWS認証情報)
  - [ ] CDワークフロー実行確認
  - [ ] ヘルスチェック動作確認
- [ ] 環境変数管理
  - [ ] AWS Secrets Manager または Parameter Store
  - [ ] 本番用環境変数設定

#### インフラ構成:
```
Internet
    ↓
ALB (Load Balancer)
    ↓
ECS/Fargate (FastAPI)
    ↓
MySQL (Docker内) → 後でRDSに移行
    ↓
S3 (動画ストレージ)
```

---

### **Week 5.5: RDS移行** 🗄️

**実装予定**: Week 5完了後  
**目標**: ローカルMySQLからAWS RDSへの移行

#### 実装予定:
- [ ] RDSインスタンス作成
  - [ ] MySQL 8.0インスタンス (t3.micro 開発用)
  - [ ] セキュリティグループ設定
  - [ ] サブネット設定
- [ ] データ移行
  - [ ] Alembicマイグレーション本番実行
  - [ ] 既存データの移行
  - [ ] 接続文字列切り替え
- [ ] バックアップ設定
  - [ ] RDS自動バックアップ
  - [ ] 手動スナップショット手順

---

### **LocalStack ローカル開発環境** 📌 *(学習予定)*

**目的**: AWS S3・CloudFrontのローカルエミュレーション環境構築  
**現状**: 現在はリアルAWS開発バケットで動作確認中（Option 2）  
**将来**: LocalStackを導入してAWS費用ゼロ・オフライン対応のローカル開発環境を整える

#### 実装予定内容:
- [ ] LocalStack Dockerコンテナ設定 (`localhost:4566`)
- [ ] `docker-compose.yml` にLocalStackサービス追加
- [ ] `AWS_ENDPOINT_URL=http://localhost:4566` 環境変数でS3クライアントを切り替え
- [ ] ローカル用 `.env.local` に `USE_LOCALSTACK=true` フラグ追加
- [ ] presigned URLがlocalhostを指すよう設定（フロントから直接アクセス可能）
- [ ] LocalStack用バケット自動作成スクリプト

#### 参考:
- [LocalStack公式](https://docs.localstack.cloud/)
- [LocalStack S3ガイド](https://docs.localstack.cloud/user-guide/aws/s3/)

---

### **Week 7: 最適化・監視・セキュリティ** 🔒

**実装予定**: Week 5.5完了後  
**目標**: 本番運用に向けた最終調整

#### 実装予定:
- [ ] パフォーマンス最適化
  - [ ] データベースクエリ最適化
  - [ ] インデックス追加
  - [ ] N+1クエリ解消
  - [ ] レスポンスキャッシュ
- [ ] 監視・アラート
  - [ ] CloudWatch ダッシュボード
  - [ ] カスタムメトリクス
  - [ ] アラート設定（CPU, メモリ, エラー率）
- [ ] セキュリティ強化
  - [ ] IAMロール最小権限化
  - [ ] WAF設定（オプション）

**実装予定**: バックエンド完成後  
**目標**: 完全なフロントエンド統合

#### フェーズ1: 既存コンポーネント統合
- [ ] Week 1のマルチパートアップロードUI統合
- [ ] Week 2の動画処理ステータスUI統合
- [ ] API接続とテスト

#### フェーズ2: HLSプレイヤー実装
- [ ] Video.js / HLS.js統合
- [ ] アダプティブストリーミング
- [ ] 品質選択UI
- [ ] 再生コントロール

#### フェーズ3: 管理画面完成
- [ ] ダッシュボード
- [ ] 動画管理UI
- [ ] ユーザー管理UI
- [ ] 統計・分析表示

#### フェーズ4: フロントエンドデプロイ
- [ ] Vercel / AWS Amplify設定
- [ ] 環境変数設定
- [ ] CI/CD パイプライン
- [ ] パフォーマンス最適化

---

## 📊 技術スタック全体像

### **バックエンド**
```
FastAPI (Python 3.13)
├── 認証: JWT (python-jose)
├── データベース: MySQL (SQLAlchemy)
├── 動画処理: AWS MediaConvert
├── ストレージ: AWS S3
├── CDN: AWS CloudFront
└── デプロイ: AWS ECS/Fargate
```

### **フロントエンド**
```
React + TypeScript
├── ルーティング: TanStack Router
├── スタイリング: Tailwind CSS
├── 動画再生: Video.js / HLS.js
├── 通知: react-toastify
└── デプロイ: Vercel / AWS Amplify
```

### **インフラ**
```
AWS
├── Compute: ECS/Fargate
├── Database: RDS (MySQL)
├── Storage: S3
├── CDN: CloudFront
├── Media: MediaConvert
├── Monitoring: CloudWatch
└── CI/CD: GitHub Actions
```

---

## 💰 コスト見積もり

### **開発環境（月額）**
- S3: $5-10
- RDS t3.micro: $15-20
- ECS Fargate: $20-30
- MediaConvert: 従量課金（100時間動画で$15-30）
- CloudFront: $5-15
- **合計**: 約$60-105/月

### **本番環境（月額、100ユーザー想定）**
- S3: $20-30
- RDS t3.small: $30-40
- ECS Fargate: $50-80
- MediaConvert: $30-50
- CloudFront: $20-40
- ALB: $20
- **合計**: 約$170-260/月

---

## 🎯 マイルストーン

### バックエンド開発フェーズ
- ✅ **Week 1完了**: S3マルチパートアップロード
- ✅ **Week 2完了**: 動画処理パイプライン
- ✅ **Week 3完了**: CloudFront CDN配信
- ✅ **Week 4完了**: バックエンド本番デプロイ準備
- 📅 **Week 5予定**: AWSリソース作成・初回デプロイ
- 📅 **Week 5.5予定**: RDS移行
- 📅 **Week 6予定**: 最適化・監視

### フロントエンド開発フェーズ
- 📅 **Week 7以降**: フロントエンド統合・デプロイ

---

## 📝 次のアクション

### **即座に実行可能（バックエンド）:**
1. ✅ Week 1バックエンド完了
2. ✅ Week 2バックエンド完了
3. 🔄 AWS MediaConvert設定とテスト
   - IAMロール作成
   - エンドポイント取得
   - 環境変数設定
   - 動画処理テスト

### **Week 3で実装する最初のタスク（バックエンド）:**
1. CloudFront署名付きURL生成サービス
2. 動画ストリーミングAPI実装
3. アクセス制御・権限チェック
4. CloudFrontディストリビューション設定

### **フロントエンド開発（Week 6以降）:**
- 既存コンポーネントの統合とテスト
- HLSプレイヤー実装
- 管理画面UI完成
- デプロイ

---

## 🔗 関連ドキュメント

- [マルチパートアップロードテストガイド](./backend/docs/MULTIPART_UPLOAD_TEST.md)
- [Week 2実装ドキュメント](./backend/docs/WEEK2_IMPLEMENTATION.md)
- [README](./README.md)
- AWS公式ドキュメント:
  - [MediaConvert](https://docs.aws.amazon.com/mediaconvert/)
  - [CloudFront](https://docs.aws.amazon.com/cloudfront/)
  - [ECS](https://docs.aws.amazon.com/ecs/)

---

**最終更新**: 2026年3月10日  
**プロジェクトステータス**: Week 4完了（バックエンド）、Week 5開始準備完了  
**開発方針**: バックエンド先行開発 → フロントエンド統合
