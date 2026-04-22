---
name: create-tests
description: >
  Generate unit tests and/or E2E tests for FastAPI endpoints following project conventions.
  Produces pytest test files with proper fixtures, mocking, class-based grouping, and CRUD coverage.
---

# Create Service Tests

Generate test files for FastAPI endpoints. Determine the test type (unit or E2E) and the target router, then produce a complete pytest file following the established project patterns.

## Inputs

The user will provide:
- **Router or endpoint to test** — e.g., a router file path, endpoint path, or domain name
- **Test type** — `unit` (mocked DB, fast) or `e2e` (real MySQL with savepoint isolation). Default: ask.

## Step 1 — Identify the Target

1. Read the router file to understand all endpoints (HTTP method, path, request/response shapes, dependencies).
2. Read the corresponding CRUD module and model(s) to understand DB interactions.
3. Note any service-layer dependencies (S3, CloudFront, MediaConvert, etc.) that need mocking.

## Step 2 — Choose Test Type & Determine File Location

| Type | Location | Fixtures source |
|------|----------|-----------------|
| **Unit** | `backend/tests/test_{domain}.py` | `backend/tests/conftest.py` — uses `client` fixture with `app.dependency_overrides` for auth; all DB/service calls are mocked via `unittest.mock.patch`. |
| **E2E** | `backend/tests/e2e/test_{domain}_e2e.py` | `backend/tests/e2e/conftest.py` — uses `test_client` + `db_session` with savepoint isolation on a real MySQL database; auth middleware is bypassed automatically. |

## Step 3 — Generate the Test File

Follow these conventions exactly:

### File Structure

```python
"""
{Unit|E2E service} tests for /{base_path} endpoints.
{Brief description of what is tested.}
"""

import uuid
from typing import Any, Dict, List
# ... other imports as needed

import pytest
from fastapi.testclient import TestClient

# Model imports
from models.{domain} import {Model}
from models.user import User

# For E2E only: import deterministic keys from conftest
# from tests.e2e.conftest import SEED_..._KEY, ...

pytestmark = pytest.mark.integration  # E2E only

BASE_URL = "/{base_path}"
```

### Test Class Organization

Group tests by endpoint using section comments and one class per operation:

```python
# ===================================================================
# {HTTP_METHOD} {path}
# ===================================================================

class Test{OperationName}:
    def test_{operation}_success(self, ...): ...
    def test_{operation}_not_found(self, ...): ...
    def test_{operation}_invalid_input(self, ...): ...
```

### Naming Rules

- Class: `Test{OperationName}` — e.g., `TestGetAllCourses`, `TestCreateUser`, `TestDeleteLecture`
- Method: `test_{snake_case_description}` — e.g., `test_get_all_courses_empty`, `test_create_user_minimal`
- Keep method names descriptive of the scenario, not just `test_success`/`test_failure`

### Fixture Usage

**Unit tests** — use `client` fixture from root conftest (auth is pre-overridden):
```python
def test_example(self, client: TestClient) -> None:
    with patch("crud.{module}.{function}", return_value=mock_data):
        resp = client.get(BASE_URL)
    assert resp.status_code == 200
```

**E2E tests** — use `test_client` + seed fixtures (real DB):
```python
def test_example(
    self, test_client: TestClient, seed_admin_user: User
) -> None:
    resp = test_client.get(BASE_URL)
    assert resp.status_code == 200
```

### Required Test Scenarios per Endpoint

For each endpoint, cover at minimum:

| Scenario | Description |
|----------|-------------|
| **Happy path** | Valid request returns expected status & body |
| **Empty state** | List endpoints return `[]` when no data exists |
| **Not found** | Non-existent UUID returns 404 |
| **Invalid input** | Malformed UUID returns 422; missing required fields returns 422 |
| **Persistence** | POST → GET verifies the created resource (E2E) |
| **Full CRUD lifecycle** | Create → Read → Update → Delete in one test (E2E, optional) |
| **Edge cases** | Duplicate create, partial update, cascade delete, etc. |

### Response Assertions

- Always assert `resp.status_code` first
- Assert camelCase field names in JSON responses (the project uses `CamelModel`)
- Use deterministic seed keys from conftest for known-data assertions
- Verify computed/aggregate fields (e.g., `userCount`, `lectureCount`)
- For create endpoints, validate the returned key is a valid UUID: `uuid.UUID(data["courseKey"])`

### Seed Data (E2E only)

- Use deterministic UUID constants defined in `tests/e2e/conftest.py`
- Create new seed fixtures in conftest if needed; follow the pattern of composable fixtures:
  ```python
  @pytest.fixture()
  def seed_{entity}(db_session: Session) -> {Model}:
      obj = {Model}(key=SEED_KEY, ...)
      db_session.add(obj)
      db_session.flush()
      return obj
  ```
- Use Japanese text for seed data labels/descriptions (project convention)

### Mocking (Unit tests only)

- Patch at the **router's import path**: `patch("routers.{module}.{function}")`
- Use `unittest.mock.Mock`, `MagicMock`, or `AsyncMock` as appropriate
- For service classes, patch the class method or constructor

### Async Endpoints & External Services (Unit tests only)

When a router calls an async service method that talks to an external service (S3, CloudFront, MediaConvert, etc.), patch the service method's **return value** rather than the HTTP client underneath it. Use `AsyncMock` so the patch is awaitable:

```python
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_upload_success(self, client: TestClient) -> None:
    mock_result = {"success": True, "s3_key": "videos/course_1/test.mp4", "s3_url": "https://..."}
    with patch("routers.{module}.{service_instance}.{method}", new_callable=AsyncMock, return_value=mock_result):
        resp = client.post(BASE_URL, ...)
    assert resp.status_code == 200
```

Key rules:
- Always use `AsyncMock` (not `Mock`) when patching an `async def` method
- Patch the service at the **router module's namespace**, not the service module itself
- Mock the full expected return shape so assertions on `resp.json()` remain meaningful
- For failure scenarios, set `side_effect=Exception("...")` or return a failure-shaped dict matching the service's error contract

## Step 4 — Validate

1. Check that imports resolve (models, conftest fixtures, etc.)
2. Verify test file can be collected by pytest: `pytest --collect-only {test_file}`
3. If E2E, ensure any new seed fixtures are added to `tests/e2e/conftest.py`
4. Run the tests and fix any failures

## Step 5 — Summary

Report:
- Each test case and what it covers in table format
- Any new fixtures added to conftest
- Any edge cases intentionally skipped and why
