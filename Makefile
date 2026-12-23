.DEFAULT_GOAL := help
ENV_FILE ?= .env

.PHONY: help install test up down ps logs psql db-check

help: ## Show this list
	@awk -F ':.*## ' '/^[a-z-]+:.*## / {printf "  make %-10s %s\n", $$1, $$2}' Makefile

install: ## Create .venv and install the project
	python3 -m venv .venv
	.venv/bin/pip install -e '.[dev]'

test: ## Run the tests
	.venv/bin/pytest -q

up: ## Start Postgres and wait until it is healthy
	docker compose up -d --wait

down: ## Stop Postgres and keep its data
	docker compose down

ps: ## Show whether Postgres is running
	docker compose ps

logs: ## Follow the Postgres logs (Ctrl+C to leave)
	docker compose logs -f postgres

psql: ## Open a database prompt (\q to leave)
	docker compose exec postgres sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

db-check: ## Check that Python can connect, using .env
	@test -f $(ENV_FILE) || { echo "$(ENV_FILE) is missing. Run: cp .env.example .env"; exit 1; }
	@set -a; . ./$(ENV_FILE); set +a; .venv/bin/python -c "from inbox_router_gate.db import connect; connect().close(); print('Connected')"
