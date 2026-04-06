# 🎨 フロントエンド開発ロードマップ

**プロジェクト**: FastAPI + React 動画学習プラットフォーム
**目標**: 生徒向けUI完成 → 管理画面改善 → デプロイ
**前提**: バックエンドWeek 1-4完了、ローカル環境で開発継続

---

## 📊 現在の状態

### ✅ 完了済み（管理者向けUI）
- ログインページ（JWT認証、ロールベースリダイレクト）
- 生徒管理（一覧・追加・編集・削除）
- コース管理（一覧・追加・編集・削除 + ユーザー割り当て）
- レクチャー管理（一覧・追加・プレビュー）
- マルチパートアップロード（進捗表示・リトライ付き）
- 動画処理ステータス表示（ポーリング・リトライ）
- レイアウト・ヘッダー・パンくずリスト
- 認証ガード（`requireAuth`）

### ❌ 未実装
- 生徒向けページ（コース一覧、レクチャー視聴）
- 生徒用バックエンドAPI（コース・レクチャー取得）
- HLSプレイヤー（アダプティブストリーミング）
- 生徒プロフィール編集ページ
- 管理ダッシュボード

---

## 📅 開発フェーズ

### **Phase 1: 生徒用バックエンドAPI** 🔧

**目標**: 生徒がアクセスできるAPI エンドポイントを追加

#### バックエンド実装:
- [ ] `GET /student/courses` — ログイン生徒の受講コース一覧
  - UserCourseテーブルからコースを取得
  - レクチャー数を含む
- [ ] `GET /student/courses/{course_key}/lectures` — コース内レクチャー一覧
  - 受講権限チェック付き
  - ソート順で返却

#### フロントエンド実装:
- [ ] `types/student.ts` — 生徒用レスポンス型定義
- [ ] `api/studentApi.ts` — 生徒用APIクライアント関数

#### 成果物:
```
backend/
  routers/student_courses.py    (新規)
frontend/
  src/types/student.ts          (新規)
  src/api/studentApi.ts         (新規)
```

---

### **Phase 2: 生徒コース一覧ページ** 📚

**目標**: 生徒がログイン後に受講コースを閲覧可能にする

#### 実装:
- [ ] `StudentCourses.tsx` — コース一覧ページ
  - コースカード表示（タイトル、説明、レクチャー数）
  - クリックでレクチャー一覧へ遷移
  - 受講コースなし時の空状態表示
- [ ] ルート追加: `/student/courses`
- [ ] 認証ガード: `requireAuth` + ロールチェック

#### 成果物:
```
frontend/
  src/pages/student/StudentCourses.tsx  (新規)
  src/routes.tsx                        (更新)
```

---

### **Phase 3: 生徒レクチャー一覧ページ** 📋

**目標**: コース内のレクチャーを一覧表示

#### 実装:
- [ ] `StudentLectures.tsx` — レクチャー一覧ページ
  - レクチャーリスト（タイトル、種別アイコン、ソート順）
  - Video / Document の種別表示
  - クリックでレクチャー視聴ページへ遷移
  - パンくずリスト: コース一覧 > コース名
- [ ] ルート追加: `/student/courses/{courseKey}/lectures`

#### 成果物:
```
frontend/
  src/pages/student/StudentLectures.tsx  (新規)
  src/routes.tsx                         (更新)
```

---

### **Phase 4: HLSプレイヤー + レクチャー視聴ページ** 🎬

**目標**: 生徒が動画をアダプティブストリーミングで視聴可能にする

#### 実装:
- [ ] `hls.js` パッケージインストール
- [ ] `HlsPlayer.tsx` — HLSプレイヤーコンポーネント
  - hls.jsによるアダプティブストリーミング
  - 品質レベル自動/手動切り替え
  - 再生コントロール（再生/一時停止、シーク、音量）
  - エラーハンドリング（ネットワーク切断、メディアエラー）
  - Safari対応（ネイティブHLSサポート使用）
