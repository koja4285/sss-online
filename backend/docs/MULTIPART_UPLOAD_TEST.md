# 🧪 マルチパートアップロード テストガイド

このガイドでは、実装したS3マルチパートアップロード機能をテストする手順を説明します。

---

## ✅ 事前準備チェックリスト

### 1. AWS認証情報の設定

`.env` ファイルにAWS認証情報を追加してください:

```bash
# AWS Configuration (既存の設定に追加)
AWS_ACCESS_KEY_ID=your-access-key-id
AWS_SECRET_ACCESS_KEY=your-secret-access-key
AWS_REGION=ap-northeast-1
AWS_S3_BUCKET_NAME=your-bucket-name
```

**AWS設定の取得方法:**
1. AWS Console → IAM → ユーザー → セキュリティ認証情報
2. アクセスキーを作成
3. S3バケットを作成 (または既存のバケット名を使用)

**必要な権限:**
- `s3:PutObject`
- `s3:GetObject`
- `s3:DeleteObject`
- `s3:CreateMultipartUpload`
- `s3:CompleteMultipartUpload`
- `s3:AbortMultipartUpload`
- `s3:ListMultipartUploadParts`
- `s3:ListMultipartUploads`

### 2. 依存パッケージの確認

**バックエンド (Python):**
```bash
cd backend
pip install boto3 botocore
```

**フロントエンド (Node.js):**
```bash
cd frontend
npm install
```

---

## 🚀 サーバーの起動

### 1. データベースを起動
```bash
docker compose up -d
```

### 2. バックエンドを起動
```bash
cd backend
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Mac/Linux

uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 3. フロントエンドを起動
```bash
cd frontend
npm run dev
```

---

## 🧪 テストシナリオ

### テスト 1: 小さな動画ファイル (〜100MB)

**目的:** 基本的なマルチパートアップロード機能の動作確認

**手順:**
1. ブラウザで http://localhost:5173 にアクセス
2. 管理者でログイン
3. コースを作成
4. 「講義を追加」をクリック
5. 種類: 「動画」を選択
6. 50MB〜100MBの動画ファイルをアップロード

**期待される動作:**
- ✅ ファイル選択後、即座にアップロード開始
- ✅ 進捗バーが表示される
- ✅ パーツ数、速度、残り時間が表示される
- ✅ 1〜2分以内に完了
- ✅ 「アップロード完了」メッセージが表示

**確認ポイント:**
- 進捗バーがスムーズに動く
- 速度が表示される (例: 10.5 MB/s)
- エラーが発生しない

---

### テスト 2: 大きな動画ファイル (500MB〜1GB)

**目的:** マルチパートの並列処理とリトライ機能の確認

**手順:**
1. 500MB以上の動画ファイルをアップロード

**期待される動作:**
- ✅ 複数パーツ (10〜20パーツ) に分割
- ✅ 並列アップロード (3並列)
- ✅ 5〜10分程度で完了
- ✅ ネットワークが一時的に途切れても自動リトライ

**確認ポイント:**
- パーツ数が正しく表示される (例: 8/15)
- アップロード速度が従来の2〜3倍速い
- ブラウザのDevToolsで並列リクエストを確認

---

### テスト 3: ネットワークエラーのシミュレーション

**目的:** エラーハンドリングとリトライの確認

**手順:**
1. 大きな動画ファイルのアップロード開始
2. アップロード中にブラウザのDevToolsを開く
3. Network → Throttling → "Offline" を数秒間設定
4. 再度 "No throttling" に戻す

**期待される動作:**
- ✅ 一時的にエラーが発生
- ✅ 自動的にリトライ (最大3回)
- ✅ リトライ後、アップロード継続
- ✅ 失敗したパーツのみ再アップロード

---

### テスト 4: アップロードのキャンセル

**目的:** 中断機能の確認

**手順:**
1. 大きな動画ファイルのアップロード開始
2. 進捗が50%程度の時点で「キャンセル」をクリック
   - *(現在、キャンセルボタンは未実装のため、ページを離れる)*
3. AWS Console → S3 → バケット → 「Multipart uploads」を確認

**期待される動作:**
- ✅ アップロード処理が中断
- ✅ S3上の未完了のパーツが削除される (abort_multipart_upload)
- ✅ ストレージコストが発生しない

---

### テスト 5: API直接テスト

**目的:** バックエンドAPIの動作確認

**手順:**
1. http://localhost:8000/docs にアクセス (Swagger UI)
2. ログインしてトークンを取得
3. 「Authorize」ボタンでトークンを設定
4. 以下のエンドポイントをテスト:

#### 5-1. マルチパートアップロード初期化
```json
POST /admin/upload/multipart/init
{
  "filename": "test-video.mp4",
  "file_size": 524288000,
  "content_type": "video/mp4",
  "course_id": 1,
  "lecture_id": 1
}
```

**期待されるレスポンス:**
```json
{
  "upload_id": "ABC123...",
  "key": "videos/course_1/lecture_1/test-video_xyz123.mp4",
  "part_size": 52428800,
  "num_parts": 10,
  "last_part_size": 52428800
}
```

#### 5-2. 署名付きURL取得
```json
POST /admin/upload/multipart/urls
{
  "key": "videos/course_1/lecture_1/test-video_xyz123.mp4",
  "upload_id": "ABC123...",
  "num_parts": 10
}
```

**期待されるレスポンス:**
```json
{
  "success": true,
  "urls": [
    {
      "part_number": 1,
      "url": "https://bucket.s3.amazonaws.com/...?signature=..."
    },
    ...
  ]
}
```

#### 5-3. 進行中のアップロード一覧
```
GET /admin/upload/multipart/list
```

---

## 🐛 トラブルシューティング

### エラー 1: `AWS credentials not found`

**原因:** `.env` にAWS認証情報が設定されていない

**解決策:**
```bash
# .env に以下を追加
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_S3_BUCKET_NAME=your-bucket
```

バックエンドを再起動してください。

---

### エラー 2: `The specified bucket does not exist`

**原因:** S3バケットが存在しない、またはバケット名が間違っている

**解決策:**
1. AWS Console → S3 でバケットを作成
2. `.env` の `AWS_S3_BUCKET_NAME` を正しいバケット名に設定
3. バックエンドを再起動

---

### エラー 3: `Access Denied`

**原因:** IAMユーザーにS3の権限がない

**解決策:**
1. AWS Console → IAM → ユーザー → 権限
2. 以下のポリシーをアタッチ:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:DeleteObject",
        "s3:CreateMultipartUpload",
        "s3:CompleteMultipartUpload",
        "s3:AbortMultipartUpload",
        "s3:ListMultipartUploadParts",
        "s3:ListMultipartUploads"
      ],
      "Resource": [
        "arn:aws:s3:::your-bucket-name/*",
        "arn:aws:s3:::your-bucket-name"
      ]
    }
  ]
}
```

