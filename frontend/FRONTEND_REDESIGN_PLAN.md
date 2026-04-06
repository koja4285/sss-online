# Frontend UI Redesign Plan

Based on stitch prototypes: [admin-dashboard.html](stitch/admin-dashboard.html), [student-dashboard.html](stitch/student-dashboard.html), [student-course.html](stitch/student-course.html)

## Decisions

| Decision | Choice |
|----------|--------|
| Icons | Material Symbols Outlined (replace lucide-react) |
| Admin sidebar scope | All admin pages (not just dashboard) |
| Missing backend features | Static placeholder data (no mock APIs, no actions) |
| User images | Initials avatar or generic placeholder |
| Dark mode | Light only for now |

---

## Phase 0: Design System Foundation — [x] DONE

> No dependencies. Prerequisite for everything else.

### 0.1 Tailwind Theme Extension
- [x] Edit `src/index.css` — add MD3 color tokens via Tailwind v4 `@theme` syntax
- Colors: `primary: #00327d`, `primary-container: #0047ab`, `secondary: #006684`, `secondary-container: #00c8fe`, `tertiary: #502f00`, `tertiary-container: #704300`, `surface: #faf8ff`, `surface-container-low: #f3f3fc`, `surface-container: #ededf6`, `surface-container-high: #e7e7f0`, `surface-container-highest: #e2e2eb`, `on-surface: #191b22`, `on-surface-variant: #434653`, `outline: #737784`, `outline-variant: #c3c6d5`, `error: #ba1a1a`, `secondary-fixed: #bee9ff`, `tertiary-fixed: #ffddba`, `primary-fixed: #dae2ff`, `on-primary: #ffffff`, `on-primary-container: #a5bdff`, `on-secondary-container: #005068`, `on-tertiary-container: #ffad47`, `on-tertiary-fixed: #2b1700`, `on-tertiary-fixed-variant: #673d00`, `background: #faf8ff`, `inverse-surface: #2e3037`, `inverse-on-surface: #f0f0f9`, `inverse-primary: #b1c5ff`, `surface-tint: #2559bd`, `error-container: #ffdad6`, `on-error: #ffffff`, `on-error-container: #93000a`, `surface-container-lowest: #ffffff`, `on-secondary: #ffffff`, `on-tertiary: #ffffff`, `secondary-fixed-dim: #68d3ff`, `tertiary-fixed-dim: #ffb866`, `primary-fixed-dim: #b1c5ff`, `on-primary-fixed: #001946`, `on-primary-fixed-variant: #00419e`, `on-secondary-fixed: #001f2a`, `on-secondary-fixed-variant: #004d64`, `surface-dim: #d9d9e2`, `surface-bright: #faf8ff`, `surface-variant: #e2e2eb`, `on-background: #191b22`
- Typography: `font-headline: Manrope`, `font-body: Lexend`, `font-label: Inter`
- Border radius: default `0.25rem`, lg `0.5rem`, xl `0.75rem`

### 0.2 Google Fonts
- [x] Add `<link>` tags for Manrope, Lexend, Inter to `index.html`

### 0.3 Material Symbols Setup
- [x] Add Material Symbols Outlined font link to `index.html`
- [x] Create `src/components/ui/MaterialIcon.tsx` — wraps `<span className="material-symbols-outlined">` with size/fill props
- [x] Add CSS for Material Symbols `font-variation-settings` in `index.css`

### 0.4 Shared Utility Styles
- [x] Add CSS classes in `index.css`: `.glass-nav`, `.ambient-shadow`, `.btn-gradient`

### Verify
- `npm run dev` — fonts render (Manrope, Lexend, Inter), Material Symbols display, custom Tailwind colors resolve in class names

---

## Phase 1: Layout Architecture Refactor — [x] DONE

> Depends on Phase 0.

### 1.1 TopNavBar
- [x] Create `src/components/layout/TopNavBar.tsx`
- Fixed top bar: logo "アカデミック・アトリエ", search input, notification + help + avatar icons
- Glass-morphism: `bg-white/80 backdrop-blur-xl shadow-sm`
- Props: `navLinks` (array of {label, to}), `showSearch`, `variant: 'admin' | 'student'`

### 1.2 AdminSidebar
- [x] Create `src/components/layout/AdminSidebar.tsx`
- Fixed left sidebar (w-64): portal label ("講師ポータル"), nav items, CTA button ("新しいコースを作成"), bottom settings/logout
- Nav items: ダッシュボード → `/admin/dashboard`, コース → `/admin/courses`, 講義 → `/admin/lectures`, 生徒 → `/admin/users`, 分析 → `/admin/analytics` (placeholder)
- Active state highlight using current route

