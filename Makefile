SHELL := /bin/bash
.DEFAULT_GOAL := help

.PHONY: help bootstrap bootstrap-services up down validate validate-fast validate-f0 validate-f1 validate-f2 validate-f3 validate-f4 validate-f5 validate-fixtures validate-migrations e2e-smoke test lint fmt clean

help:
	@echo "MDR Phase 1 - Linux/Codespaces targets (Rust agent is Windows-only):"
	@echo "  make bootstrap            install Python backend dev environment"
	@echo "  make bootstrap-services   bootstrap + start Postgres/Redis"
	@echo "  make up                   start Postgres 16 + Redis 7"
	@echo "  make down                 stop dev services"
	@echo "  make validate             all backend checks + integration services"
	@echo "  make validate-fast        all backend checks, skip dependency audit/services"
	@echo "  make validate-f0          F0 baseline checks"
	@echo "  make validate-f1          F1 broker checks + Redis integration"
	@echo "  make validate-f2          F2 contract/config checks + Redis integration"
	@echo "  make validate-f3          F3 persistence checks + Postgres integration"
	@echo "  make validate-f4          F4 observability/security checks"
	@echo "  make validate-f5          F5 local env/test harness/synthetic checks"
	@echo "  make validate-fixtures    bind and validate all contract fixtures"
	@echo "  make validate-migrations  statically validate migrations + manifest"
	@echo "  make e2e-smoke            stream smoke against local Redis/Postgres stack"
	@echo "  make test                 unit tests"
	@echo "  make lint                 ruff + mypy"
	@echo "  make fmt                  auto-fix lint and format"

bootstrap:
	bash scripts/linux/bootstrap.sh

bootstrap-services:
	bash scripts/linux/bootstrap.sh --with-services

up:
	bash scripts/linux/services-up.sh

down:
	bash scripts/linux/services-down.sh

validate:
	bash scripts/linux/validate.sh all --with-services

validate-fast:
	bash scripts/linux/validate.sh all --fast

validate-f0:
	bash scripts/linux/validate.sh F0

validate-f1:
	bash scripts/linux/validate.sh F1 --with-services

validate-f2:
	bash scripts/linux/validate.sh F2 --with-services

validate-f3:
	bash scripts/linux/validate.sh F3 --with-services

validate-f4:
	bash scripts/linux/validate.sh F4 --with-services

validate-f5:
	bash scripts/linux/validate.sh F5 --with-services

validate-fixtures:
	.venv/bin/python tools/validate_fixtures.py

validate-migrations:
	.venv/bin/python tools/validate_migrations.py

e2e-smoke:
	bash scripts/linux/e2e-smoke.sh

test:
	.venv/bin/python -m pytest tests/unit -q

lint:
	.venv/bin/python -m ruff check .
	.venv/bin/python -m mypy src

fmt:
	.venv/bin/python -m ruff check --fix .
	.venv/bin/python -m ruff format .

clean:
	rm -rf .artifacts
