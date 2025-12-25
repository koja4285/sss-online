# 🚀 動画学習プラットフォーム開発ロードマップ

**プロジェクト**: FastAPI + React 動画ストリーミングプラットフォーム  
**目標**: Netflix/YouTube品質の動画配信システムを構築

---

## 📅 6週間開発計画

### **Week 1: S3マルチパートアップロード** ✅ **完了**

**実装期間**: 完了済み  
**ステータス**: ✅ テスト完了・本番準備完了

#### 実装した機能:
- ✅ S3マルチパートアップロードサービス
  - ファイル自動分割（5MB-200MB/パーツ）
  - 3並列アップロード（従来の3-5倍速）
  - 失敗パーツの自動リトライ（最大3回）
  - ファイルサイズに応じた最適化
- ✅ リアルタイム進捗表示UI
  - パーツ数、アップロード済みサイズ
  - 速度（MB/s）、残り時間表示
  - 視覚的プログレスバー
- ✅ バックエンドAPI（5エンドポイント）
- ✅ フロントエンド統合
- ✅ Swagger UI認証統合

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

### **Week 2: 動画処理パイプライン** 🔄 **次のステップ**

**実装予定**: 開始準備完了  
**目標**: AWS MediaConvertで動画を複数品質に自動変換

#### 実装予定:
- [ ] AWS MediaConvert統合
  - [ ] MediaConvertジョブ作成API
  - [ ] 複数品質設定（1080p, 720p, 480p, 360p）
  - [ ] HLS形式へのトランスコード
- [ ] 動画処理ステータス管理
  - [ ] データベーステーブル追加（VideoProcessing）
  - [ ] 処理状態：待機中/処理中/完了/失敗
  - [ ] EventBridge/SNS通知連携
- [ ] サムネイル自動生成
  - [ ] 動画から静止画抽出
  - [ ] S3へサムネイル保存
- [ ] フロントエンド対応
  - [ ] 処理ステータス表示UI
  - [ ] ポーリング機能

#### 技術スタック:
- AWS MediaConvert
- AWS EventBridge (処理完了通知)
- HLS (HTTP Live Streaming)

#### 成果物予定:
```
backend/
  services/mediaconvert_service.py
  models/video_processing.py
  routers/admin_video_processing.py
frontend/
  components/VideoProcessingStatus.tsx
```

---

### **Week 3: CloudFront CDN配信** 📡

**実装予定**: Week 2完了後  
**目標**: 高速・安定した動画配信を実現

#### 実装予定:
- [ ] CloudFrontディストリビューション設定
  - [ ] HLS配信用設定
  - [ ] カスタムドメイン設定
  - [ ] SSL証明書（ACM）
- [ ] 署名付きURL生成
  - [ ] セキュアな動画アクセス制御
  - [ ] 時間制限付きURL
  - [ ] IPアドレス制限（オプション）
- [ ] キャッシュ最適化
  - [ ] HLSマニフェストのキャッシュ設定
  - [ ] 動画セグメントのキャッシュ設定
- [ ] HLSプレイヤー統合
  - [ ] Video.js または HLS.js導入
  - [ ] アダプティブストリーミング実装
  - [ ] 品質自動切り替え

#### 技術スタック:
- AWS CloudFront
- AWS Certificate Manager
- Video.js / HLS.js
- Signed URLs

#### 成果物予定:
```
backend/
  services/cloudfront_service.py
  routers/video_streaming.py
frontend/
  components/HLSVideoPlayer.tsx
```

---

### **Week 4: バックエンド本番デプロイ** ☁️

**実装予定**: Week 3完了後  
**目標**: スケーラブルなバックエンド環境を構築

#### 実装予定:
- [ ] インフラ構築
  - [ ] AWS ECS/Fargate または Lambda
  - [ ] RDS (MySQL) セットアップ
  - [ ] Application Load Balancer
  - [ ] Auto Scaling設定
- [ ] 環境変数管理
  - [ ] AWS Secrets Manager
  - [ ] Parameter Store
