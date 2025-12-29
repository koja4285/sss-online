# AWS MediaConvert セットアップガイド

このガイドでは、動画処理パイプライン用のAWS MediaConvertのセットアップ方法を説明します。

## 前提条件

- 管理者アクセス権限を持つAWSアカウント
- AWS CLIのインストールと設定完了
- 動画保存用のS3バケット設定済み

## ステップ1: MediaConvert用のIAMロールを作成

### 1.1 信頼ポリシーを作成

ファイル `mediaconvert-trust-policy.json` を作成:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "mediaconvert.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

### 1.2 アクセス許可ポリシーを作成

ファイル `mediaconvert-permissions-policy.json` を作成:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::YOUR-SOURCE-BUCKET/*",
        "arn:aws:s3:::YOUR-SOURCE-BUCKET"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:PutObjectAcl"
      ],
      "Resource": [
        "arn:aws:s3:::YOUR-OUTPUT-BUCKET/*"
      ]
    }
  ]
}
```

`YOUR-SOURCE-BUCKET` と `YOUR-OUTPUT-BUCKET` を実際のバケット名に置き換えてください。

### 1.3 ロールを作成

```bash
# ロールを作成
aws iam create-role \
  --role-name MediaConvertRole \
  --assume-role-policy-document file://mediaconvert-trust-policy.json

# アクセス許可ポリシーをアタッチ
aws iam put-role-policy \
  --role-name MediaConvertRole \
  --policy-name MediaConvertPermissions \
  --policy-document file://mediaconvert-permissions-policy.json

# ロールARNを取得（後で使用するため保存）
aws iam get-role --role-name MediaConvertRole --query 'Role.Arn' --output text
```

**ロールARNを保存してください** - `.env` ファイルで必要になります。

## ステップ2: MediaConvertエンドポイントを取得

各AWSアカウントには、リージョンごとに固有のMediaConvertエンドポイントがあります。

```bash
# MediaConvertエンドポイントを取得
aws mediaconvert describe-endpoints --region us-east-1 --query 'Endpoints[0].Url' --output text
```

**エンドポイントURLを保存してください** - `.env` ファイルで必要になります。

## ステップ3: MediaConvertキューを作成（オプション）

デフォルトでは、MediaConvertは「Default」キューを使用します。必要に応じてカスタムキューを作成できます:

```bash
# キューを作成
aws mediaconvert create-queue \
  --name VideoProcessingQueue \
  --region us-east-1

# キューARNを取得
aws mediaconvert get-queue \
  --name VideoProcessingQueue \
  --region us-east-1 \
  --query 'Queue.Arn' --output text
```

## ステップ4: S3 CORSを設定（必要な場合）

S3から直接動画を再生する予定の場合、CORSを設定します:

```json
[
  {
    "AllowedHeaders": ["*"],
    "AllowedMethods": ["GET", "HEAD"],
    "AllowedOrigins": ["*"],
    "ExposeHeaders": []
  }
]
```

CORSを適用:

```bash
aws s3api put-bucket-cors \
  --bucket YOUR-OUTPUT-BUCKET \
  --cors-configuration file://cors-config.json
```

## ステップ5: 環境変数を更新

`backend/.env` ファイルに以下を追加:

```bash
# AWS MediaConvert設定
MEDIACONVERT_ENDPOINT=https://xxxxx.mediaconvert.us-east-1.amazonaws.com
MEDIACONVERT_ROLE_ARN=arn:aws:iam::123456789012:role/MediaConvertRole
MEDIACONVERT_QUEUE_ARN=arn:aws:mediaconvert:us-east-1:123456789012:queues/Default
S3_OUTPUT_BUCKET=your-output-bucket
S3_OUTPUT_PREFIX=processed
S3_THUMBNAIL_PREFIX=thumbnails
```

実際の値に置き換えてください:
- `MEDIACONVERT_ENDPOINT`: ステップ2から
- `MEDIACONVERT_ROLE_ARN`: ステップ1.3から
- `MEDIACONVERT_QUEUE_ARN`: ステップ3から（またはDefaultを使用）
- `S3_OUTPUT_BUCKET`: 出力バケット名
- `S3_OUTPUT_PREFIX`: 処理済み動画のフォルダプレフィックス
- `S3_THUMBNAIL_PREFIX`: サムネイルのフォルダプレフィックス

## ステップ6: セットアップをテスト

### 6.1 AWS CLIでテスト

テストジョブを作成:

```bash
aws mediaconvert create-job \
  --endpoint-url https://YOUR-ENDPOINT.mediaconvert.us-east-1.amazonaws.com \
  --region us-east-1 \
  --role YOUR-ROLE-ARN \
  --settings file://test-job.json
```

### 6.2 アプリケーションでテスト

1. バックエンドを起動:
   ```bash
   cd backend
   uvicorn main:app --reload
   ```

2. UI経由でテスト動画をアップロード

3. レクチャープレビューページに移動

4. 「HLS変換を開始」ボタンをクリック

5. ステータスを監視 - 「処理中」に更新され、進捗が表示されるはずです

6. S3出力バケットで結果を確認:
   ```bash
   aws s3 ls s3://YOUR-OUTPUT-BUCKET/processed/ --recursive
   ```

## ステップ7: 出力ファイルを確認

処理完了後、以下のファイルが表示されるはずです:

```
s3://your-output-bucket/processed/lecture_123/
├── hls/
│   ├── master.m3u8                    # マスタープレイリスト
│   ├── lecture_123_1080p.m3u8         # 1080pプレイリスト
│   ├── lecture_123_1080p_00001.ts     # 1080pセグメント
│   ├── lecture_123_720p.m3u8          # 720pプレイリスト
│   ├── lecture_123_720p_00001.ts      # 720pセグメント
│   ├── lecture_123_480p.m3u8          # 480pプレイリスト
│   ├── lecture_123_480p_00001.ts      # 480pセグメント
│   ├── lecture_123_360p.m3u8          # 360pプレイリスト
│   └── lecture_123_360p_00001.ts      # 360pセグメント
└── thumbnails/
    └── lecture_123_thumbnail.jpg      # サムネイル
```

## トラブルシューティング

### 問題: "Access Denied" エラー

**解決策**: IAMロールの権限にソースバケットとデスティネーションバケットの両方が含まれていることを確認してください。

```bash
# ロール権限をテスト
aws iam simulate-principal-policy \
  --policy-source-arn YOUR-ROLE-ARN \
  --action-names s3:GetObject s3:PutObject \
  --resource-arns "arn:aws:s3:::YOUR-BUCKET/*"
```

### 問題: "Invalid endpoint" エラー

**解決策**: 一般的なエンドポイントではなく、ステップ2で取得したアカウント固有のエンドポイントを使用していることを確認してください。

### 問題: ジョブが "Submitted" ステータスで止まる

**解決策**: 
1. MediaConvertエラーのCloudWatchログを確認
2. 入力ファイルが存在しアクセス可能であることを確認
3. IAMロールに適切な権限があることを確認

### 問題: "Role cannot be assumed" エラー

**解決策**: 信頼ポリシーがMediaConvertサービスを許可していることを確認:

```bash
aws iam get-role --role-name MediaConvertRole --query 'Role.AssumeRolePolicyDocument'
```

## コスト最適化

### オンデマンド vs リザーブド料金

- **オンデマンド**: 出力の分単位で課金
  - HD（1080p、720p）: 約$0.03/分
  - SD（480p、360p）: 約$0.015/分

- **リザーブド料金**: 12ヶ月コミットメントで割引
  - 大量処理で最大40%節約

### コスト削減のヒント

1. **適切なビットレートを使用** - 過度なエンコードを避ける
2. **不要な品質レベルをスキップ** - 必要でなければ1080pを削除
3. **セグメント期間を最適化** - 長いセグメント = ファイル数削減
4. **スポット料金を使用**（カスタムキュー使用時）
5. **CloudWatchで監視** - 請求アラートを設定

## 監視

### CloudWatchメトリクス

以下のメトリクスを監視:
- `Jobs Completed`（完了ジョブ数）
- `Jobs Errored`（エラージョブ数）
- `Audio/Video Output Duration`（音声/動画出力時間）
- `Queue Size`（キューサイズ）

### アラートの設定

```bash
aws cloudwatch put-metric-alarm \
  --alarm-name mediaconvert-errors \
  --alarm-description "MediaConvertエラーのアラート" \
  --metric-name JobsErrored \
  --namespace AWS/MediaConvert \
  --statistic Sum \
  --period 300 \
  --threshold 1 \
  --comparison-operator GreaterThanThreshold
```

## セキュリティのベストプラクティス

1. **最小権限のIAMロールを使用** - 必要な権限のみを付与
2. **S3バケットのバージョニングを有効化** - 誤削除を防止
3. **S3バケットを暗号化** - SSE-S3またはSSE-KMSを使用
4. **VPCエンドポイントを使用** - プライベート通信用（オプション）
5. **認証情報を定期的にローテーション** - 長期キーではなくIAMロールを使用

## 次のステップ

セットアップ完了後:

1. ✅ エンドツーエンドの動画処理をテスト
2. → Week 3に進む: CloudFront CDNセットアップ
3. → アダプティブビットレート付きHLSプレイヤーを実装
4. → セキュアなコンテンツ配信用に署名付きURLを追加

## リソース

- [AWS MediaConvert ドキュメント](https://docs.aws.amazon.com/mediaconvert/)
- [HLS仕様](https://datatracker.ietf.org/doc/html/rfc8216)
- [AWS MediaConvert 料金](https://aws.amazon.com/mediaconvert/pricing/)
- [IAM ベストプラクティス](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
