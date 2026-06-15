.PHONY: help dev dev-build down logs ps \
        backend-shell frontend-shell db-shell redis-shell \
        be-install be-test be-lint be-typecheck be-format be-migrate be-revision \
        fe-install fe-test fe-lint fe-typecheck fe-format fe-build \
        test lint typecheck format clean

COMPOSE ?= docker compose

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

## ── Stack (docker compose) ─────────────────────────────────────────────

dev:  ## Start the full stack (frontend + backend + postgres + redis + typesense)
	$(COMPOSE) up

dev-build:  ## Rebuild images and start
	$(COMPOSE) up --build

down:  ## Stop the stack
	$(COMPOSE) down

logs:  ## Tail logs from all services
	$(COMPOSE) logs -f

ps:  ## List running services
	$(COMPOSE) ps

backend-shell:  ## Bash inside the backend container
	$(COMPOSE) exec backend bash

frontend-shell:  ## Sh inside the frontend container
	$(COMPOSE) exec frontend sh

db-shell:  ## psql into the dev Postgres
	$(COMPOSE) exec postgres psql -U postgres -d ai_hunt

redis-shell:  ## redis-cli into the dev Redis
	$(COMPOSE) exec redis redis-cli

## ── Backend (host venv) ────────────────────────────────────────────────

be-install:  ## Install backend deps into ./backend/.venv
	cd backend && python -m venv .venv && .venv/Scripts/python -m pip install -e ".[dev]" || \
	  (cd backend && .venv/bin/python -m pip install -e ".[dev]")

be-test:  ## Run backend pytest
	cd backend && .venv/Scripts/python -m pytest -q || cd backend && .venv/bin/python -m pytest -q

be-lint:  ## Run ruff
	cd backend && .venv/Scripts/python -m ruff check . || cd backend && .venv/bin/python -m ruff check .

be-typecheck:  ## Run mypy
	cd backend && .venv/Scripts/python -m mypy app || cd backend && .venv/bin/python -m mypy app

be-format:  ## Auto-fix lint + format with ruff
	cd backend && .venv/Scripts/python -m ruff check --fix . && .venv/Scripts/python -m ruff format . || \
	  (cd backend && .venv/bin/python -m ruff check --fix . && .venv/bin/python -m ruff format .)

be-migrate:  ## alembic upgrade head
	cd backend && .venv/Scripts/python -m alembic upgrade head || cd backend && .venv/bin/python -m alembic upgrade head

be-revision:  ## alembic revision --autogenerate -m "$(M)"
	cd backend && .venv/Scripts/python -m alembic revision --autogenerate -m "$(M)" || \
	  cd backend && .venv/bin/python -m alembic revision --autogenerate -m "$(M)"

be-cron-hard-delete:  ## Run the GDPR hard-delete cron once
	cd backend && .venv/Scripts/python -m app.jobs.hard_delete_users || \
	  cd backend && .venv/bin/python -m app.jobs.hard_delete_users

be-perf:  ## Run the k6 recommendations bench (set BASE_URL + AUTH_TOKEN)
	@if [ -z "$$AUTH_TOKEN" ]; then echo "AUTH_TOKEN is required — see backend/perf/seed-perf-user.md"; exit 1; fi
	k6 run backend/perf/recommendations.k6.js

## ── Frontend (host node) ───────────────────────────────────────────────

fe-install:  ## Install frontend deps
	cd frontend && npm install

fe-test:  ## Run frontend tests (when present)
	cd frontend && npm test --if-present

fe-lint:  ## Run next lint
	cd frontend && npm run lint

fe-typecheck:  ## tsc --noEmit
	cd frontend && npm run typecheck

fe-format:  ## Prettier write
	cd frontend && npm run format

fe-build:  ## Production build
	cd frontend && npm run build

## ── Aggregate ──────────────────────────────────────────────────────────

test: be-test fe-test  ## Run backend + frontend tests

lint: be-lint fe-lint  ## Run backend + frontend lint

typecheck: be-typecheck fe-typecheck  ## Run backend + frontend type checks

format: be-format fe-format  ## Format backend + frontend

clean:  ## Stop stack and remove volumes
	$(COMPOSE) down -v
