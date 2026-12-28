---
name: create-endpoint
description: >
  Create or modify FastAPI endpoints in backend/ following the existing project patterns.
  Use when adding a router, an endpoint, a request/response model, a service, or a config setting.
  Always read existing routers first and copy their patterns instead of inventing new ones.
---

# Create Endpoint

**Before writing any code, read at least two existing routers and mirror them.**
Reference examples:
- `backend/routers/admin_courses.py` — full CRUD, key resolution, response building
- `backend/routers/users.py` — `/me` style endpoints, current user handling
- `backend/routers/student_lectures.py` — student-facing endpoints

Never invent a new style. If something is unclear, find how another router does it.

## Checklist

1. **Router file** `backend/routers/{role}_{domain}.py` (snake_case), registered in `backend/main.py` via `app.include_router(...)`.
2. **Models** in `backend/models/{domain}.py` (see below) — never inside the router file.
3. **DB access** in `backend/crud/{domain}_crud.py`; external systems / non-DB logic in `backend/services/{name}_service.py`.
4. **Settings** in `backend/config.py` + `.env` / `.env.example` / `.env.test` + `tests/conftest.py` (see below).
5. **Frontend** path added to `frontend/src/api/endpoints.ts` if the FE uses it.
6. **E2E tests** — use the `create-tests` skill.

## Routing conventions

- Router prefix has **no `/api/v1`** and no version segment. Examples: `/admin/courses`, `/users`, `/student/lectures`, `/courses`, `/local-stream`.
  - Prefix pattern: `APIRouter(prefix="/admin/courses", tags=["Admin Courses"])`.
  - List endpoint is `@router.get("")` (empty string, not `"/"`).
- Role prefix: `/admin/...` for admin, `/student/...` for student, `/users/me` for self.
- Public path keys are UUIDs (`course_key`, `lecture_key`, `user_key`) — never expose internal integer IDs.
- Path params and variables are snake_case; JSON is camelCase automatically via `CamelModel`.
- Use `status.HTTP_201_CREATED` / `HTTP_204_NO_CONTENT` for create/delete.

## Auth

- Admin endpoints: `admin: dict = Depends(require_admin)` (from `auth.auth`).
- Logged-in user endpoints: `current_user: User = Depends(get_current_user)`.
- `AuthMiddleware` (`backend/middleware/auth_middleware.py`) requires a Bearer token for every path except its public list. Only add a public path when the client genuinely cannot send the header (e.g. `<video src>`), and then the endpoint itself MUST validate its own token.

## Key resolution (UUID -> row)

Always use `crud/key_utils.py`:

```python
db_course = resolve_key(db, Course, Course.course_key, course_key)   # validates UUID (422) + 404
resolve_key(db, Course, Course.course_key, course_key, for_update=True)  # before updates
resolve_keys_batch(db, User, User.user_key, User.id, ids)             # list responses
```

Do not hand-write `db.query(...).filter(key == ...).first()` + 404 for key lookups.

## Error handling

- Raise `HTTPException(status_code=..., detail="日本語メッセージ")` directly in the route.
- **Do not** wrap route bodies in `try/except Exception` that converts everything to a 500. Let unexpected errors propagate. (Some older routers do this; do not copy it into new code.)
- Messages shown to users are in Japanese.

## Models (`backend/models/{domain}.py`)

- Request/response schemas live in `models/`, next to the SQLAlchemy model of the same domain (see `models/course.py`, `models/upload.py`, `models/user.py`).
- Pure API schemas with no table go in their own module (e.g. `models/video_streaming.py`).
- Use `CamelModel` (from `fastapi_camelcase`) so responses are camelCase. Naming: `{Entity}Create`, `{Entity}Update`, `{Entity}Response`.
- Register new model modules in `models/__init__.py`.
- Routers import models and set `response_model=...`; routers never define `class ...(CamelModel)`.

## Settings / constants — no hard-coded option values in routers

- Anything tunable (limits, sizes, expiry minutes, directories, prefixes) is a field in `backend/config.py` **without a default value**, with a comment describing the unit/constraint:

  ```python
  local_stream_token_expire_minutes: int  # ストリーミングセッショントークンの有効期限 (分)
  ```
- Put the value in `backend/.env`, document it with a comment in `.env.example`, add it to `.env.test`, and add `os.environ.setdefault(...)` in `backend/tests/conftest.py`.
- Read via `from config import settings`. Never write `1024 * 1024`, `60`, `"uploads"`, etc. inline in a route or service.
- Only true protocol constants (e.g. a JWT `purpose` identifier, HTTP header names) may be class constants in a service.
- **Never put a value in `.env` that must not change once set.** If a value gets persisted into data (e.g. a marker/prefix stored in a column), it is not a setting — model it as data instead (see below).

## Variants (e.g. S3 vs LOCAL storage): use a column, not URL sniffing or copies

- Do not infer a record's variant from the format of another field (e.g. a `/uploads/` prefix in `lecture.url`). Add an explicit enum column (`Lecture.storage_type`: `StorageType.S3 | LOCAL`) and branch on it.
- Do not copy an endpoint (or a frontend page) to support a variant. Keep one CRUD endpoint, add the field to `Create`/`Update`/`Response`, and branch inside. Separate endpoints are only for genuinely different mechanisms (e.g. S3 multipart upload vs local upload, CloudFront HLS vs token stream).
- Validate invalid combinations in the router with a 400 (e.g. LOCAL is video-only).
- Any schema change needs an Alembic migration in `backend/migrations/versions/` (existing rows must get a sensible `server_default`), verified with `alembic upgrade head` / `downgrade -1` / `upgrade head`.

## Layering

| Layer | Location | Contains |
|-------|----------|----------|
| Router | `routers/` | HTTP concerns only: params, `Depends`, calling crud/services, building response |
| Models | `models/` | SQLAlchemy models + Pydantic request/response schemas |
| CRUD | `crud/` | DB queries |
| Services | `services/` | S3 / CloudFront / MediaConvert / token / file logic, exposed as a module-level singleton (`cloudfront_service`, `local_stream_service`) |

Helper functions (`_parse_range`, path resolution, token creation, ...) belong in a service, not in the router file.

## Logging

`logger = logging.getLogger(__name__)`; log meaningful actions with `current_user.user_key`.

## Frontend sync (when the endpoint is used by the FE)

- Add the path to `frontend/src/api/endpoints.ts` (no `/api/v1`).
- Define request/response types in `frontend/src/types/{domain}`.
- Styling/toasts per `.github/copilot-instructions.md`.

## Final verification

1. `python -m pytest tests/e2e/<new test file> -q` from `backend/` (MySQL must be running; `.env.test` provides `DATABASE_URL`).
2. Confirm no `/api/v1`, no inline models in the router, no hard-coded tunables, no blanket `try/except`.
