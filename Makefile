SHELL := /bin/bash
.DEFAULT_GOAL := help

.PHONY: help install infra-up infra-down api worker scheduler web migrate downgrade lint test build context-lint ingest

help:
	@printf '%s\n' 'GitTime commands' '' \
	  '  make install       Install Python and web dependencies' \
	  '  make infra-up      Start Postgres and Redis' \
	  '  make migrate       Apply database migrations' \
	  '  make api           Run the API (foreground)' \
	  '  make worker        Run the ingestion and maintenance worker (foreground)' \
	  '  make scheduler     Schedule the daily visibility sweep (foreground)' \
	  '  make web           Run the web app (foreground)' \
	  '  make lint          Lint and type-check Python and TypeScript' \
	  '  make test          Run deterministic engine validation suites' \
	  '  make build         Build the production web app' \
	  '  make context-lint  Validate the project context documents' \
	  '  make ingest REPO=… Inspect a repository through E1 without persistence'

install:
	uv sync --all-packages
	npm install

infra-up:
	docker compose up -d postgres redis

infra-down:
	docker compose down

api:
	uv run uvicorn gittime_api.main:app --app-dir apps/api --reload

worker:
	uv run rq worker gittime-ingest gittime-maintenance --url "$${GITTIME_REDIS_URL:-redis://localhost:6379/0}" --path services/worker --path packages/core --path engines/e1_git

scheduler:
	TZ=UTC uv run rq cron gittime_worker.cron_config --url "$${GITTIME_REDIS_URL:-redis://localhost:6379/0}" --path services/worker --path packages/core --path engines/e1_git

web:
	npm run dev --workspace=@gittime/web

migrate:
	uv run alembic -c infra/alembic.ini upgrade head

downgrade:
	uv run alembic -c infra/alembic.ini downgrade -1

lint:
	uv run ruff check apps/api engines/e1_git engines/e2_symbols packages/core services/worker infra/migrations scripts
	uv run ruff format --check apps/api engines/e1_git engines/e2_symbols packages/core services/worker infra/migrations scripts
	uv run mypy
	uv run python scripts/design_lint.py
	npm run lint
	npm run typecheck

build:
	npm run build

test:
	uv run pytest engines/e2_symbols/tests packages/core/tests -q

context-lint:
	uv run python scripts/context_lint.py

ingest:
	@test -n "$(REPO)" || (echo 'Usage: make ingest REPO=https://github.com/owner/repo' >&2; exit 2)
	uv run python -m gittime_e1.cli "$(REPO)" --max-commits "$${GITTIME_MAX_COMMITS:-5000}"
