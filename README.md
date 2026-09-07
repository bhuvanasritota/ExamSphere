# ExamSphere — Distributed Online Examination Platform

A distributed online examination platform with live proctoring, server-authoritative
timing, coding evaluation, and analytics. Built incrementally in phases; **this
delivery covers Phase 1, Phase 2, and Phase 3 of the full spec, plus a complete
repository scaffold (all directories/files from the original spec's required
structure now exist -- see the "Repository scaffold" section below).**

## Phase 1 scope

- Full repository structure for the eventual complete platform
- PostgreSQL schema for all 15 core entities via SQLAlchemy 2.x models + Alembic migrations
- JWT-based authentication: register (student self-service), login, refresh,
  `/me`, role-based access control (STUDENT / EXAMINER / ADMIN)
- FastAPI backend with CORS, health check, and OpenAPI docs at `/docs`
- React + TypeScript + Vite + Tailwind frontend with login, registration, and a dashboard
- Docker Compose environment (Postgres, Redis, RabbitMQ, backend, frontend)
- Seed script for demo accounts, base Kubernetes manifests

## Phase 2 scope (this delivery)

- **Question bank API**: create/list/update/delete MCQ questions (examiner/admin),
  with validation (≥2 options, ≥1 correct option)
- **Exam management API**: create draft exams, add questions manually, **auto-generate
  a question set from the bank by difficulty distribution** (e.g. 30% easy / 50% medium
  / 20% hard — raises a clear error rather than silently under-filling if the bank can't
  satisfy the request), publish with validation (no empty exams, no past end_time),
  ownership checks (an examiner can't edit another examiner's exam)
- **Exam session engine**: start/resume an attempt, **server-authoritative timer**
  (`expires_at = min(started_at + duration, exam.end_time)`, enforced on *every*
  read/write against the session — not just checked client-side), deterministic
  per-session randomization of question order and MCQ option order (seeded by
  session ID, so refreshing the page always shows the same order without extra
  storage), answer autosave with full version history, idempotent submit
- **WebSocket real-time layer**: `/ws/sessions/{id}` pushes a server-authoritative
  timer tick every 5 seconds (and immediately on connect); a connection manager
  abstraction is in place with a documented upgrade path to Redis pub/sub for
  multi-replica deployments
- **Frontend**: question bank page, exam creation wizard (details → add questions
  → publish), student "My Exams" list, and the live exam-taking interface
  (WebSocket-synced countdown timer with local ticking between server updates,
  question palette showing answered/current state, debounced MCQ autosave,
  submit with confirmation)

**Verified in this environment:**
- Backend: all imports clean, Alembic migration still applies cleanly, **8/8 pytest
  tests pass** — covering the full exam lifecycle (create question → create exam →
  add question → publish → student starts → autosave → submit), role-based access
  control, session-ownership isolation (a student can't read another student's
  session), server-side timer expiry/auto-submit, and WebSocket auth + timer ticks
  (including rejecting an invalid token)
- Frontend: typechecks cleanly (`tsc -b`) and builds successfully (`npm run build`)

Two real bugs were found and fixed during this phase's testing (not just written
around): a SQLite-vs-PostgreSQL naive/aware datetime mismatch in timer comparisons
(fixed with a `to_utc()` normalization helper used consistently at every comparison
point), and a test-isolation bug where two test files reused the same demo email
against a session-scoped database (fixed by making the test schema fresh per test).

## Phase 3 scope (this delivery)

- **Proctoring**: event logging endpoint (`POST /sessions/{id}/proctoring-events`)
  for TAB_SWITCH, FULLSCREEN_EXIT, WINDOW_BLUR/FOCUS, and camera-related events;
  a transparent additive risk-scoring service (severity escalates from MEDIUM to
  HIGH after repeated occurrences of the same event type in a session, capped at
  100; WINDOW_FOCUS is a non-scoring "recovery" signal, not a violation).
  Frontend hook (`useProctoring`) wires the Page Visibility API, fullscreen-change,
  and window-blur events into this endpoint, with a warning banner in the live
  exam UI.
