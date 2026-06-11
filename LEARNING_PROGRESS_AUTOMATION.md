# 学習進捗自動化 実装コンテキスト

**作成日**: 2026-06-09  
**優先度**: 最優先  
**目的**: 「学習済みボタン」を動画視聴率トラッキング・自動完了・途中再開機能で強化し、教育プラットフォームのUXを向上

---

## 📋 要件まとめ

### 基本要件
1. **動画視聴率トラッキング**
   - 視聴秒数（`watchTimeSeconds`）を記録
   - 視聴率（`progressPercentage`）を記録
   - ドロップオフ位置（離脱した位置）を記録

2. **自動学習完了**
   - 動画 90% 以上視聴 → ステータス自動更新（`COMPLETED`）
   - PDF 最終ページ到達 → ステータス自動更新
   - 手動「完了としてマーク」ボタンは残す（選択肢として）

3. **途中再開（Netflix 的な UX）**
   - ダッシュボードに「学習中の講義」セクション（既存）
   - 講義ページ読み込み時に前回の視聴位置から自動ジャンプ
   - 「前回の続きから見る」ボタンを追加オプション（UIは最小限）

4. **再視聴トラッキング**
   - 再視聴回数をカウント（`reviewCount`）
   - 最後の再視聴日時を記録（`lastReviewedDate`）

### UI 要件
- バックエンドで詳細記録
- **UI は最小限**（ボタン表示のみ、進捗バーなしで初版）
- トースト通知: 「自動完了しました」

---

## 🗄️ データベーススキーマ

### UserLecture テーブル拡張

**現在のカラム**:
```python
user_lecture_id: Mapped[int]  # PK, BigInteger
user_id: Mapped[Optional[int]]  # FK -> User.Id
course_id: Mapped[Optional[int]]  # FK -> Course.CourseId
lecture_id: Mapped[Optional[int]]  # FK -> Lecture.LectureId
status: Mapped[UserLectureStatus]  # Enum: IN_PROGRESS, COMPLETED
created_date: Mapped[datetime]
updated_date: Mapped[Optional[datetime]]
```

**追加カラム** (新規):
```python
watch_time_seconds: Mapped[int] = mapped_column(
    "WatchTimeSeconds", Integer, default=0, nullable=False
)
progress_percentage: Mapped[Decimal] = mapped_column(
    "ProgressPercentage", Numeric(5, 2), default=Decimal("0.00"), nullable=False
)
review_count: Mapped[int] = mapped_column(
    "ReviewCount", Integer, default=0, nullable=False
)
last_reviewed_date: Mapped[Optional[datetime]] = mapped_column(
    "LastReviewedDate", DateTime(timezone=True), nullable=True
)
total_watch_duration_seconds: Mapped[int] = mapped_column(
    "TotalWatchDurationSeconds", Integer, default=0, nullable=False
)
```

**マイグレーション SQL** (Alembic が生成):
```sql
ALTER TABLE UserLecture ADD COLUMN WatchTimeSeconds INT DEFAULT 0 NOT NULL;
ALTER TABLE UserLecture ADD COLUMN ProgressPercentage DECIMAL(5,2) DEFAULT 0.00 NOT NULL;
ALTER TABLE UserLecture ADD COLUMN ReviewCount INT DEFAULT 0 NOT NULL;
ALTER TABLE UserLecture ADD COLUMN LastReviewedDate DATETIME NULL;
ALTER TABLE UserLecture ADD COLUMN TotalWatchDurationSeconds INT DEFAULT 0 NOT NULL;
```

---

## 🔌 API 仕様

### 1. GET `/student/lectures/{lectureKey}` (既存エンドポイント修正)

**Request**:
```
GET /student/lectures/abc-123?courseKey=course-key
```

