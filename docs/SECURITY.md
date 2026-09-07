# Security

This document describes what is actually implemented and its real limits --
not an aspirational security posture. Read this before using the project
beyond a portfolio/demo context.

## Authentication & authorization

- Passwords hashed with **bcrypt** via `passlib`; never stored or logged in
  plaintext (`app/core/security.py`).
- JWTs are typed: an access token carries `"type": "access"` and a refresh
  token carries `"type": "refresh"`; `decode_token()` rejects a token used
  as the wrong type. This is covered by an explicit regression test
  (`test_auth.py::test_register_login_me_flow`, the "misuse" assertion).
- `JWT_SECRET_KEY` is required from the environment (`app/core/config.py`)
  -- the app will not start without it, and there is no hardcoded fallback.
- **Rotate `JWT_SECRET_KEY` before any real deployment.** The value in
  `.env.example` is a placeholder and must never be used as-is.
- Role-based access control via `require_roles()` dependency
  (`app/api/v1/deps.py`), enforced per-endpoint. Ownership checks (an
  examiner can't edit another examiner's exam; a student can't read another
  student's session) are enforced separately in each handler and covered by
  tests.
- Public self-registration is **STUDENT-only**; EXAMINER/ADMIN accounts must
  be provisioned by an existing admin (no such provisioning endpoint exists
  yet -- currently only the seed script creates them).

## Code execution sandboxing -- read this before using in production

`app/services/code_execution_service.py` runs student-submitted Python in a
subprocess with:
- `RLIMIT_CPU` -- kills the process once it exceeds the test case's time limit
- `RLIMIT_AS` -- caps virtual memory at 256 MB (manually verified: a 1 GB
  allocation attempt raises a clean `MemoryError` rather than hanging or
  OOM-killing the host)
- `RLIMIT_NPROC` -- set to 1, preventing the submission from forking additional
  processes
- A wall-clock `subprocess.run(..., timeout=...)` as a backstop

**What this does NOT provide:**
- No container, no seccomp, no gVisor/Firecracker microVM
- No filesystem isolation -- the submission runs with the same filesystem
  visibility as the backend process (mitigated only by not running as root
  and by the resource limits above, not by any real jail)
- No network isolation -- a submission could, in principle, make outbound
  network calls (nothing currently prevents this)
- Only Python is supported; there is no per-language sandboxing story yet

**Conclusion:** this is acceptable for a demo/portfolio deployment running
submissions from authenticated, known users, but it is **not** safe to
expose to fully adversarial/anonymous input in a multi-tenant production
system. The documented upgrade path is to dispatch each submission to a
Celery worker that runs it inside an ephemeral, network-disabled Docker
container (or gVisor/Firecracker microVM) -- a natural fit once RabbitMQ/Celery
are introduced in a later phase.

## Proctoring data

Proctoring events (`proctoring_events` table) and the derived `risk_score`
are collected from browser-visible signals only (tab switch, fullscreen
exit, window blur/focus) -- see `docs/DATABASE.md` for which event types are
actually populated. This is behavioral telemetry about the student during
an exam attempt; treat it with the same care as any other data tied to an
identified individual, and be deliberate about retention and who can view
it (there is currently no endpoint restricting or auditing who reads
`risk_score`/proctoring events beyond the general EXAMINER/ADMIN role check
on other endpoints -- a dedicated "review session" endpoint has not been built).

## CORS

Configured via `CORS_ORIGINS` in `app/core/config.py` / `.env.example`.
The example only allows local dev origins (`localhost:5173`,
`localhost:3000`) -- update this to your real frontend origin(s) before
deploying, and never set it to `["*"]` alongside `allow_credentials=True`.

## Secrets

- `.env` is gitignored; only `.env.example` (with placeholder values) is
  committed.
- `k8s/secrets.example.yaml` is a template with placeholder
  base64-encoded values -- copy to `secrets.yaml` (also gitignored), fill in
  real values, and never commit the real file.

## Known gaps

- No rate limiting on any endpoint (login, registration, code submission).
  A submission-spam or brute-force login attempt is not currently mitigated.
- No audit logging is actually populated yet (the `audit_logs` table exists
  but nothing writes to it -- see DATABASE.md).
- No CSRF concern currently, since the API is a pure JSON API consumed via
  `Authorization` headers rather than cookies -- if cookie-based auth is
  ever introduced, revisit this.