- **Coding question execution**: sandboxed subprocess runner (Python only in this
  MVP) enforcing CPU-time, 256MB memory, and no-fork OS resource limits plus a
  wall-clock timeout; test-case CRUD (public/hidden) for CODING questions; a
  submission endpoint that runs all test cases and scores the submission, never
  leaking hidden test cases' input/expected/actual output to the student. A basic
  textarea-based code editor (not Monaco) with a "run against test cases" button
  is wired into the live exam UI.

**Verified in this environment:** **17/17 backend pytest tests pass** (up from
8 in Phase 2), including 5 new proctoring tests and 6 new coding-execution tests.
The sandboxing was manually verified end-to-end, not just asserted: a correct
solution passes, an infinite loop times out cleanly, and a 1GB memory-bomb attempt
raises a clean `MemoryError` rather than hanging or exhausting the host. Frontend
typechecks and builds cleanly (`tsc -b` + `npm run build`). Alembic migration
re-confirmed to still apply cleanly (no schema changes were needed this phase --
the CodingSubmission/TestCase/ProctoringEvent tables already existed from Phase 1).

**Known scope limits of this phase, stated plainly:**
- Code execution uses OS-level resource limits on a subprocess, **not** a real
  container/gVisor/Firecracker sandbox. This is adequate for a portfolio/demo
  deployment but should not be treated as safe against fully adversarial input in
  a multi-tenant production system. The documented upgrade path (in
  `app/services/code_execution_service.py`) is to run each submission in an
  ephemeral, network-disabled container dispatched by a Celery worker -- a
  natural fit for the next phase, once RabbitMQ/Celery are introduced.
  Only Python is supported; adding a language means adding a `RUNNERS` entry
  (and, in the hardened version, its own container image).
- No Monaco editor yet -- the live exam UI uses a plain textarea for code input.
- No webcam/face-detection ML. The data model and event types
  (NO_FACE/MULTIPLE_FACES/CAMERA_DISABLED/CAMERA_DISCONNECTED) exist, but nothing
  populates them yet -- that needs a client-side model (e.g. MediaPipe Face
  Detection) sampling the webcam stream, which is a reasonable next addition.

### Not yet built (upcoming phases per the original spec)

RabbitMQ + Celery async workers (coding evaluation currently runs synchronously
in the request -- `k8s/worker.yaml` exists but is explicitly marked
forward-looking, since no Celery app exists in the codebase yet),
subjective evaluation workflow, plagiarism/similarity detection,
results/analytics/leaderboard, admin dashboard, notifications, and CI/CD
beyond the test+build+docker workflows already in place.

**Repository structure is now complete** against the original spec's
required layout -- see `docs/KUBERNETES.md` for the full picture on the
K8s manifests specifically (all 12 files exist and are schema-validated via
`kubeconform`, with one real constraint documented: don't scale the backend
past 1 replica until the WebSocket connection registry moves to Redis).

## Repository scaffold

Every file/directory from the original spec's required structure now
exists. This does **not** mean every feature those files imply is
implemented -- e.g. `k8s/worker.yaml` exists as a schema-valid manifest but
is explicitly documented as not-yet-deployable (no Celery app exists yet),
and `tests/e2e/` contains real Playwright tests that have never actually
been run (no browser-download access in this build environment). What it
does mean: nothing is a silently-empty placeholder folder anymore, and
every file that exists has either working, tested content or an explicit,
specific note about what's missing and why. See:
- `docs/KUBERNETES.md` for the K8s manifest set (all 12 files, schema-validated)
- `docs/DEPLOYMENT.md` for the two new GitHub Actions workflows (`docker.yml`, `deploy.yml`)
- `docs/TROUBLESHOOTING.md` for why e2e tests and live Postgres/Docker/K8s
  verification weren't possible in this particular build environment

**Known limitation of this build environment:** Postgres/Docker/Kubernetes could
not be installed or run live in the sandbox that produced this code (no package
mirror access, no Docker-in-Docker). Everything was verified against SQLite
substitutes and static validation instead of a live Postgres/Docker/K8s cluster.
Before your first real run, follow the steps below with Docker Desktop, which will
exercise the real Postgres path.

---

## Local development (Windows PowerShell / macOS / Linux)

### Prerequisites