**Response** (修正後):
```json
{
  "lectureKey": "abc-123",
  "title": "動画1: イントロダクション",
  "kind": 1,
  "courseKey": "course-key",
  "url": "https://...",
  "status": "IN_PROGRESS",
  "lastWatchedPosition": 1230,  // 新規: 秒数
  "lastWatchedProgressPercentage": 45.5,  // 新規: %
  "videoProcessingStatus": "COMPLETED"
}
```

---

### 2. POST `/student/lectures/{lectureKey}/progress` (新規)

**目的**: 動画再生中に定期的に進捗を送信（5秒ごと、±2% 変化で）

**Request**:
```json
{
  "watchTimeSeconds": 1230,
  "progressPercentage": 45.5
}
```

**Response**:
```json
{
  "status": "IN_PROGRESS",
  "isAutoCompleted": false
}
```

OR (90% 到達時):
```json
{
  "status": "COMPLETED",
  "isAutoCompleted": true
}
```

**バックエンド実装ロジック**:
1. 現在の `UserLecture` を取得（なければ作成）
2. `progressPercentage >= 90` → status = `COMPLETED`, `isAutoCompleted = true`
3. 前回の `progressPercentage` < 現在の `progressPercentage` → `reviewCount += 1`, `lastReviewedDate = now()`
4. `totalWatchDurationSeconds += (現在のwatchTimeSeconds - 前回のwatchTimeSeconds)`
5. `watchTimeSeconds`, `progressPercentage`, `updatedDate` 更新
6. コミット & レスポンス

**HTTP Status**:
- `200 OK`: 正常
- `401 Unauthorized`: 未認証
- `404 Not Found`: 講義が見つからない

---

### 3. GET `/student/lectures/{lectureKey}/progress` (新規)

**目的**: ページロード時に前回の視聴位置を取得

**Request**:
```
GET /student/lectures/abc-123/progress
```

**Response**:
```json
{
  "watchTimeSeconds": 1230,
  "progressPercentage": 45.5,
  "reviewCount": 2,
  "lastReviewedDate": "2026-06-08T14:30:00Z",
  "status": "IN_PROGRESS",
  "totalWatchDurationSeconds": 3600
}
```

**HTTP Status**:
- `200 OK`: 正常
- `401 Unauthorized`: 未認証
- `404 Not Found`: 講義が見つからない

---

### 4. POST `/student/lectures/{lectureKey}/document-progress` (新規)

**目的**: PDF/ドキュメント最終ページ到達を通知

**Request**:
```json
{
  "pageNumber": 50,
  "totalPages": 50
}
```

**Response**:
```json
{
  "status": "COMPLETED",
  "isAutoCompleted": true
}
```

**バックエンド実装ロジック**:
1. `pageNumber >= totalPages` → status = `COMPLETED`
2. `progressPercentage = 100.0` で記録（ドキュメントはタイムベースではなくページベース）
3. レスポンス

---

## 🛠️ 実装フェーズ

### Phase 1: データベース設計 ✓ (計画完了)

**ファイル**: 
- `backend/models/user_lecture.py` (修正)

**作業内容**:
- `UserLecture` クラスに 5 つの新カラム追加
- Pydantic 関連モデル更新（`UserLectureStatusUpdate`, `StudentLectureResponse` など）

---

### Phase 2: Alembic マイグレーション作成

**ファイル**:
- `backend/migrations/versions/{timestamp}_add_lecture_progress_tracking.py` (新規)

**コマンド**:
```bash
cd backend
alembic revision --autogenerate -m "add_lecture_progress_tracking"
# または手動で新規ファイル作成
```

**チェック**: マイグレーション実行可能か確認
```bash
pytest backend/tests/  # 既存テスト実行（DBリセット確認）
```

---

### Phase 3: バックエンド CRUD ロジック

**ファイル**: 
- `backend/crud/user_lecture_crud.py` (新メソッド追加)