### 1.3 AdminLayout
- [x] Create `src/components/layout/AdminLayout.tsx`
- Composition: TopNavBar (admin) + AdminSidebar + `<main className="ml-64 pt-20 p-8">`

### 1.4 StudentLayout
- [x] Create `src/components/layout/StudentLayout.tsx`
- TopNavBar (student variant with inline tabs: ダッシュボード, コース, ライブラリ) + centered `max-w-7xl` main
- NO sidebar

### 1.5 StudentCourseLayout
- [x] Create `src/components/layout/StudentCourseLayout.tsx`
- TopNavBar + course content sidebar (left, w-80/w-96) + main player area

### 1.6 Route Restructuring
- [x] Refactor `src/routes.tsx` — layout route parents per section
- Added: `/admin/dashboard`, `/admin/analytics`, `/student/dashboard`, `/student/courses`, `/student/library`, `/student/course/$courseKey`
- Updated login redirects: admin → `/admin/dashboard`, student → `/student/dashboard`
- Root route is bare (no component) — login has no layout chrome
- `beforeLoad: requireAuth` applied at layout route level (covers all children)

### 1.7 Migrate Existing Admin Pages
- [x] All 9 admin pages work inside AdminLayout (no changes needed — route paths unchanged)
- lucide-react icons in admin pages deferred to Phase 2+ (only in AdminLectureAdd, AdminLecturePreview)

### 1.8 Remove Legacy Components
- [x] Deleted: `AdminHeader.tsx`, `StudentHeader.tsx`, `BaseHeader.tsx`, `Breadcrumb.tsx`, `Layout.tsx`, `rootRoute.tsx`

### Verify
- [x] `npx vite build` passes (1784 modules, 3s)
- [x] `npx tsc -b --noEmit` passes
- [x] Login page has no layout chrome (bare root route)
- [x] No broken imports

---

## Phase 2: Admin Dashboard Page — [x] DONE

> Depends on Phase 1.

### 2.1 Dashboard Page
- [x] Create `src/pages/admin/AdminDashboard.tsx` at route `/admin/dashboard`
- [x] Wired into `routes.tsx` (replaced placeholder)
- [x] Removed all placeholder values (12%, +48, 3件の下書き, 4.92, 842件のレビューから, fake time labels, online/offline)

### 2.2 Sections
1. **Welcome header** — [x] "おかえりなさい、{realName}" from decoded JWT + generic subtitle (no fake stats)
2. **Stat cards** (3 cards, 12-col grid, 4 cols each):
   - [x] 総学生数 — from `GET /admin/users` count (role=2 filtered) — **REAL DATA**
   - [x] 作成済みコース — from `GET /admin/courses` count — **REAL DATA**
   - [x] 平均コース評価 — shows "—" (needs rating system backend)
3. **Course progress chart** (8 cols) — [x] Shows empty state "進捗データは準備中です" (needs progress tracking backend)
4. **Quick actions** (4 cols) — [x] 3 buttons:
   - 新規学生を追加 → `/admin/user/add`
   - 講義の管理 → `/admin/courses`
   - レポートの書き出し → **disabled placeholder**
5. **Recent student activity table** (full width):
   - [x] 学生名 — **REAL DATA** from `GET /admin/users` (name + initial avatar)
   - [x] 登録コース — **REAL DATA** cross-referenced from courses `userKeys`
   - [x] 最終ログイン — **REAL DATA** from `lastLoginDate` field (added to FE User type)
   - [x] Removed fake online/offline status column (no backend support)
6. **FAB** (bottom-right) → [x] `/admin/courses/add`

### 2.3 Data Layer
- Inline in component — `Promise.all` fetches `/admin/users` + `/admin/courses`
- Updated FE `User` type to include `createdDate` and `lastLoginDate` (matching backend `UserResponse`)

### Verify
- [x] `npx vite build` passes
- [x] No TypeScript errors
- [x] Stat cards show real user/course counts from API
- [x] Quick actions navigate to correct pages
- [x] Activity table shows real enrolled courses and last login dates

---

## Phase 3: Student Backend APIs — [ ]

> Parallel with Phase 2 (backend work).

### 3.1 Student Courses Endpoint
- [ ] Create `backend/routers/student_courses.py`
- `GET /student/courses` — enrolled courses for authenticated student (join UserCourse + Course)
- Response: courseKey, title, description, lectureCount, progress (placeholder 0%)

### 3.2 Student Lectures Endpoint
- [ ] Create `backend/routers/student_lectures.py`
- `GET /student/courses/{course_key}/lectures` — lectures for course if student is enrolled
- Response: lecture list ordered by sortNo with hierarchy

