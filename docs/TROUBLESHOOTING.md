# Troubleshooting

## About the SQLite-vs-PostgreSQL testing gap

This project's backend was developed in a sandboxed environment without
internet access to an apt package mirror or Docker-in-Docker, so a live
PostgreSQL instance could not be installed or run there. To still get real,
executable verification instead of just "this should work," the test suite
runs against SQLite instead of Postgres. This is a deliberate, documented
tradeoff, not an oversight -- but it means a small number of real bugs were
found and fixed specifically *because of* behavioral differences between the
two databases. Knowing about them will help you if you hit something
similar once you're running against real Postgres:

### 1. Naive vs. timezone-aware datetimes

**Symptom:** `TypeError: can't compare offset-naive and offset-aware datetimes`

**Cause:** PostgreSQL round-trips `DateTime(timezone=True)` columns
correctly as timezone-aware. SQLite silently stores and returns **naive**
datetimes even for the same column type. Comparing a naive datetime read
back from SQLite against `datetime.now(timezone.utc)` throws.

**Fix applied:** `app/utils/time.py::to_utc()` normalizes any datetime to be
UTC-aware (assuming UTC if naive) before comparison. It's used consistently
at every comparison point involving a DB-sourced datetime
(`app/api/v1/exams.py`, `app/api/v1/exam_sessions.py`,
`app/services/exam_session_service.py`). If you add a new comparison
involving `exam.start_time`, `exam.end_time`, `session.expires_at`, etc.,
route it through `to_utc()` too, or you risk this failing in SQLite-based
tests even though it would work fine against Postgres in production (or
vice versa, if you ever test against a misconfigured Postgres that isn't
storing `timezone=True` correctly).

### 2. JSONB doesn't exist on SQLite

**Symptom:** `sqlalchemy.exc.CompileError: ... can't render element of type JSONB`

**Cause:** `sqlalchemy.dialects.postgresql.JSONB` is Postgres-specific.

**Fix applied:** `app/db/types.py::PortableJSON` is a `TypeDecorator` that
renders as native `JSONB` on Postgres and falls back to generic `JSON`
elsewhere. All JSON columns (`proctoring_events.event_metadata`,
`plagiarism_reports.matched_content_metadata`, `audit_logs.extra_metadata`)
use this type instead of importing `JSONB` directly. Use `PortableJSON` for
any new JSON column too.

### 3. UUID columns expect a `uuid.UUID` instance, not a string

**Symptom:** `AttributeError: 'str' object has no attribute 'hex'` when
querying by a UUID path parameter.

**Cause:** `postgresql.UUID(as_uuid=True)`, when compiled against a
non-Postgres dialect (i.e. SQLite), still expects the bind parameter to be
an actual `uuid.UUID` object, not a string -- even though FastAPI's path
parameter coercion (`session_id: uuid.UUID`) already gives you one inside
route handlers. This surfaced only in test code that captured a session ID
from a JSON response body (a string) and passed it straight into a
SQLAlchemy filter without converting it back to `uuid.UUID` first.

**Fix applied:** in test code, always wrap an ID pulled from a JSON response
with `uuid.UUID(...)` before using it in a query filter. This is purely a
test-authoring gotcha in this SQLite setup; production code driven by
FastAPI path parameters is unaffected since FastAPI's own type coercion
already produces real `UUID` objects.

### 4. Test isolation: don't reuse fixture data across test files

**Symptom:** `sqlalchemy.exc.IntegrityError` (unique constraint on `email`)
that only appeared when running the full test suite, not when running a
single test file in isolation.

**Cause:** the test database schema was originally created once per test
*session* (not per test), so two different test files both registering
`student@example.com` collided.

**Fix applied:** `tests/conftest.py`'s `setup_database` fixture now runs
`Base.metadata.create_all()` / `drop_all()` around **every individual test**
(`autouse=True` with function scope), not once per session. This is slightly
slower but eliminates an entire category of "works alone, fails in the full
suite" bugs. If you see this class of failure again, check whether new test
fixture data collides with existing data rather than assuming the logic
under test is wrong.

## Common startup issues (anticipated, not yet hit -- since Docker wasn't
runnable in this environment)

- **Backend container exits immediately / migrations fail on startup** --
  check `docker compose logs backend`. The entrypoint script
  (`backend/entrypoint.sh`) waits up to 60 seconds for Postgres to accept
  connections before running `alembic upgrade head`; if Postgres itself
  failed to start (check `docker compose logs postgres`), the backend will
  correctly fail after that timeout rather than hang forever.
- **Frontend can't reach the backend (CORS errors in the browser console)**
  -- confirm `CORS_ORIGINS` in `.env` includes the frontend's actual origin,
  and that `VITE_API_BASE_URL` (a frontend **build-time** argument, not a
  runtime env var) was set correctly when the frontend image was built.
- **`JWT_SECRET_KEY` missing** -- the backend will refuse to start
  (`pydantic_core.ValidationError: JWT_SECRET_KEY Field required`) rather
  than fall back to an insecure default. This is intentional.

## Getting help

If you hit something not covered here, the fastest path is usually:
1. Reproduce it against SQLite first with `pytest -v` -- if it fails there
   too, it's very likely a real application bug, not an environment quirk.
2. Check whether it resembles one of the four gotchas above.
3. If it's Postgres/Docker/Kubernetes-specific and doesn't reproduce in the
   test suite, it's in the category of "not yet verified in this build
   environment" -- see the root README's stated limitations.