**新メソッド**:
```python
def update_user_lecture_progress(
    db: Session,
    user_id: int,
    lecture_id: int,
    watch_time_seconds: int,
    progress_percentage: float,
) -> tuple[UserLecture, bool]:  # (user_lecture, is_auto_completed)
    """進捗を記録し、90% 到達なら自動完了"""
    
    user_lecture = (
        db.query(UserLecture)
        .filter(
            UserLecture.user_id == user_id,
            UserLecture.lecture_id == lecture_id
        )
        .first()
    )
    
    is_auto_completed = False
    prev_percentage = user_lecture.progress_percentage if user_lecture else Decimal("0")
    
    if user_lecture is None:
        user_lecture = UserLecture(
            user_id=user_id,
            lecture_id=lecture_id,
            course_id=course_id,  # 親から取得
            status=UserLectureStatus.IN_PROGRESS,
            watch_time_seconds=watch_time_seconds,
            progress_percentage=Decimal(str(progress_percentage)),
            review_count=0,
        )
        db.add(user_lecture)
    else:
        # 再視聴判定: 前回より % が上がった → 新規視聴セッション
        if Decimal(str(progress_percentage)) > prev_percentage:
            user_lecture.review_count += 1
            user_lecture.last_reviewed_date = datetime.now(timezone.utc)
        
        # 総視聴時間追加
        if watch_time_seconds > user_lecture.watch_time_seconds:
            delta = watch_time_seconds - user_lecture.watch_time_seconds
            user_lecture.total_watch_duration_seconds += delta
        
        user_lecture.watch_time_seconds = watch_time_seconds
        user_lecture.progress_percentage = Decimal(str(progress_percentage))
    
    # 90% 自動完了
    if progress_percentage >= 90:
        user_lecture.status = UserLectureStatus.COMPLETED
        is_auto_completed = True
    
    user_lecture.updated_date = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user_lecture)
    
    return user_lecture, is_auto_completed
```

---

### Phase 4: バックエンド API エンドポイント

**ファイル**: 
- `backend/routers/student_lectures.py` (修正 + 新エンドポイント追加)

**追加エンドポイント**:

#### 4.1 POST `/student/lectures/{lectureKey}/progress`
```python
@router.post("/{lecture_key}/progress", response_model=dict)
def update_lecture_progress(
    lecture_key: str,
    payload: LectureProgressUpdate,  # watchTimeSeconds, progressPercentage
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """動画再生進捗を記録"""
    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)
    
    user_lecture, is_auto_completed = user_lecture_crud.update_user_lecture_progress(
        db=db,
        user_id=current_user.id,
        lecture_id=lecture.id,
        watch_time_seconds=payload.watch_time_seconds,
        progress_percentage=payload.progress_percentage,
    )
    
    return {
        "status": user_lecture.status.value,
        "isAutoCompleted": is_auto_completed,
    }
```

#### 4.2 GET `/student/lectures/{lectureKey}/progress`
```python
@router.get("/{lecture_key}/progress", response_model=dict)
def get_lecture_progress(
    lecture_key: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """進捗情報を取得（初期ロード用）"""
    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)
    
    user_lecture = (
        db.query(UserLecture)
        .filter(
            UserLecture.user_id == current_user.id,
            UserLecture.lecture_id == lecture.id
        )
        .first()
    )
    
    if not user_lecture:
        return {
            "watchTimeSeconds": 0,
            "progressPercentage": 0,
            "reviewCount": 0,
            "lastReviewedDate": None,
            "status": None,
            "totalWatchDurationSeconds": 0,
        }
    
    return {
        "watchTimeSeconds": user_lecture.watch_time_seconds,
        "progressPercentage": float(user_lecture.progress_percentage),
        "reviewCount": user_lecture.review_count,
        "lastReviewedDate": user_lecture.last_reviewed_date,
        "status": user_lecture.status.value,
        "totalWatchDurationSeconds": user_lecture.total_watch_duration_seconds,
    }
```

