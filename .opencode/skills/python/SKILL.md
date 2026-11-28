---
name: python
description: Python 3.12+, FastAPI, Pydantic v2, asyncio, structlog, and
  pytest conventions and commands for Windows MDR backend services.
---

# Python Stack Rules & Guidelines

## 1. Runtime, Tooling & Layout
- **Runtime:** Python 3.12+ with strict type annotations (`mypy` / `pyright`).
- **Package & Task Runner:** `uv` (or `poetry` / `pip` per `pyproject.toml`), `ruff` for linting and formatting, `pytest` + `pytest-asyncio` for tests.
- **Service Structure:**
  - `src/<service>/api/` — FastAPI routers, dependency wiring, boundary validation
  - `src/<service>/domain/` — Pure detection, correlation, scoring, and incident logic (no network/DB I/O)
  - `src/<service>/adapters/` — Redis Streams, database repositories, and HTTP clients
  - `src/<service>/models/` — Generated Pydantic v2 models from `contracts/`

## 2. Coding & Reliability Conventions
- **Data Models:** Use Pydantic v2 (`ConfigDict(extra="forbid")` at ingress boundaries; `frozen=True` for immutable `ocsf_event` models).
- **Timestamps:** Always use `datetime.now(timezone.utc)`; never call naive `datetime.now()` or `datetime.utcnow()`.
- **Async I/O:** Use non-blocking clients (`redis.asyncio`, `httpx.AsyncClient`, async SQL drivers) with explicit timeouts and graceful `SIGTERM` shutdown handlers.
- **Logging:** Use `structlog` configured for JSON output bound with `tenant_id`, `trace_id`, and `event_id`.

## 3. Canonical Commands
- **Format & Lint:** `ruff check --fix . && ruff format .`
- **Type Check:** `mypy src`
- **Unit Tests:** `pytest tests/unit -v`
- **Integration Tests:** `pytest tests/integration -v`
