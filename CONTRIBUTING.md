# Contributing to ExamSphere

## Project status

This project is being built incrementally in phases (see the root
`README.md` for exactly what's implemented vs. planned). If you're picking
up a "not yet built" item from that list, please read `docs/ARCHITECTURE.md`
and `docs/DATABASE.md` first — several tables and interfaces (e.g. the
`Result`/`SubjectiveEvaluation`/`PlagiarismReport` models, the WebSocket
connection manager) were deliberately designed with a specific future
integration in mind, and building against that shape will save you a
migration later.

## Getting set up

Follow the root `README.md`'s local development steps
(`docker compose up --build`). For backend-only or frontend-only iteration
without Docker, see the "Running the backend/frontend outside Docker"
sections of the same file.

## Before opening a PR

**Backend:**
```bash
cd backend
pytest -v                 # all tests must pass
python -m py_compile $(find app -name '*.py')   # basic syntax sanity check
```

If you touch any SQLAlchemy model, generate a migration and verify it
applies both ways:
```bash
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
alembic downgrade -1   # confirm the downgrade doesn't error
alembic upgrade head   # back to head
```

**Frontend:**
```bash
cd frontend
npm run build   # runs tsc -b then vite build — must succeed with no errors
```

**If you change anything datetime-related, JSON-column-related, or
UUID-related**, read `docs/TROUBLESHOOTING.md` first — there are three
documented SQLite-vs-PostgreSQL gotchas that are easy to reintroduce.

## Code style

- Backend: standard library type hints (`str | None`, not `Optional[str]`),
  Pydantic v2 (`model_validator`, not the v1 `@validator`), SQLAlchemy 2.x
  `Mapped[...]` style declarations (not the legacy `Column(...)` style).
- Frontend: functional components with hooks, Zustand for global state
  (not Redux), Tailwind utility classes (see `docs/ARCHITECTURE.md` and the
  design tokens in `tailwind.config.js` before introducing new colors).
- Keep new endpoints consistent with the existing pattern: a Pydantic
  schema in `app/schemas/`, business logic in `app/services/` where it's
  more than a few lines, and the route handler in `app/api/v1/` staying
  thin (auth/ownership checks + calling the service + shaping the response).

## Adding a new language to code execution

`app/services/code_execution_service.py`'s `RUNNERS` dict maps a language
string to a runner function. Adding a language means:
1. Writing a `_run_<language>(source_code, stdin_input, timeout_seconds)`
   function following the `_run_python` pattern (resource limits, temp file,
   subprocess with timeout).
2. Registering it in `RUNNERS`.
3. Reading `docs/SECURITY.md`'s sandboxing section first — the current
   Python runner uses OS resource limits, not container isolation; if you're
   adding a language that needs a different runtime/interpreter installed in
   the Docker image, update `backend/Dockerfile` too.

## Reporting issues

Since this isn't yet hosted on a public issue tracker as part of this
delivery, note any bugs or gaps directly in your fork/copy's issue tracker
once pushed to GitHub (see the root README's "Pushing to GitHub" section).