#### 4.3 POST `/student/lectures/{lectureKey}/document-progress`
```python
@router.post("/{lecture_key}/document-progress", response_model=dict)
def update_document_progress(
    lecture_key: str,
    payload: DocumentProgressUpdate,  # pageNumber, totalPages
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """ドキュメント最終ページ到達で自動完了"""
    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)
    
    is_auto_completed = False
    if payload.page_number >= payload.total_pages:
        # 最終ページ到達 → 自動完了
        user_lecture, is_auto_completed = user_lecture_crud.update_user_lecture_progress(
            db=db,
            user_id=current_user.id,
            lecture_id=lecture.id,
            watch_time_seconds=0,
            progress_percentage=100.0,  # ドキュメントは100%
        )
    
    return {
        "status": user_lecture.status.value if user_lecture else None,
        "isAutoCompleted": is_auto_completed,
    }
```

#### 4.4 GET `/student/lectures/{lectureKey}` (修正)
```python
# 既存の _build_lecture_response() を修正
def _build_lecture_response(
    db: Session,
    lecture: Lecture,
    course_key_map: dict[int, str] | None = None,
    lecture_key_map: dict[int, str] | None = None,
    lecture_status_map: dict[int, UserLectureStatus] | None = None,
    processing_status_map: dict[int, ProcessingStatus] | None = None,
    lecture_progress_map: dict[int, dict] | None = None,  # 新規: 進捗情報
) -> StudentLectureResponse:
    # ... 既存コード ...
    
    last_watched_position = None
    last_watched_progress_percentage = None
    if lecture_progress_map and lecture.id in lecture_progress_map:
        progress = lecture_progress_map[lecture.id]
        last_watched_position = progress.get("watchTimeSeconds")
        last_watched_progress_percentage = progress.get("progressPercentage")
    
    return StudentLectureResponse(
        # ... 既存フィールド ...
        last_watched_position=last_watched_position,
        last_watched_progress_percentage=last_watched_progress_percentage,
    )
```

---

### Phase 5: Pydantic スキーマ

**ファイル**: 
- `backend/models/user_lecture.py` (新スキーマ追加)

```python
class LectureProgressUpdate(CamelModel):
    watch_time_seconds: int
    progress_percentage: float

class DocumentProgressUpdate(CamelModel):
    page_number: int
    total_pages: int

class StudentLectureResponse(LectureResponse):
    status: Optional[UserLectureStatus] = None
    last_watched_position: Optional[int] = None  # 新規: 秒数
    last_watched_progress_percentage: Optional[float] = None  # 新規: %
```

---

### Phase 6: フロントエンド API 関数

**ファイル**: 
- `frontend/src/api/studentLectureApi.ts` (新関数追加)

```typescript
export const postLectureProgress = async (
    lectureKey: string,
    watchTimeSeconds: number,
    progressPercentage: number,
): Promise<{ status: UserLectureStatus; isAutoCompleted: boolean }> => {
    const response = await apiClient.post(
        endpoints.lectureProgress(lectureKey),
        {
            watchTimeSeconds,
            progressPercentage,
        }
    )
    return response.data
}

export const getLectureProgress = async (
    lectureKey: string,
): Promise<{
    watchTimeSeconds: number
    progressPercentage: number
    reviewCount: number
    lastReviewedDate: string | null
    status: UserLectureStatus | null
    totalWatchDurationSeconds: number
}> => {
    const response = await apiClient.get(
        endpoints.lectureProgress(lectureKey)
    )
    return response.data
}

export const postDocumentProgress = async (
    lectureKey: string,
    pageNumber: number,
    totalPages: number,
): Promise<{ status: UserLectureStatus; isAutoCompleted: boolean }> => {
    const response = await apiClient.post(
        endpoints.documentProgress(lectureKey),
        {
            pageNumber,
            totalPages,
        }
    )
    return response.data
}
```

**ファイル**: 
- `frontend/src/api/endpoints.ts` (修正)

