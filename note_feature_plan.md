# 📝 ノート機能 設計プラン（SSS ONLINE 差別化機能）

**作成日**: 2026-06-17
**ステータス**: 📋 計画段階
**優先度**: ⭐⭐⭐ 超重要（プロダクトの差別化ポイント）
**対応プラットフォーム**: Web（PC / モバイル）

---

## 0. このドキュメントの目的

SSS ONLINE における **「強いノート機能」** の要件定義、DB 設計、API 設計、UI 設計、実装フェーズを一気通貫でまとめる。
単なるメモ帳ではなく、**「動画タイムスタンプ連携 × 全文検索 × 学習導線」** を中心に据えた、教育プラットフォームならではのノート体験を実現する。

---

## 1. 機能概要

### 1.1 解決したい課題
- 学生は動画を観ながら「ここ重要」「ここわからない」を残したいが、紙ノートだと**該当シーンに戻れない**。
- 講義後に復習しようとしても、**どこで何を学んだか検索できない**。
- 既存 LMS のノートは「フリーテキスト一枚」だけで、動画教材との相互作用がない。

### 1.2 差別化ポイント（コア体験）
1. **動画タイムスタンプ連携ノート**
   - 動画を観ながらワンクリックで「現在再生時刻 + メモ」を保存。
   - ノート上の `12:31` をクリック → プレイヤーが該当シーンへジャンプ＆再生。
2. **横断検索（マイノート全文検索）**
   - キーワード（例：「微分」「AWS」「リスナーモード」）でユーザーが書いた全ノートを横断検索。
   - ヒット結果から、該当講義の該当シーンに直接ジャンプ。

### 1.3 スコープ外（v1 では作らない）
- 他ユーザーとのノート共有 / コラボ編集
- リッチテキスト（画像貼り付け、図形描画）
- タグ機能（フェーズが進んで需要が見えてから検討）
- AI 要約・自動タグ付け（→ v2 以降の拡張）
- PDF への直接アノテーション（v2 で検討）

---

## 2. ユーザーストーリー

| # | ロール | ストーリー | 完了条件 |
|---|--------|-----------|----------|
| US-01 | 学生 | 動画再生中に「現在時刻 + メモ本文」を素早く保存したい | プレイヤー横のノートパネルから 1 クリックでタイムスタンプ付きノートが作れる |
| US-02 | 学生 | 後で読み直したノートのタイムスタンプから動画の該当箇所に飛びたい | ノート上の時刻チップをクリックすると、同じプレイヤーが該当 sec へ seek する |
| US-03 | 学生 | 講義内のノートを時系列でタイムライン表示したい | 該当講義のノートが時刻昇順で一覧表示される |
| US-04 | 学生 | 「微分」「AWS」などのキーワードで全マイノートを横断検索したい | 検索結果に [講義名 / 時刻チップ / 抜粋] が並び、クリックで該当講義に遷移 |
| US-05 | 学生 | ノートを編集 / 削除したい | 自分のノートのみ編集・削除 API が動く |
| US-06 | 学生 | PDF/Quiz 講義にも単純ノート（タイムスタンプなし）を残せる | `videoPositionSeconds` が NULL のノートが保存できる |

---

## 3. データモデル設計（MySQL / PascalCase）

### 3.1 新規テーブル：`Note`

ユーザーが書いた 1 件のノートを表すルートテーブル。

| カラム | 型 | NULL | 説明 |
|--------|----|------|------|
| `NoteId` | BIGINT AUTO_INCREMENT | NO | 主キー（内部用） |
| `NoteKey` | CHAR(36) UNIQUE | NO | UUID（API / URL で公開する識別子） |
| `UserId` | BIGINT | NO | 所有ユーザー（FK → `User.UserId`） |
| `LectureId` | BIGINT | NO | 紐付く講義（FK → `Lecture.LectureId`） |
| `CourseId` | BIGINT | NO | 紐付くコース（非正規化、検索の絞り込み高速化用） |
| `VideoPositionSeconds` | INT | YES | 動画の何秒地点か（PDF/Quiz の場合 NULL） |
| `Body` | VARCHAR(500) | NO | ノート本文（プレーンテキスト、max 500 文字） |
| `Color` | VARCHAR(16) | YES | ハイライト色キー（`yellow` / `red` / `blue` ...） |
| `CreatedDate` | DATETIME | NO | 作成日時 |
| `UpdatedDate` | DATETIME | YES | 更新日時 |