- Docker Desktop (provides Postgres, Redis, RabbitMQ — no local installs needed)
- Node.js 20+ (only if you want to run the frontend outside Docker)
- Python 3.12+ (only if you want to run the backend outside Docker)

### 1. Configure environment

```bash
cp .env.example .env
```
```powershell
Copy-Item .env.example .env
```

### 2. Start everything

```bash
docker compose up --build
```

This starts Postgres, Redis, RabbitMQ, the backend (FastAPI on port 8000,
running migrations automatically on startup via `entrypoint.sh`), and the
frontend (served by nginx on port 5173).

### 3. Seed demo accounts

```bash
docker compose exec backend python /app/../scripts/seed.py
```

If that path doesn't resolve inside your container layout, run it from the
host instead (with `DATABASE_URL` pointed at `localhost:5432`):

```bash
cd backend && pip install -r requirements.txt && cd .. && python scripts/seed.py
```

Demo accounts created:

| Role     | Email                     | Password        |
|----------|----------------------------|-----------------|
| Admin    | admin@examsphere.dev       | Admin@12345     |
| Examiner | examiner@examsphere.dev    | Examiner@12345  |
| Student  | student@examsphere.dev     | Student@12345   |

### 4. Open the app

- Frontend: http://localhost:5173
- Backend API docs (Swagger): http://localhost:8000/docs
- RabbitMQ management UI: http://localhost:15672 (guest/guest)

Log in as the **examiner** to create a question and an exam:
1. Question Bank → add an MCQ question
2. Create Exam → fill in details → add the question → Publish

Then log in as the **student** to take it:
1. My Exams → Start / Resume
2. Answer, watch the live countdown timer (synced over WebSocket), submit

---

## Running the backend outside Docker

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp ../.env.example ../.env   # then edit DATABASE_URL to point at localhost
alembic upgrade head
uvicorn app.main:app --reload
```

## Running backend tests

```bash
cd backend
pip install -r requirements.txt
pytest -v
```

## Running the frontend outside Docker

```bash
cd frontend
npm install
npm run dev
```

---

## Project structure

```
examsphere/
├── backend/            FastAPI app, SQLAlchemy models, Alembic migrations, tests
├── frontend/            React + TypeScript + Vite + Tailwind SPA
├── infrastructure/      prod docker-compose override, nginx reverse-proxy example, wait-for-it script
├── k8s/                 Full Kubernetes manifest set (namespace, config, secrets template,
│                        Postgres/Redis/RabbitMQ, backend/worker/frontend, services, ingress, HPA)
├── tests/e2e/            Playwright end-to-end tests (written, not yet run -- see docs/TROUBLESHOOTING.md)
├── scripts/              seed.py, healthcheck.sh
├── docs/                 ARCHITECTURE / DATABASE / API / SECURITY / DEPLOYMENT / KUBERNETES / TROUBLESHOOTING
├── .github/workflows/    ci.yml (tests), docker.yml (build+push), deploy.yml (manual-trigger template)
├── docker-compose.yml
├── Makefile
├── LICENSE
├── CONTRIBUTING.md
└── .env.example
```

## Pushing to GitHub

```bash
git init
git add .
git commit -m "Phase 1: repo scaffold, auth, and core DB models"
git branch -M main
git remote add origin YOUR_GITHUB_REPOSITORY_URL
git push -u origin main
```

## Architecture decisions made in this phase

- **Modular monolith, not microservices** — per the spec's own guidance
  (Section 5/71), a single FastAPI service plus independent async workers
  (added in later phases) is used instead of splitting into many services.
- **UUID primary keys** on every table, for safe eventual distribution.
- **Portable JSON column type** (`app/db/types.py`) — renders as native
  `JSONB` on PostgreSQL but degrades to standard `JSON` on SQLite, so the
  same models can be exercised in fast local tests without a running Postgres.
- **Public registration is STUDENT-only** — examiner/admin accounts are
  provisioned by an existing admin (endpoint to be added alongside the admin
  dashboard in a later phase), not self-served.
- **Refresh tokens are typed** (`type: access` vs `type: refresh` claim) so a
  refresh token can never be replayed as an access token — this is covered by
  an explicit test.
