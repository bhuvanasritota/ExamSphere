# ExamSphere — common developer commands.
# Run `make help` to list them.

.PHONY: help up down build logs seed migrate test test-backend test-frontend \
        lint-backend lint-frontend shell-backend shell-db clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

up: ## Start the full stack (Postgres, Redis, RabbitMQ, backend, frontend)
	docker compose up --build

down: ## Stop and remove containers (keeps volumes/data)
	docker compose down

build: ## Rebuild all images without starting them
	docker compose build

logs: ## Tail logs from all services
	docker compose logs -f

logs-backend: ## Tail backend logs only
	docker compose logs -f backend

seed: ## Seed demo accounts (admin/examiner/student) into the running DB
	docker compose exec backend python /app/../scripts/seed.py

migrate: ## Run Alembic migrations against the running DB
	docker compose exec backend alembic upgrade head

migration: ## Generate a new Alembic migration: make migration name="add x"
	docker compose exec backend alembic revision --autogenerate -m "$(name)"

test-backend: ## Run the backend pytest suite locally (requires local Python env)
	cd backend && pytest -v

test-frontend: ## Typecheck + build the frontend locally (requires local Node env)
	cd frontend && npm run build

test: test-backend test-frontend ## Run both backend and frontend checks

lint-backend: ## Basic backend syntax check
	cd backend && python -m py_compile $$(find app -name '*.py')

shell-backend: ## Open a shell in the running backend container
	docker compose exec backend /bin/bash

shell-db: ## Open a psql shell against the running Postgres container
	docker compose exec postgres psql -U $${POSTGRES_USER:-examsphere} -d $${POSTGRES_DB:-examsphere}

clean: ## Remove containers, volumes, and local build artifacts
	docker compose down -v
	rm -rf frontend/node_modules frontend/dist backend/__pycache__ backend/.pytest_cache