**インデックス**:
- `idx_note_user_lecture (UserId, LectureId, VideoPositionSeconds)` — 講義内タイムライン用
- `idx_note_user_course (UserId, CourseId)` — コース横断一覧用
- `idx_note_user_updated (UserId, UpdatedDate DESC)` — 最近のノート用
- **FULLTEXT INDEX `ft_note_body (Body)`** — 全文検索用（MySQL 8.0 / InnoDB の `WITH PARSER ngram` を採用し日本語 2-gram 検索）

### 3.2 検索方針

| 規模 | 採用方式 | 理由 |
|------|----------|------|
| v1（〜10万ノート） | **MySQL FULLTEXT + ngram parser** | 追加インフラ不要、運用コストゼロ |
| v2（〜100万ノート） | OpenSearch / Meilisearch への置き換え検討 | ハイライト精度・スコアリング向上 |

検索クエリ例（バックエンド側）:
```sql
SELECT NoteKey, Body, VideoPositionSeconds, LectureId
FROM Note
WHERE UserId = :user_id
  AND MATCH(Body) AGAINST(:keyword IN BOOLEAN MODE)
ORDER BY UpdatedDate DESC
LIMIT 50;
```

---

## 4. バックエンド設計（FastAPI）

### 4.1 ファイル構成（新規作成）

```
backend/
  models/
    note.py                 # Note SQLAlchemy モデル + CamelModel スキーマ
  crud/
    note_crud.py            # CRUD + 検索クエリ
  routers/
    student_notes.py        # /api/v1/student/notes 配下のエンドポイント
  migrations/versions/
    xxxx_add_note_table.py  # alembic マイグレーション
  tests/
    test_note_crud.py
    test_student_notes_api.py
```

### 4.2 Pydantic スキーマ（CamelModel）

```python
# models/note.py (抜粋イメージ)

class NoteCreate(CamelModel):
    lecture_key: str
    video_position_seconds: Optional[int] = Field(None, ge=0)
    body: str = Field(..., min_length=1, max_length=500)
    color: Optional[str] = None

class NoteUpdate(CamelModel):
    body: Optional[str] = Field(None, min_length=1, max_length=500)
    video_position_seconds: Optional[int] = None
    color: Optional[str] = None

class NoteResponse(CamelModel):
    note_key: str
    lecture_key: str
    course_key: str
    lecture_title: str           # 検索結果表示用に JOIN で含める
    video_position_seconds: Optional[int]
    body: str
    color: Optional[str]
    created_date: datetime
    updated_date: Optional[datetime]

class NoteSearchResponse(CamelModel):
    total: int
    notes: List[NoteResponse]
    keyword: str
```

### 4.3 API エンドポイント一覧

すべて `student_notes.py` 配下、`auth_middleware` によるログインユーザー必須。

| メソッド | パス | 用途 | 主なクエリ/ボディ |
|----------|------|------|------|
| `POST`   | `/api/v1/student/notes` | ノート新規作成 | body: `NoteCreate` |
| `GET`    | `/api/v1/student/notes` | マイノート一覧（全コース横断） | `?courseKey=&lectureKey=&limit=&offset=` |
| `GET`    | `/api/v1/student/notes/search` | **全文検索** | `?keyword=微分&courseKey=&limit=&offset=` |
| `GET`    | `/api/v1/student/notes/{noteKey}` | 単体取得 | — |
| `PATCH`  | `/api/v1/student/notes/{noteKey}` | 編集（本文・色） | body: `NoteUpdate` |
| `DELETE` | `/api/v1/student/notes/{noteKey}` | 削除 | — |
| `GET`    | `/api/v1/student/lectures/{lectureKey}/notes` | 講義タイムライン取得（時刻昇順） | — |

**権限ルール**：
- すべて `request.state.user_id` で `Note.UserId` を必ずフィルタ。**他ユーザーのノートは参照不可**。
- `noteKey` が存在しない / 他人のものなら `404 Not Found`（存在情報を漏らさない）。

### 4.4 セキュリティ考慮（OWASP）
- **入力検証**: 本文最大 500 文字を Pydantic で強制。
- **XSS**: バックエンドはプレーンテキストのみ保存。フロントで描画する際は React の自動エスケープに任せ、HTML を生成しない。
- **IDOR**: すべてのクエリで `UserId` を WHERE 条件に必ず含める（CRUD レイヤで共通化）。
- **N+1**: 一覧取得時は `Lecture` / `Course` を `selectinload` か明示 JOIN で取る。
- **検索 DoS**: `keyword` を min_length=1, max_length=100。`LIMIT` 上限 100 を強制。
- **レート制限（v2 候補）**: `/notes/search` に IP+ユーザー単位の rate limit を検討。

