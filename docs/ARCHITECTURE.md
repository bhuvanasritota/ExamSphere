# Architecture

## Overview

ExamSphere is a **modular monolith** backend (FastAPI) plus a **separate
frontend** (React/Vite SPA), backed by PostgreSQL, with Redis and RabbitMQ
provisioned in `docker-compose.yml` for future phases. This matches the
original spec's own guidance: a single well-organized service is easier to
build, test, and explain than an artificial split into many microservices,
and async workers (Celery, not yet implemented) are added independently
rather than as separate "services" in the REST sense.

```
Frontend (React/Vite SPA)
        │  HTTPS (REST) + WSS (WebSocket)
        ▼
Backend (FastAPI, single process)
├── api/v1/          REST endpoints (auth, questions, exams, sessions, test-cases)
├── websocket/        real-time timer sync
├── services/         business logic (timer, randomization, risk scoring, code execution)
├── models/            SQLAlchemy ORM models
└── schemas/           Pydantic request/response models
        │
        ▼
PostgreSQL (all persistent state)

Redis, RabbitMQ  — provisioned in docker-compose, not yet consumed by the
                    application. Reserved for the next phase: moving coding
                    evaluation off the request thread via Celery workers,
                    and using Redis for the WebSocket connection registry
                    once the backend runs as more than one replica.
```

## Request flow: taking an exam

1. **Start** — `POST /exams/{id}/start` creates an `ExamSession` with a
   server-computed `expires_at` (`min(started_at + duration, exam.end_time)`).
   Resuming an in-progress session returns the same session instead of a
   duplicate.
2. **State** — `GET /sessions/{id}` returns the question set (deterministically
   shuffled per-session using the session ID as a random seed, so a page
   refresh always shows the same order without persisting a separate
   ordering), never including MCQ `is_correct` flags.
3. **Timer** — the client opens `WS /ws/sessions/{id}?token=...` and receives
   a `remaining_seconds` tick every 5 seconds. Additionally, **every** REST
   call against the session (`GET` state, `PUT` an answer, proctoring event,
   submit) first calls `auto_submit_if_expired()`, which flips the session to
   `AUTO_SUBMITTED` server-side if the timer has lapsed. This means the timer
   is authoritative even if the WebSocket connection drops or the client's
   clock is wrong.
4. **Autosave** — `PUT /sessions/{id}/answers/{question_id}` upserts the
   current `Answer` row and appends an immutable `AnswerVersion` row, so the
   full edit history is retained even though only the latest state is used
   for scoring.
5. **Coding questions** — `POST /sessions/{id}/questions/{qid}/coding-submissions`
   runs the submission synchronously against all `TestCase` rows for that
   question (see `docs/SECURITY.md` for the sandboxing model) and returns
   pass/fail per test case, without revealing hidden test cases' input or
   expected output.
6. **Proctoring** — the frontend's `useProctoring` hook reports browser-visible
   signals (tab switch, fullscreen exit, window blur) to
   `POST /sessions/{id}/proctoring-events`. The server computes severity
   (escalating for repeated same-type events) and adds to the session's
   additive `risk_score`, capped at 100. This is a flag for human review, not
   an automated fail.
7. **Submit** — `POST /sessions/{id}/submit` is idempotent: calling it again
   after a session has already been submitted/auto-submitted returns the
   existing terminal state rather than erroring.

## Why these specific choices

- **UUID primary keys everywhere** — makes eventual horizontal scaling and
  multi-instance deployment straightforward; IDs never collide across
  replicas or need central coordination.
- **Deterministic per-session randomization** (`random.Random(seed=hash(...))`)
  instead of persisting a shuffled order — avoids an extra join table while
  still being stable across refreshes.
- **Portable JSON column type** (`app/db/types.py`) — renders as native
  `JSONB` on PostgreSQL but degrades to plain `JSON` on SQLite, so the same
  models can be exercised in fast local tests without a running Postgres
  instance (this is how the test suite runs in this environment, where a
  live Postgres could not be installed -- see `docs/TROUBLESHOOTING.md`).
- **In-memory WebSocket connection manager** (`app/websocket/manager.py`) --
  correct for local dev and a single-replica deployment. The interface is
  deliberately narrow so it can be swapped for a Redis pub/sub-backed
  registry without changing call sites, once the Kubernetes HPA manifests
  (not yet written) allow more than one backend replica.

## Not yet built

RabbitMQ/Celery workers, subjective evaluation, plagiarism detection,
results/analytics aggregation, admin dashboard, notifications. See the root
`README.md` for the authoritative, up-to-date list of what's built vs. not.