```typescript
export const endpoints = {
    // ... 既存 ...
    lectureProgress: (lectureKey: string) => `/student/lectures/${lectureKey}/progress`,
    documentProgress: (lectureKey: string) => `/student/lectures/${lectureKey}/document-progress`,
}
```

---

### Phase 7: フロントエンド HlsVideoPlayer 拡張

**ファイル**: 
- `frontend/src/components/student/lecture/HlsVideoPlayer.tsx` (修正)

**追加 Props**:
```typescript
type HlsVideoPlayerProps = {
    streamUrl: string
    signingQueryString?: string
    thumbnailUrl?: string
    title: string
    lectureKey?: string  // 新規: 進捗送信用
    initialPosition?: number  // 新規: 再開位置（秒数）
    onAutoComplete?: () => void  // 新規: 90%到達時コールバック
}
```

**実装ロジック**:
```typescript
const HlsVideoPlayer: React.FC<HlsVideoPlayerProps> = ({
    streamUrl,
    signingQueryString,
    thumbnailUrl,
    title,
    lectureKey,
    initialPosition,
    onAutoComplete,
}) => {
    const videoRef = useRef<HTMLVideoElement>(null)
    const hlsRef = useRef<Hls | null>(null)
    const plyrRef = useRef<Plyr | null>(null)
    const lastReportedPercentageRef = useRef<number>(0)
    const reportTimeoutRef = useRef<NodeJS.Timeout | null>(null)

    useEffect(() => {
        const video = videoRef.current
        if (!video || !streamUrl) return

        // ... HLS.js 初期化（既存コード） ...

        // Plyr 初期化後
        hls.on(Hls.Events.MANIFEST_PARSED, () => {
            // ... 既存コード ...
            const player = new Plyr(video, { /* ... */ })
            plyrRef.current = player

            // 初期位置にジャンプ
            if (initialPosition && initialPosition > 0) {
                player.currentTime = initialPosition
            }

            // 進捗送信（throttled）
            player.on("timeupdate", () => {
                const duration = player.duration
                if (!duration || duration <= 0) return

                const currentTime = player.currentTime
                const percentage = (currentTime / duration) * 100

                // ±2% 変化したら送信（throttle）
                if (Math.abs(percentage - lastReportedPercentageRef.current) >= 2) {
                    lastReportedPercentageRef.current = percentage

                    // 前の送信をキャンセル
                    if (reportTimeoutRef.current) {
                        clearTimeout(reportTimeoutRef.current)
                    }

                    // 5秒後に送信（debounce）
                    reportTimeoutRef.current = setTimeout(async () => {
                        if (!lectureKey) return

                        try {
                            const result = await postLectureProgress(
                                lectureKey,
                                Math.floor(currentTime),
                                Math.min(Math.round(percentage * 10) / 10, 100)
                            )

                            // 90% 到達 → トースト + コールバック
                            if (result.isAutoCompleted) {
                                toast.success("講義が自動完了しました！")
                                onAutoComplete?.()
                            }
                        } catch (error) {
                            console.error("Failed to post progress:", error)
                            // 失敗してもプレイ続行
                        }
                    }, 5000)
                }
            })
        })

        return () => {
            if (reportTimeoutRef.current) {
                clearTimeout(reportTimeoutRef.current)
            }
            // ... 既存クリーンアップ ...
        }
    }, [streamUrl, signingQueryString, lectureKey, initialPosition, onAutoComplete])

    return (
        <video
            ref={videoRef}
            className="aspect-video w-full"
            poster={thumbnailUrl}
            title={title}
            playsInline
        />
    )
}
```

---

### Phase 8: フロントエンド StudentLecture ページ修正

**ファイル**: 
- `frontend/src/pages/student/StudentLecture.tsx` (修正)

**新 State**:
```typescript
const [lectureProgress, setLectureProgress] = useState<LectureProgress | null>(null)
const [loadingProgress, setLoadingProgress] = useState(true)
```