---

## 5. フロントエンド設計（React / TypeScript / Tailwind）

### 5.1 ファイル構成（新規作成）

```
frontend/src/
  types/notes/
    index.ts                       # Note, NoteCreate, NoteUpdate, NoteSearchResult
  api/
    studentNoteApi.ts              # CRUD + search の fetch ラッパ
  components/student/note/
    NotePanel.tsx                  # 講義ページ右側に出すノートパネル（PC）
    NotePanelMobile.tsx            # モバイル: ボトムシート/タブで出す
    NoteEditor.tsx                 # 入力フォーム（タイムスタンプ取得ボタン付き）
    NoteTimelineItem.tsx           # 1 件分のカード（時刻チップ + 本文）
    TimestampChip.tsx              # 12:31 等の時刻チップ（クリックで seek）
  pages/student/
    StudentNotesSearch.tsx         # マイノート横断検索ページ
  utils/
    formatSeconds.ts               # 753 → "12:33" 変換
```

### 5.2 講義ページとの統合

`pages/student/StudentLecture.tsx` 既存レイアウトに **第三カラム / モバイルタブ** として追加。
プレイヤーインスタンス（`HlsVideoPlayer`）と `NotePanel` 間で**現在再生秒数 / seek 関数を共有**する必要があるため、以下を実装：

1. `HlsVideoPlayer` から `onTimeUpdate(currentSeconds: number)` を `props` として親に通知。
2. 親（`StudentLecture`）に `playerRef` を持たせ、`seekTo(seconds: number)` を `NotePanel` に渡す。
3. 「ここをメモ」ボタン押下時に、現在の `currentSeconds` を `NoteEditor` 初期値に注入。

> 既存の `HlsVideoPlayer.tsx` はプロップ拡張のみ（破壊的変更なし）に留める。

### 5.3 主要 UI フロー

#### A. 動画視聴中のノート作成
```
[再生中] → [📝 ここをメモ] クリック
   → ノートパネルにエディタ展開 (current=12:31 が自動セット)
   → 本文入力 → [保存] (Ctrl+Enter)
   → 楽観的更新でタイムラインに即追加 + 成功 toast
```

#### B. ノートから動画ジャンプ
```
[タイムラインカードの "12:31" チップ] → クリック
   → playerRef.current.seekTo(751); player.play();
   → カード自身を一瞬ハイライト（視覚フィードバック）
```

#### C. 横断検索（マイノート検索ページ）
```
/student/notes 画面
   ├── 検索バー（debounce 300ms）
   ├── フィルタ: コース / 期間
   └── 結果カード: [コース名 > 講義名] [12:31] 本文抜粋（ヒット語をハイライト）
       → カードクリック → /student/course/{courseKey}/{lectureKey}?t=751
```

クエリパラメータ `?t=751` を `StudentLecture` 側で受け取り、初期 seek を実行する。

### 5.4 UI コンポーネント仕様

| コンポーネント | 主な責務 | 主要 props |
|----------------|---------|-----------|
| `NotePanel` | 講義内ノートのタイムライン + エディタ表示 | `lectureKey`, `courseKey`, `currentSeconds`, `onSeek` |
| `NoteEditor` | 新規/編集フォーム（タイムスタンプ取得ボタン） | `initialSeconds`, `initialBody`, `onSubmit`, `onCancel` |
| `NoteTimelineItem` | 時刻チップ + 本文 + 編集/削除メニュー | `note`, `onSeek`, `onEdit`, `onDelete` |
| `TimestampChip` | `formatSeconds()` で `M:SS` 表示、クリックで `onSeek(sec)` | `seconds`, `onClick` |
| `StudentNotesSearch` | 横断検索ページ | （ルーティング経由） |

### 5.5 スタイル / アクセシビリティ
- Tailwind ユーティリティクラスのみ使用、インラインスタイル禁止。
- アイコンは `lucide-react`（`StickyNote`, `Search`, `Clock`, `Trash2`, `Pencil`）。
- 通知は `react-toastify`（保存/削除の成功・失敗）。
- キーボードショートカット:
  - `N` キー → ノートエディタフォーカス
  - `Ctrl/Cmd + Enter` → 保存
  - `Esc` → エディタを閉じる
- スクリーンリーダー対応: 時刻チップに `aria-label="12分31秒へ移動"`。

---

## 6. 実装フェーズ（推奨スプリント分割）

### Phase 1: コア基盤（最小で価値が出る MVP）
**ゴール**: 動画タイムスタンプ付きノートの作成・一覧・編集・削除がブラウザで動く。

