# Kubernetes

**Status: all 12 manifest files from the original spec now exist** and have
been validated with `kubeconform` against the real Kubernetes OpenAPI schemas
(17 resources checked, 0 invalid, 0 errors) -- this catches schema errors,
but **none of this has been applied to a live cluster** (no Kubernetes
access in the environment this project was built in -- see
`docs/TROUBLESHOOTING.md`). Treat "passes kubeconform" as "the YAML is
well-formed and schema-valid," not as "this has been proven to run."

## What exists

| File | Purpose | Notes |
|---|---|---|
| `k8s/namespace.yaml` | Creates the `examsphere` namespace | |
| `k8s/configmap.yaml` | Non-secret backend config | |
| `k8s/secrets.example.yaml` | Template for JWT/Postgres/RabbitMQ credentials | Copy to `secrets.yaml`, fill in real values, never commit the real file |
| `k8s/postgres.yaml` | StatefulSet + headless Service + PVC | Prefer a managed DB service over this for anything beyond a demo -- see DEPLOYMENT.md |
| `k8s/redis.yaml` | Deployment + Service | Not yet consumed by the app -- reserved for the WebSocket registry / Celery result backend |
| `k8s/rabbitmq.yaml` | Deployment + Service | Not yet consumed -- reserved for Celery, which doesn't exist in the codebase yet |
| `k8s/backend.yaml` | FastAPI Deployment | **Single replica by default** -- see the "multi-replica" note below |
| `k8s/worker.yaml` | Celery worker Deployment | **Forward-looking / do not deploy yet** -- there is no Celery app in the codebase (see the file's own header comment) |
| `k8s/frontend.yaml` | nginx-served SPA Deployment | Scales normally (stateless) |
| `k8s/services.yaml` | ClusterIP Services for backend + frontend | |
| `k8s/ingress.yaml` | Routes `/api`, `/ws`, `/` | Written for nginx-ingress + cert-manager; update annotations if your cluster uses a different controller |
| `k8s/hpa.yaml` | Autoscaling for backend + frontend | Backend `maxReplicas` is capped at 1 -- see below |

## The one constraint that affects several files: don't scale the backend past 1 replica yet

`app/websocket/manager.py`'s connection registry is in-memory and
single-process (see `docs/ARCHITECTURE.md`). If two backend replicas exist,
a student's WebSocket timer connection can land on a different replica than
the one that would otherwise track their session, and silently miss ticks.
This is why `k8s/hpa.yaml` caps the backend's `maxReplicas` at 1 and
`k8s/backend.yaml` defaults to `replicas: 1`. Before raising either, move
the connection registry to Redis pub/sub first.

## Before applying any of this to a real cluster

1. **Decide where Postgres actually lives.** A managed service (RDS, Cloud
   SQL, etc.) is strongly preferred over `k8s/postgres.yaml`'s in-cluster
   StatefulSet for anything beyond a demo -- if you go that route, skip
   `postgres.yaml` entirely and point `DATABASE_URL` in `secrets.yaml`
   externally instead.
2. **Confirm your ingress controller** matches `k8s/ingress.yaml`'s
   annotations (written for nginx-ingress + cert-manager) -- update if
   you're using Traefik, a cloud-specific controller, etc.
3. **Do not apply `k8s/worker.yaml`** until a Celery app actually exists in
   `backend/app/workers/` -- right now that directory is an empty
   `__init__.py`.
4. **Validate locally first**, even without cluster access:
   ```bash
   pip install kubeconform  # or use the Go binary from the kubeconform releases page
   kubeconform -summary k8s/*.yaml
   ```
   This is exactly what was run to verify these 12 files (see above) -- but
   it still cannot verify that Deployments actually come up, that Services
   route correctly, or that Secrets are populated correctly. Test against a
   real cluster (even a small local one via `kind` or `minikube`) before
   calling this production-ready.