---

### エラー 4: CORS エラー

**原因:** S3バケットのCORS設定が不足

**解決策:**
1. AWS Console → S3 → バケット → アクセス許可 → CORS
2. 以下のCORS設定を追加:

```json
[
  {
    "AllowedHeaders": ["*"],
    "AllowedMethods": ["GET", "PUT", "POST", "DELETE", "HEAD"],
    "AllowedOrigins": ["http://localhost:5173", "http://localhost:8000"],
    "ExposeHeaders": ["ETag", "x-amz-request-id"],
    "MaxAgeSeconds": 3000
  }
]
```

---

### エラー 5: アップロード速度が遅い

**原因:** ネットワーク速度、またはAWSリージョンが遠い

**解決策:**
1. `.env` の `AWS_REGION` を最寄りのリージョンに変更
   - 日本: `ap-northeast-1` (東京)
   - アメリカ西海岸: `us-west-2`
2. 並列数を増やす (frontend/src/services/multipartUpload.ts):
   ```typescript
   const CONCURRENT_UPLOADS = 5; // 3 → 5に変更
   ```

---

## 📊 パフォーマンス測定

### テスト動画サンプル

| サイズ | 期待アップロード時間 (10Mbps回線) |
|--------|---------------------------|
| 50MB | 40〜60秒 |
| 100MB | 1〜2分 |
| 500MB | 4〜6分 |
| 1GB | 8〜12分 |
| 2GB | 15〜20分 |

### ベンチマーク記録

実際のテスト結果を記録してください:

```
ファイル名: __________________
ファイルサイズ: __________________
アップロード時間: __________________
平均速度: __________________
パーツ数: __________________
エラー発生: [ ] はい [ ] いいえ
```

---

## ✅ テスト完了チェックリスト

- [ ] 小さなファイル (〜100MB) のアップロード成功
- [ ] 大きなファイル (500MB〜1GB) のアップロード成功
- [ ] 進捗バーが正しく表示される
- [ ] 速度と残り時間が表示される
- [ ] エラー発生時に自動リトライ
- [ ] アップロード完了後、講義作成が成功
- [ ] S3に動画ファイルが保存されている
- [ ] API直接テストが全て成功

---

## 🎉 次のステップ

全てのテストが成功したら:
1. Week 2: AWS MediaConvert統合 (HLS変換)
2. Week 3: CloudFront CDN配信
3. Week 4-5: 本番環境デプロイ

テストで問題が見つかった場合は、エラーメッセージをコピーして報告してください!