- [ ] DB マイグレーション（`Note` テーブルのみ、FULLTEXT インデックスも同時投入）
- [ ] `models/note.py`（SQLAlchemy + CamelModel）
- [ ] `crud/note_crud.py`（CRUD + 講義内タイムライン取得）
- [ ] `routers/student_notes.py`（POST / GET 一覧 / GET 単体 / PATCH / DELETE / 講義タイムライン）
- [ ] `tests/test_note_crud.py`, `tests/test_student_notes_api.py`
- [ ] FE: `types/notes`, `studentNoteApi.ts`, `formatSeconds.ts`
- [ ] FE: `NotePanel` + `NoteEditor` + `NoteTimelineItem` + `TimestampChip`
- [ ] FE: `HlsVideoPlayer` の seek/onTimeUpdate プロップ拡張
- [ ] FE: `StudentLecture.tsx` にノートパネル統合（PC レイアウト先行）

### Phase 2: 検索体験
**ゴール**: 「微分」「AWS」と打てば、自分の全ノートが横断検索できる。

- [ ] BE: `/api/v1/student/notes/search` 実装（MySQL FULLTEXT + ngram parser）
- [ ] BE: 検索結果に `Lecture.Title`, `Course.Title` を JOIN で含める
- [ ] FE: `pages/student/StudentNotesSearch.tsx`（検索バー + 結果カード + ハイライト表示）
- [ ] FE: ルーティング `/student/notes` 追加（`routes.tsx` に登録）
- [ ] FE: `StudentLecture` で `?t=` クエリを受け取り初期 seek

### Phase 3: モバイル最適化
**ゴール**: 学習中ずっと使いたくなる UX に磨く。

- [ ] FE: `NotePanelMobile`（ボトムシート / タブ統合）
- [ ] FE: 検索ページのフィルタ UI（コース・期間）

### Phase 4 (将来 / v2 候補)
- [ ] タグ機能（フェーズが進んで需要が見えてから検討）
- [ ] ノートを軸にした「今日の復習」レコメンド
- [ ] AI 要約（講義全体ノート → 要点 3 行）
- [ ] PDF 講義の座標アノテーション
- [ ] OpenSearch への移行（規模拡大時）
- [ ] ノート共有 / コラボ機能

---

## 7. 受け入れ基準（Definition of Done / MVP 完了条件）

- [ ] 動画再生中に「ここをメモ」ボタンを押すと、現在時刻が秒単位で正しくノートに保存される
- [ ] 保存したノートのタイムスタンプチップをクリックすると、プレイヤーが ±1 秒以内に seek され、自動再生する
- [ ] 自分以外のユーザーのノートは API レベルで一切返さない（テストでカバー）
- [ ] 500 文字を超える本文はバリデーションエラーになる
- [ ] 「微分」のように日本語 2 文字でも全文検索がヒットする（ngram parser 有効化を確認）
- [ ] PC / モバイルどちらでもノートパネルが操作可能
- [ ] バックエンドのテストカバレッジ: `note_crud.py` 80% 以上
- [ ] 失敗時は `react-toastify` で日本語のエラーメッセージが出る

---

## 8. 未決事項 / 要相談

| 項目 | 選択肢 | 推奨 |
|------|--------|------|
| 本文最大長 | 200 / 500 / 1000 | **500**（短いメモ用途に特化） |
| 検索エンジン | MySQL FULLTEXT / OpenSearch / Meilisearch | v1 は **MySQL ngram** で十分 |
| リッチテキスト | プレーン / Markdown / WYSIWYG | v1 は **プレーン**、v2 で Markdown 検討 |
| ノート公開（クラス内共有） | しない / 講師のみ閲覧 / クラス全体 | v1 は**しない**（学習はまず個人のもの） |

---

## 9. 参考：既存コードベースとの整合

- DB 命名: PascalCase（`Note.NoteId`, `Note.NoteKey`）→ 既存 `Lecture`, `UserLecture` と一致。
- BE モデル: `CamelModel` 継承で camelCase レスポンス → 既存 `LectureResponse`, `UserLectureStatusUpdate` と一致。
- API パス: `/api/v1/student/...` プレフィックス → 既存 `student_lectures.py` と一致。
- 認証: `middleware/auth_middleware.py` の `request.state.user_id` を活用 → 既存パターン踏襲。
- 動画統合: 既存 `HlsVideoPlayer` を破壊せず、props 追加のみで連携。

---

**次のアクション**: Phase 1 のチケットを Issue 化し、まず DB マイグレーション + バックエンド CRUD から着手する。
