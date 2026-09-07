# Deployment

## Local development (this is the only path actually exercised so far)

See the root `README.md` for exact commands. Summary:

```bash
cp .env.example .env
docker compose up --build
docker compose exec backend python /app/../scripts/seed.py
```

`docker-compose.yml` provisions Postgres, Redis, RabbitMQ, the backend
(FastAPI, migrations run automatically on container start via
`backend/entrypoint.sh`), and the frontend (built and served via nginx).

**Important limitation, stated plainly:** the sandbox this project was built
in could not install Postgres or run Docker (no package mirror access, no
Docker-in-Docker), so `docker-compose.yml` and the Dockerfiles have been
statically validated (YAML syntax, Dockerfile structure) but **not run
end-to-end**. The application logic itself has been thoroughly tested
against SQLite substitutes (see TROUBLESHOOTING.md and the test suite). Your
first `docker compose up --build` will be the actual proof that the
container wiring is correct -- if something doesn't come up cleanly, check
`docker compose logs backend` first; the most likely gap is an environment
variable name mismatch between `.env.example` and what a given service
expects.

## Production deployment (not yet done -- guidance, not a verified runbook)

This section describes how you *would* deploy this, not a deployment that
has actually been performed.

### Container-based cloud deployment (recommended path)

The backend and frontend Dockerfiles are self-contained and should work
with any container-based host (a managed Kubernetes service, ECS/Fargate,
Cloud Run, Railway, Fly.io, etc.):

1. Build and push both images to a registry:
   ```bash
   docker build -t <registry>/examsphere-backend:latest ./backend
   docker build -t <registry>/examsphere-frontend:latest ./frontend \
     --build-arg VITE_API_BASE_URL=https://api.yourdomain.com/api/v1
   docker push <registry>/examsphere-backend:latest
   docker push <registry>/examsphere-frontend:latest
   ```
2. Provision managed PostgreSQL, Redis, and RabbitMQ (or run them as
   containers alongside the app -- but managed services are strongly
   preferred for the database in particular).
3. Set real environment variables (see `.env.example` for the full list) --
   **at minimum**, generate a fresh `JWT_SECRET_KEY`:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(64))"
   ```
4. Run migrations once against the production database before traffic
   arrives: `alembic upgrade head` (the backend's `entrypoint.sh` also does
   this automatically on container start, so this is a safety check more
   than a required manual step).
5. Point the frontend's `VITE_API_BASE_URL` at the deployed backend's public
   URL (this is a build-time argument, not a runtime env var -- the frontend
   is a static SPA build).
6. Update `CORS_ORIGINS` on the backend to the frontend's real origin.

### Kubernetes

### Kubernetes

All 12 manifest files (`k8s/`) now exist and have been validated with
`kubeconform` against the real Kubernetes OpenAPI schemas (17 resources
checked, 0 invalid) -- see `docs/KUBERNETES.md` for the full picture,
including the one real constraint (don't scale the backend past 1 replica
until the WebSocket connection registry moves to Redis) and which pieces
(`worker.yaml`) are intentionally forward-looking and not yet backed by
actual Celery code.

## Environment separation

Keep `ENVIRONMENT=development` for local work and set
`ENVIRONMENT=production` in real deployments (`app/core/config.py`) --
nothing currently branches on this value, but it's read and available for
future logging/error-detail decisions (e.g. hiding stack traces in
production error responses, which is not yet implemented).

## Rollback

Since there is only one Alembic migration so far, rollback is
`alembic downgrade base` (verified to work in this environment). Once
multiple migrations exist, target a specific prior revision instead of
`base`.