**初期ロード時に進捗取得**:
```typescript
useEffect(() => {
    const loadProgress = async () => {
        if (!lectureKey) return
        try {
            const progress = await getLectureProgress(lectureKey)
            setLectureProgress(progress)
        } catch (error) {
            console.error("Failed to load progress:", error)
        } finally {
            setLoadingProgress(false)
        }
    }
    loadProgress()
}, [lectureKey])
```

**HlsVideoPlayer に Props 追加**:
```typescript
<HlsVideoPlayer
    streamUrl={streamUrl}
    signingQueryString={signingQueryString}
    thumbnailUrl={thumbnailUrl}
    title={lecture.title}
    lectureKey={lectureKey}
    initialPosition={lectureProgress?.watchTimeSeconds}  // 新規
    onAutoComplete={() => {  // 新規
        setLecture(prev => {
            if (!prev) return prev
            return { ...prev, status: "COMPLETED" }
        })
    }}
/>
```

---

### Phase 9: フロントエンド PdfSection 修正

**ファイル**: 
- `frontend/src/components/student/lecture/PdfSection.tsx` (修正)

**ページ変更時に自動完了判定**:
```typescript
const handlePageChange = async (pageNum: number, totalPages: number) => {
    setCurrentPage(pageNum)

    // 最終ページ到達 → 自動完了
    if (pageNum >= totalPages && lectureKey) {
        try {
            const result = await postDocumentProgress(lectureKey, pageNum, totalPages)
            if (result.isAutoCompleted) {
                toast.success("ドキュメントが自動完了しました！")
                onAutoComplete?.()
            }
        } catch (error) {
            console.error("Failed to post document progress:", error)
        }
    }
}
```

---

## ✅ テスト計画

### Unit Tests

**ファイル**: `backend/tests/test_user_lecture_progress.py` (新規)

```python
def test_update_lecture_progress_auto_complete_at_90_percent(db):
    """90% 視聴で自動完了"""
    user, course, lecture = setup_test_data(db)
    
    user_lecture, is_auto = user_lecture_crud.update_user_lecture_progress(
        db, user.id, lecture.id, 5400, 90.0
    )
    
    assert user_lecture.status == UserLectureStatus.COMPLETED
    assert is_auto is True

def test_review_count_increment(db):
    """再視聴回数カウント"""
    user, course, lecture = setup_test_data(db)
    
    # 1回目: 50%
    user_lecture, _ = user_lecture_crud.update_user_lecture_progress(
        db, user.id, lecture.id, 3000, 50.0
    )
    assert user_lecture.review_count == 0
    
    # 2回目: 80% (上昇) → 再視聴判定
    user_lecture, _ = user_lecture_crud.update_user_lecture_progress(
        db, user.id, lecture.id, 4800, 80.0
    )
    assert user_lecture.review_count == 1
    assert user_lecture.last_reviewed_date is not None

def test_api_post_progress_endpoint(client, db):
    """POST /student/lectures/{lectureKey}/progress エンドポイント"""
    user, course, lecture = create_auth_user_and_lecture(client, db)
    
    response = client.post(
        f"/student/lectures/{lecture.lecture_key}/progress",
        json={"watchTimeSeconds": 5400, "progressPercentage": 90.0},
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "COMPLETED"
    assert data["isAutoCompleted"] is True

def test_api_document_progress_auto_complete(client, db):
    """POST /student/lectures/{lectureKey}/document-progress で最終ページ自動完了"""
    user, course, lecture = create_auth_user_and_lecture(client, db)
    
    response = client.post(
        f"/student/lectures/{lecture.lecture_key}/document-progress",
        json={"pageNumber": 50, "totalPages": 50},
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["isAutoCompleted"] is True
```

### E2E Tests

**ファイル**: `backend/tests/e2e/test_learning_progress_e2e.py` (新規)