- [ ] `StudentLectureView.tsx` — レクチャー視聴ページ
  - 動画: HLSプレイヤーで視聴
  - ドキュメント: PDFビューア（iframe）
  - パンくずリスト: コース一覧 > コース名 > レクチャー名
  - 署名付きURL取得: `GET /api/v1/courses/{courseKey}/lectures/{lectureKey}/stream`
- [ ] ルート追加: `/student/courses/{courseKey}/lectures/{lectureKey}`

#### 成果物:
```
frontend/
  src/components/HlsPlayer.tsx              (新規)
  src/pages/student/StudentLectureView.tsx   (新規)
  src/routes.tsx                             (更新)
```

---

### **Phase 5: 生徒プロフィール編集ページ** 👤

**目標**: 生徒が自分の情報を閲覧・編集可能にする

#### 実装:
- [ ] `StudentProfile.tsx` — プロフィール編集ページ
  - `GET /users/me` で現在の情報取得
  - `PUT /users/me` で更新
  - react-hook-form使用
  - 編集可能: メールアドレス、パスワード
  - 読み取り専用: ユーザー名、氏名、学校、学年
- [ ] ルート追加: `/student/edit`

#### 成果物:
```
frontend/
  src/pages/student/StudentProfile.tsx  (新規)
  src/routes.tsx                        (更新)
```

---

### **Phase 6: 管理ダッシュボード** 📊

**目標**: 管理者向けダッシュボードを追加

#### 実装:
- [ ] `AdminDashboard.tsx` — ダッシュボードページ
  - 統計カード: 生徒数、コース数、レクチャー数
  - 動画処理ステータスサマリー（保留/処理中/完了/失敗）
  - `GET /admin/video-processing/stats/overview` 使用
- [ ] ルート追加: `/admin` (メインダッシュボード)

#### 成果物:
```
frontend/
  src/pages/admin/AdminDashboard.tsx  (新規)
  src/routes.tsx                      (更新)
```

---

### **Phase 7: UI改善・レスポンシブ対応** ✨

**目標**: 全体的なUI品質の向上

#### 実装:
- [ ] レスポンシブデザイン確認・修正（モバイル対応）
- [ ] ローディングスケルトン追加
- [ ] エラーバウンダリ追加
- [ ] App.css の不要なViteテンプレートスタイル削除
- [ ] アクセシビリティ改善（aria属性、キーボードナビゲーション）

---

## 🎯 フェーズ別マイルストーン

| Phase | 内容 | 依存 |
|-------|------|------|
| **Phase 1** | 生徒用API + 型定義 | なし（最初に実装） |
| **Phase 2** | コース一覧ページ | Phase 1 |
| **Phase 3** | レクチャー一覧ページ | Phase 1 |
| **Phase 4** | HLSプレイヤー + 視聴ページ | Phase 3 |
| **Phase 5** | プロフィール編集 | Phase 1 |
| **Phase 6** | 管理ダッシュボード | なし |
| **Phase 7** | UI改善 | 全Phase完了後 |

**Phase 2, 3, 5, 6は独立して並行可能（Phase 1完了後）**

---

## 📦 技術スタック（フロントエンド）

| ライブラリ | 用途 | 状態 |
|-----------|------|------|
| React 19 | UIフレームワーク | ✅ 導入済み |
| TanStack Router | ルーティング | ✅ 導入済み |
| TanStack React Table | テーブル表示 | ✅ 導入済み |
| Tailwind CSS | スタイリング | ✅ 導入済み |
| react-hook-form | フォーム管理 | ✅ 導入済み |
| react-toastify | 通知表示 | ✅ 導入済み |
| Axios | HTTPクライアント | ✅ 導入済み |
| lucide-react | アイコン | ✅ 導入済み |
| jwt-decode | JWT解析 | ✅ 導入済み |
| **hls.js** | **HLS動画再生** | **📌 Phase 4で追加** |

---

**最終更新**: 2026年4月2日
**次のアクション**: Phase 1 — 生徒用バックエンドAPI作成
