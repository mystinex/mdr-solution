SHELL := /bin/bash
.DEFAULT_GOAL := help

.PHONY: help bootstrap bootstrap-services up down validate validate-fast validate-f0 test lint fmt clean

help:
	@echo "MDR Phase 1 - Linux/Codespaces targets (Rust agent is Windows-only):"
	@echo "  make bootstrap            install Python backend dev environment"
	@echo "  make bootstrap-services   bootstrap + start Postgres/Redis"
	@echo "  make up                   start Postgres 16 + Redis 7"
	@echo "  make down                 stop dev services"
	@echo "  make validate             all backend checks + integration services"
	@echo "  make validate-fast        all backend checks, skip dependency audit/services"
	@echo "  make validate-f0          F0 baseline checks"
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