```python
def test_video_watch_and_auto_complete_flow(client, db, test_video_file):
    """動画視聴 → 進捗記録 → 自動完了フロー"""
    # 1. ユーザー作成・認証
    # 2. コース・講義作成
    # 3. 動画アップロード → 処理完了待ち
    # 4. 50% 視聴 → 進捗記録
    # 5. 90% 視聴 → 自動完了確認
    # 6. ダッシュボード → "完了" ステータス確認
    pass

def test_resume_lecture_from_previous_position(client, db):
    """前回の続きから再開"""
    # 1. ユーザーが 45% まで視聴
    # 2. ページリロード
    # 3. GET /progress で lastWatchedPosition 取得
    # 4. プレイヤーが初期位置にジャンプ確認
    pass
```

---

## 📊 実装依存関係図

```
Phase 1: DB Schema
    ↓
Phase 2: Alembic Migration
    ↓
Phase 3: CRUD Logic
    ↓
Phase 4 (並列) → Phase 5: API Endpoints & Pydantic
    ├─ 4.1-4.4: 進捗・ドキュメント進捗・講義取得API
    ↓
Phase 6: Frontend API Functions
    ├─ 進捗送信 / 取得関数
    ↓
Phase 7-9 (並列):
    ├─ Phase 7: HlsVideoPlayer 拡張
    ├─ Phase 8: StudentLecture ページ修正
    └─ Phase 9: PdfSection 修正
    ↓
Phase 10: Unit Tests + E2E Tests
```

---

## 🎯 検証チェックリスト

- [ ] `alembic upgrade head` 実行 → UserLecture テーブルに新カラム追加確認
- [ ] `pytest backend/tests/test_user_lecture_progress.py` → 全テストパス
- [ ] Postman で `POST /student/lectures/{lectureKey}/progress` → `progressPercentage: 91` 送信 → `isAutoCompleted: true` 確認
- [ ] ブラウザで動画再生 → 90% に到達 → トースト表示確認
- [ ] ページリロード → プレイヤーが前回位置から再開確認
- [ ] PDF 最終ページ → 自動完了トースト表示確認
- [ ] ダッシュボード → 「学習中」講義一覧で再開できるか確認
- [ ] `npm test` → E2E テストパス

---

## 📝 関連ファイル一覧

**バックエンド**:
- `backend/models/user_lecture.py` — UserLecture + Pydantic スキーマ
- `backend/crud/user_lecture_crud.py` — `update_user_lecture_progress()` メソッド
- `backend/routers/student_lectures.py` — 4 つのエンドポイント（POST/GET progress, POST document-progress, GET lecture 修正）
- `backend/migrations/versions/{timestamp}_add_lecture_progress_tracking.py` — Alembic マイグレーション
- `backend/tests/test_user_lecture_progress.py` — Unit テスト

**フロントエンド**:
- `frontend/src/api/studentLectureApi.ts` — `postLectureProgress()`, `getLectureProgress()`, `postDocumentProgress()`
- `frontend/src/api/endpoints.ts` — エンドポイント定義追加
- `frontend/src/components/student/lecture/HlsVideoPlayer.tsx` — 自動ジャンプ + throttled 進捗送信
- `frontend/src/pages/student/StudentLecture.tsx` — 初期位置取得 + コンポーネント連携
---

## 🚀 次のステップ

1. **コンテキストの承認** → このファイルをレビュー
2. **Phase 1-2 実装** → DB スキーマ + マイグレーション
3. **Phase 3-6 実装** → バックエンド CRUD + API (4つのエンドポイント) + フロントエンド API
4. **Phase 7-9 実装** → HlsVideoPlayer / StudentLecture / PdfSection
5. **Phase 10 テスト** → ユニット + E2E テスト

---

**作成者**: GitHub Copilot  
**作成日**: 2026-06-09  
**バージョン**: 1.3