- [ ] CI/CDパイプライン
  - [ ] GitHub Actions設定
  - [ ] Docker イメージビルド
  - [ ] 自動デプロイメント
- [ ] データベース移行
  - [ ] Alembicマイグレーション
  - [ ] RDSへのデータ移行
- [ ] 監視・ログ
  - [ ] CloudWatch Logs
  - [ ] エラー通知（SNS/Slack）

#### 技術スタック:
- AWS ECS/Fargate
- AWS RDS (MySQL)
- GitHub Actions
- Docker

#### インフラ構成:
```
Internet
    ↓
ALB (Load Balancer)
    ↓
ECS (FastAPI)
    ↓
RDS (MySQL)
    ↓
S3 (動画ストレージ)
```

---

### **Week 5: フロントエンド本番デプロイ** 🌐

**実装予定**: Week 4完了後  
**目標**: 高速・安全なフロントエンド配信

#### 実装予定:
- [ ] ホスティング環境構築
  - [ ] Vercel または AWS Amplify
  - [ ] カスタムドメイン設定
  - [ ] SSL証明書
- [ ] 環境変数設定
  - [ ] 本番APIエンドポイント
  - [ ] 環境別設定
- [ ] CI/CDパイプライン
  - [ ] GitHub Actions（Vercel連携）
  - [ ] プレビュー環境
  - [ ] 本番自動デプロイ
- [ ] パフォーマンス最適化
  - [ ] Code splitting
  - [ ] Lazy loading
  - [ ] CDN最適化
- [ ] エラートラッキング
  - [ ] Sentry統合

#### 技術スタック:
- Vercel / AWS Amplify
- GitHub Actions
- Sentry (エラートラッキング)

---

### **Week 6: 最適化・監視・セキュリティ** 🔒

**実装予定**: Week 5完了後  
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
  - [ ] ログ分析
- [ ] セキュリティ強化
  - [ ] IAMロール最小権限化
  - [ ] セキュリティグループ設定
  - [ ] WAF設定（オプション）
  - [ ] 定期的なセキュリティスキャン
- [ ] 動画分析機能
  - [ ] 視聴回数トラッキング
  - [ ] 視聴完了率
  - [ ] ユーザー行動分析
- [ ] バックアップ・災害復旧
  - [ ] RDS自動バックアップ
  - [ ] S3バージョニング
  - [ ] 復旧手順書作成

#### 技術スタック:
- AWS CloudWatch
- AWS X-Ray（トレーシング）
- AWS Config（コンプライアンス）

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

- ✅ **Week 1完了**: 2025年12月 - マルチパートアップロード実装
- 🔄 **Week 2開始準備**: 動画処理パイプライン
- 📅 **Week 3予定**: CDN配信
- 📅 **Week 4予定**: バックエンドデプロイ
- 📅 **Week 5予定**: フロントエンドデプロイ
- 📅 **Week 6予定**: 最適化・本番リリース

---

## 📝 次のアクション

### **即座に実行可能:**
1. ✅ Week 1テスト完了
2. 🔄 Week 2の準備開始
   - AWS MediaConvert IAM権限設定
   - VideoProcessingモデル設計
   - MediaConvert Job Template作成

### **Week 2で実装する最初のタスク:**
1. データベースにVideoProcessingテーブル追加
2. MediaConvertサービス作成
3. ジョブ作成APIエンドポイント実装
4. 処理ステータス確認UI作成

---

## 🔗 関連ドキュメント

- [マルチパートアップロードテストガイド](./MULTIPART_UPLOAD_TEST.md)
- [README](./README.md)
- AWS公式ドキュメント:
  - [MediaConvert](https://docs.aws.amazon.com/mediaconvert/)
  - [CloudFront](https://docs.aws.amazon.com/cloudfront/)
  - [ECS](https://docs.aws.amazon.com/ecs/)

---

**最終更新**: 2025年12月25日  
**プロジェクトステータス**: Week 1完了、Week 2開始準備完了