### 3.3 CRUD & Registration
- [ ] Create `backend/crud/student_crud.py` — `get_student_courses()`, `get_student_lectures()`
- [ ] Register new routers in `backend/main.py`

### 3.4 Frontend API Client
- [ ] Create `src/api/studentApi.ts` — client calls for student endpoints
- [ ] Create `src/types/student.ts` — response types
- [ ] Update `src/api/endpoints.ts` — add student endpoints

### Verify
- `curl GET /student/courses` with student JWT → returns enrolled courses
- `curl GET /student/courses/{key}/lectures` → returns lecture hierarchy
- Swagger docs show new routes

---

## Phase 4: Student Dashboard Page — [x] DONE (layout only, empty states)

> Depends on Phase 1. Full data requires Phase 3.

### 4.1 Dashboard Page
- [x] Create `src/pages/student/StudentDashboard.tsx` at route `/student/dashboard`
- [x] Wired into `routes.tsx` (replaced placeholder)

### 4.2 Sections
1. **Hero section** (7+5 cols) — [x] Welcome greeting from JWT, play area shows empty state
2. **Bento stats grid** (4 cols):
   - [x] Learning streak — shows "—" (needs backend)
   - [x] Recent activity — shows empty state (needs backend)
   - [x] Progress circle SVG — shows 0% (needs backend)
3. **Enrolled courses** — [x] shows empty state "コースが登録されていません" (needs `GET /student/courses`)
4. **Recommended courses** — [x] shows empty state "おすすめ機能は準備中です"
5. **Mobile bottom nav** — skipped (deferred to Polish phase)

### 4.3 Reusable Components
- [ ] Create `src/components/student/CourseCard.tsx`
- [ ] Create `src/components/student/ProgressCircle.tsx` (SVG donut)

### Verify
- Login as student → `/student/dashboard`
- Hero section, course cards, stat grid visible
- No sidebar, TopNavBar with inline tabs

---

## Phase 5: Student Course Player Page — [x] DONE (layout only, empty states)

> Depends on Phase 1. Full data requires Phase 3.

### 5.1 Route Structure
- [x] `/student/course/$courseKey/$lectureKey` → `StudentCourse` (sidebar + video player + content)
- [x] `/student/course/$courseKey/` → Index route (select a lecture prompt)
- Both `courseKey` and `lectureKey` are URL path params

### 5.2 Course Player Page
- [x] Create `src/pages/student/StudentCourse.tsx` at route `/student/course/$courseKey/$lectureKey`
- [x] Reads `courseKey` and `lectureKey` from `useParams()`

### 5.3 Sections
1. **Course sidebar** — [x] `src/components/student/CourseSidebar.tsx`, shows empty state (needs `GET /student/courses/{courseKey}/lectures`)
   - Course title placeholder, progress bar (0%), module list empty state
   - Receives `courseKey` and `lectureKey` props for future active-lecture highlighting
2. **Video player** — [x] Empty state with courseKey/lectureKey display (needs signed URL from streaming endpoint)
   - Overlay controls structure ready (play, skip, volume, speed, fullscreen) — all disabled
3. **Action bar** — [x] 前へ / 完了としてマーク / 次の講義 — all disabled (needs `UserLectureProgress` + navigation logic)
4. **Tabs section** (2/3 width) — [x] コースノート tab active, 資料 tab disabled. Notes textarea disabled. (needs notes backend)
5. **Insights panel** (1/3 width) — [x] 講義のインサイト empty state, 集中モード disabled

### 5.4 Components Created
- [x] `src/components/student/CourseSidebar.tsx` — Course sidebar with empty state
- Remaining components deferred to when backend data is available:
  - [ ] `VideoPlayerEnhanced.tsx` — actual `<video>` or `hls.js` integration
  - [ ] `LectureActionBar.tsx` — extract action bar when navigation logic is added
  - [ ] `CourseNotes.tsx` — extract when notes API exists
  - [ ] `LectureInsights.tsx` — extract when insights data exists

### Verify
- [x] `/student/course/{courseKey}/{lectureKey}` renders player page with sidebar
- [x] `/student/course/{courseKey}/` renders "講義を選択してください" placeholder
- [x] `npx vite build` passes

---

## Phase 6: Polish & Cleanup — [ ]

> Depends on all prior phases.

### 6.1 Icon Migration
- [ ] Replace all remaining lucide-react imports with Material Symbols
- [ ] Remove `lucide-react` from `package.json`

### 6.2 Responsive Design
- [ ] Admin sidebar: collapse to hamburger on mobile
- [ ] Student course sidebar: toggle drawer on mobile
- [ ] Mobile bottom nav visible only on student pages at small screens

### 6.3 Login Redirect
- [ ] Admin → `/admin/dashboard`
- [ ] Student → `/student/dashboard`

### 6.4 Remove Legacy Files
- [ ] Delete `AdminHeader.tsx`, `StudentHeader.tsx`, `BaseHeader.tsx`, `Breadcrumb.tsx` (if not done in Phase 1)
- [ ] Clean up `App.css`

### Verify
- `npm run lint` passes, no lucide-react imports remain
- All breakpoints work in browser DevTools
- Login redirects to correct dashboard per role

---

## Further Considerations

1. **HLS playback** — If video URLs are `.m3u8` from MediaConvert, add `hls.js` in Phase 5
2. **Search** — Top nav search is visual-only placeholder. Backend search endpoint needed for real functionality
3. **Pricing/cart** — Student dashboard recommended section is visual placeholder only, no e-commerce backend
4. **Dark mode** — Can be added later using the `class="light"` pattern from stitch

---

## Missing Backend Endpoints & Models

> These are required to fully populate the dashboards with real data. No backend changes have been made yet.

### Admin Dashboard — Missing

| Feature | Endpoint Needed | Model/Table | Notes |
|---------|----------------|-------------|-------|
| 平均コース評価 | `GET /admin/stats/ratings` | `CourseRating` (UserId, CourseId, Rating, Comment, CreatedDate) | Aggregate avg rating across all courses |
| コース進捗チャート | `GET /admin/stats/progress` | `UserLectureProgress` (UserId, LectureId, Status, WatchedPercent, CompletedDate) | Group students by completion % range (0-25, 26-50, 51-75, 76-100) |
| レポートの書き出し | `GET /admin/reports/export` | — | CSV/Excel export of student activity & progress |
| パフォーマンス指標 | `GET /admin/stats/summary` | — | Monthly performance comparison (e.g. engagement %, completion rate change) |
| オンライン状態 | — | — | Would require WebSocket or heartbeat mechanism; deferred |

### Student Dashboard — Missing

| Feature | Endpoint Needed | Model/Table | Notes |
|---------|----------------|-------------|-------|
| 受講中のコース | `GET /student/courses` | `UserCourse` (existing) + join `Course` | Return courses where authenticated student is enrolled, with progress |
| コース進捗 | `GET /student/courses/{courseKey}/progress` | `UserLectureProgress` (same table as admin) | Per-lecture completion status + overall % |
| 最近のアクティビティ | `GET /student/activity` | `UserActivity` (UserId, ActivityType, ResourceId, CreatedDate) | Lecture views, completions, quiz attempts |
| 連続学習日数 | `GET /student/streak` | `UserActivity` (derive from consecutive daily entries) | Count consecutive days with at least one activity |
| 全体の進捗 | `GET /student/stats/summary` | `UserLectureProgress` | Completion ratio across all enrolled courses |
| おすすめコース | `GET /student/recommendations` | — | Algorithm TBD; could be based on enrollment tags or popularity |
| コース講義一覧 | `GET /student/courses/{courseKey}/lectures` | `Lecture` (existing) | Student-facing endpoint (existing admin endpoint requires admin role) |
| 講義の再開 | — | `UserLectureProgress` | Track last-watched lecture + timestamp for "resume" button |

### New Models Needed

1. **`UserLectureProgress`** — Tracks per-student, per-lecture completion
   - Columns: `UserLectureProgressId`, `UserLectureProgressKey`, `UserId` (FK → User), `LectureId` (FK → Lecture), `Status` (not_started/in_progress/completed), `WatchedPercent` (0-100), `LastWatchedAt`, `CompletedDate`, `CreatedDate`
   - Table: `UserLectureProgress`

2. **`CourseRating`** — Optional course review/rating system
   - Columns: `CourseRatingId`, `CourseRatingKey`, `UserId` (FK → User), `CourseId` (FK → Course), `Rating` (1-5), `Comment` (Text, nullable), `CreatedDate`
   - Table: `CourseRating`

3. **`UserActivity`** — Activity log for streak/history tracking
   - Columns: `UserActivityId`, `UserActivityKey`, `UserId` (FK → User), `ActivityType` (enum: lecture_view/lecture_complete/quiz_attempt), `ResourceId` (generic FK), `CreatedDate`
   - Table: `UserActivity`

### Frontend Type Changes Already Made

- `User` type: Added `createdDate: string`, `lastLoginDate: string | null`. Removed `birthday: Date` (not in backend `UserResponse`).
- Note: `birthday` field is still used in `AdminUserAdd.tsx` and `AdminUserEdit.tsx` form fields but is NOT part of the `User` interface. The backend `User` model and `UserResponse` do not include birthday.
