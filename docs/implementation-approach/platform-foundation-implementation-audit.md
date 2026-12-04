# Platform Foundation — Implementation Audit

**Plan:** [`platform-foundation-implementation-plan.md`](./platform-foundation-implementation-plan.md)
**Scope:** Phase 0 shared backend infrastructure (F0–F5), Phase 1 Windows MVP.
**Author:** Implementation run driven by `/implement` (backend foundation).
**Started:** 2026-12-04

This file is the running audit trail for the foundation milestones. Each
milestone records what was built, why, and the exact commands used to validate
it, so future contributors can reproduce and extend the work.

## Progress

| Milestone | Title | Status | Completed |
| :--- | :--- | :--- | :--- |
| F0 | Repository, Toolchain & CI Baseline | **DONE** | 2026-12-04 |
| F0.1 | Codespaces/Windows validation harness (F0 hardening) | **DONE** | 2026-12-04 |
| F1 | Broker Abstraction & Redis Streams Adapter | **DONE** | 2026-12-04 |
| F2 | Configuration, Schema Validation & Contract Loading | Pending | — |
| F3 | Persistence Base, Repositories & Migrations | Pending | — |
| F4 | Observability & Security Baseline | Pending | — |
| F5 | Local Environment, Test Harness & Synthetic Generator Hook | Pending | — |

---

## F0 — Repository, Toolchain & CI Baseline

**Status:** DONE — 2026-12-04
**Gate check:** All three gates approved. Requirements and architecture are
approved; Gate 3 is locked (`contracts/GATE3_READINESS.md`, 2026-11-30). No
product behavior implemented.

### Key actions

1. **Python project scaffold**
   - Root `pyproject.toml` (setuptools, `src` layout) targeting `>=3.12`.
   - Shared foundation package `src/mdr_foundation/` with `py.typed`.
   - Empty, importable service packages: `src/ingestion_normalizer/`,
     `src/detection_correlation/`, `src/mitre_rag/`,
     `src/scoring_incident/`.
   - Tooling config in `pyproject.toml`: ruff (lint + format), mypy (strict on
     `src`), pytest (`tests/`, `pythonpath=src`, asyncio auto mode).
   - Service code/package mapping documented in `services/README.md` (the
     `services/` folder is reserved for runbooks/deploy assets; per the Python
     skill, runnable packages live under `src/<service>/`).

2. **Rust scaffold placeholder**
   - `agent/Cargo.toml` Cargo workspace.
   - `agent/agent-core/` placeholder `mdr-agent-core` library crate. Real agent
     crates (`win-collectors`, `win-service`) are owned by the agent/gateway
     plan.

3. **CI pipeline** (`.github/workflows/ci.yml`)
   - `python` job: install `.[dev]`; `ruff check`; `ruff format --check`;
     `mypy src`; `pytest`; `python tools/validate_contracts.py`;
     `pip-audit --skip-editable`; `pip-licenses` JSON inventory uploaded as an
     artifact.
   - `rust` job: `cargo check --manifest-path agent/Cargo.toml`.

4. **Contract validation job**
   - `tools/validate_contracts.py` parses every JSON under `contracts/`, checks
     every `*.schema.json` against the JSON Schema 2020-12 metaschema, and
     verifies every local (relative-file) `$ref` target exists.
   - Fixture-to-schema binding is intentionally deferred to F2/F5 when the
     contract loader exists.
   - Also exercised by `tests/unit/test_contract_validation.py`.

5. **Conventions & secrets**
   - `CONTRIBUTING.md`: gate rule, branch naming, ownership, secret handling,
     canonical local verification commands.
   - `.env.example`: non-secret local placeholders only.
   - `.gitignore`: un-ignores `.env.example` (`!.env.example`) and ignores the
     generated `licenses.json` artifact.

### Files added / changed

- `pyproject.toml`
- `src/mdr_foundation/__init__.py`, `src/mdr_foundation/py.typed`
- `src/ingestion_normalizer/__init__.py`
- `src/detection_correlation/__init__.py`
- `src/mitre_rag/__init__.py`
- `src/scoring_incident/__init__.py`
- `agent/Cargo.toml`, `agent/agent-core/Cargo.toml`, `agent/agent-core/src/lib.rs`
- `.github/workflows/ci.yml`
- `tools/__init__.py`, `tools/validate_contracts.py`
- `tests/unit/test_scaffold.py`, `tests/unit/test_contract_validation.py`
- `CONTRIBUTING.md`, `.env.example`, `services/README.md`
- `.gitignore` (exception for `.env.example`, ignore `licenses.json`)

### How to validate / test F0

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"

ruff check .
ruff format --check .
mypy src
pytest -q
python tools/validate_contracts.py
pip-audit --skip-editable
pip-licenses --format=json --output-file=licenses.json
cargo check --manifest-path agent/Cargo.toml
```

Expected:
- `ruff check` → "All checks passed!"
- `ruff format --check` → all files formatted.
- `mypy src` → "Success: no issues found" (5 source files).
- `pytest -q` → 6 passed (scaffold imports + contract validation).
- `tools/validate_contracts.py` → `parsed_documents=514 schemas_checked=112
  local_refs_checked=868 errors=0`.
- `pip-audit` → "No known vulnerabilities found".
- `cargo check` → `mdr-agent-core` compiles.

### Validation evidence (2026-12-04, local Windows)

- Python interpreter used locally: **3.13** (closest available to the plan's
  3.12 target; package metadata declares `requires-python = ">=3.12"`). CI pins
  **3.12** per the plan.
- `ruff check .` → All checks passed.
- `ruff format --check .` → 147 files already formatted.
- `mypy src` → Success: no issues found in 5 source files.
- `pytest -q` → 6 passed.
- `python tools/validate_contracts.py` → parsed 514 documents, 112 schemas,
  868 local refs, 0 errors.
- `pip-audit --skip-editable` → No known vulnerabilities found.
- `cargo check --manifest-path agent/Cargo.toml` → finished successfully.

### Notes / decisions

- Local verification used Python 3.13 because 3.12 is not installed on this
  host; CI uses 3.12. If a 3.12 interpreter becomes available, re-run locally
  with it for parity.
- `pip-licenses` output is an informational artifact in F0, not a license-policy
  gate. A policy gate can be added in F5/CI hardening.
- Service code lives in `src/<service>/` to satisfy the canonical
  `mypy src` / `ruff` commands; `services/` is documented as the deployment
  home.
- `agent/Cargo.lock` is generated by `cargo check`; it is left untracked for now
  and should be committed once the agent workspace has real dependencies.

---

## F0.1 — Codespaces/Windows Validation Harness (F0 hardening)

**Status:** DONE — 2026-12-04
**Reason:** Keep all milestones reproducible in GitHub Codespaces while keeping
the Windows-only Rust agent separate. CI reuses the same scripts for parity.

### Environment separation

| Environment | Validates | Entry points |
| :--- | :--- | :--- |
| **Linux / GitHub Codespaces** | Python backend, contracts, Redis/Postgres integration | `scripts/linux/*.sh`, `Makefile` |
| **Windows** | Python backend **plus** Rust endpoint agent | `scripts/windows/*.ps1` |

Rust is **never** installed or checked in Linux/Codespaces. The Linux validator
has no `cargo` step; the Windows validator does.

### Key actions

1. **Devcontainer** (`.devcontainer/devcontainer.json`)
   - Python 3.12 + Docker-in-Docker; forwards `5432/6379/8000/5173`.
   - `postCreateCommand` runs `bash scripts/linux/bootstrap.sh --with-services`.

2. **Dev services** (`deploy/compose/dev.yml`)
   - PostgreSQL 16 + pgvector and Redis 7 with `--appendonly yes`.
   - Healthchecks for `pg_isready` and `redis-cli ping`.

3. **Linux scripts** (`scripts/linux/`)
   - `bootstrap.sh [--with-services]`: version check (>=3.12), venv, editable
     install, `.env` creation, optional services.
   - `services-up.sh` / `services-down.sh`: compose lifecycle + readiness waits.
   - `validate.sh [F0..F5|all] [--with-services] [--fast]`: ruff, format check,
     mypy, unit tests, contract validation, dependency audit, and integration
     tests (F1+) when services are enabled. Logs and JUnit XML to `.artifacts/`.

4. **Windows scripts** (`scripts/windows/`)
   - `bootstrap.ps1 [-WithServices] [-SkipRust]`: Python venv + editable install,
     `.env`, optional Docker services, cargo presence check.
   - `validate.ps1 [-Milestone F0..all] [-WithServices] [-SkipRust] [-Fast]`:
     same backend checks **plus** `cargo check` and `cargo test` for the agent.
     Transcript logged to `.artifacts/`.

5. **Makefile** (Linux/Codespaces): `bootstrap`, `up`, `down`, `validate`,
   `validate-fast`, `validate-f0`, `test`, `lint`, `fmt`.

6. **CI** (`.github/workflows/ci.yml`) split into:
   - `linux-backend` — runs `scripts/linux/validate.sh all --with-services`.
   - `windows-backend-agent` — runs `scripts/windows/validate.ps1 -SkipServices`
     with the Rust toolchain.

7. **Pytest integration marker** — integration tests are marked `integration`
   and kept in `tests/integration/`; placeholder exists until F1.

### How to validate F0.1

Linux / Codespaces:

```bash
bash scripts/linux/bootstrap.sh --with-services
bash scripts/linux/validate.sh F0
bash scripts/linux/validate.sh all --with-services
```

Windows (PowerShell):

```powershell
.\scripts\windows\bootstrap.ps1
.\scripts\windows\validate.ps1 -Milestone F0
.\scripts\windows\validate.ps1 -Milestone all
```

### Evidence

- Windows harness executed locally with `validate.ps1 -Milestone F0` (Python +
  Rust agent); see the run log under `.artifacts/`.
- Linux scripts are executed by CI (`.github/workflows/ci.yml`) and the
  devcontainer `postCreateCommand`; they cannot be executed on this Windows host
  because `bash`/`docker` are not installed locally.

### Notes

- `--fast` / `-Fast` skips the dependency audit for quick inner-loop runs.
- Integration tests are skipped (with a warning) unless services are enabled.
- Docker Desktop (WSL2) is required for Windows integration tests; unit + Rust
  checks do not require Docker.

---

## F1 — Broker Abstraction & Redis Streams Adapter

**Status:** DONE — 2026-12-04
**Gate check:** Gate 1 (requirements) and Gate 2 (architecture) approved; Gate 3
locked (`contracts/GATE3_READINESS.md`, 2026-11-30).

**Accepted contracts (consumed, never re-derived):**

- `contracts/messaging/messaging-envelope.schema.json` (1.0.0)
- `contracts/pipeline/dlq-envelope.schema.json` (0.1.0)
- `contracts/persistence/redis-key-layout.schema.json` (0.1.0) and its full
  fixture `contracts/fixtures/persistence/redis-key-layout.valid-full.json`
- `contracts/common/definitions.schema.json` (stream names, stages, failure
  categories)

### Key actions

1. **Broker package** `src/mdr_foundation/broker/`
   - `interface.py` — abstract `MessageBroker`: `publish`, `ensure_group`,
     `consume`, `ack`, `claim_stale` (XAUTOCLAIM), `claim_idempotency`,
     `to_dlq`, `retry_or_dlq`, `close`. Domain services depend on this only.
   - `models.py` — canonical `MessageEnvelope`, `DlqEnvelope`,
     `ReceivedMessage`, `FailureOutcome`, `StreamName`, `SourceStage`,
     `FailureCategory`; `to_dict`/`from_dict`/`to_wire`/`from_wire`,
     UTC `Z` timestamps, `next_attempt()` redelivery helper.
   - `streams.py` — `StreamPolicy` + `DEFAULT_STREAM_POLICIES` for all 8 logical
     streams (consumer groups, MAXLEN, max attempts, XAUTOCLAIM idle thresholds)
     copied from the approved redis-key-layout fixture.
   - `keys.py` — tenant-scoped idempotency key
     `tenant:{tenant_id}:idem:{stage}:{idempotency_key}` and deployment prefix.
   - `retry.py` — `RetryPolicy` and bounded exponential backoff with jitter.
   - `redis_streams.py` — `RedisStreamsBroker`: XADD `MAXLEN ~`, XGROUP CREATE
     (idempotent), XREADGROUP, XACK, XAUTOCLAIM, `SET NX EX` idempotency,
     DLQ publication, retry-or-dead-letter decision.

2. **Envelope behaviour**
   - Envelopes are transport-only; payload is opaque and never interpreted.
   - `attempt` increments on retry; `redelivered` flips to `true`; a new
     `message_id` and `published_at` are assigned.
   - DLQ items are wrapped in a canonical `MessageEnvelope` published to
     `mdr.dlq`, with the `DlqEnvelope` as payload and `original_envelope`
     preserved verbatim.
   - Acking is explicit and must happen **after** durable persistence or
     downstream publication by the consumer.

3. **Tests**
   - Unit: `tests/unit/test_broker_models.py` — contract-schema validation of
     produced envelopes, fixture round-trip, stream policies, tenant-scoped
     keys, bounded backoff, interface/adapter seam.
   - Integration: `tests/integration/test_redis_streams_broker.py` — publish/
     consume/ack round-trip, consumer-group fan-out, XAUTOCLAIM redelivery,
     first-wins idempotency, tenant key isolation, retry attempt increment, DLQ
     routing with schema validation. Marked `integration`; skips cleanly without
     Redis.

### Files added / changed

- `src/mdr_foundation/broker/{__init__,interface,models,streams,keys,retry,redis_streams}.py`
- `tests/unit/test_broker_models.py`
- `tests/integration/test_redis_streams_broker.py`
- `tests/contract_support.py` — shared Gate 3 schema validator (registry-based)
- `tests/integration/test_harness_placeholder.py` — removed (superseded by F1 tests)
- `pyproject.toml` — added `redis>=5.0`; mypy override for `redis.*`
- Audit progress/change log

### How to validate F1 (GitHub Codespaces / Linux)

```bash
# from the repo root in a Codespace
bash scripts/linux/bootstrap.sh --with-services
bash scripts/linux/validate.sh F1 --with-services
```

What that runs:

```text
ruff check .
ruff format --check .
mypy src
pytest tests/unit -q                       # 16 tests, no infra
python tools/validate_contracts.py
pip-audit --skip-editable
docker compose -f deploy/compose/dev.yml up -d   # Postgres + Redis
pytest tests/integration -q -m integration       # 6 Redis broker tests
```

Expected F1 result: `6 passed` in `tests/integration/test_redis_streams_broker.py`
and `16 passed` in unit tests, with `errors=0` contract validation.

If you run integration tests without the compose services:

```bash
python -m pytest tests/integration -q -m integration
# -> 6 skipped: Redis not available at redis://localhost:6379/0
```

### How to validate F1 (Windows, current host)

Redis is not available on this host, so only unit + contract checks run:

```powershell
.\scripts\windows\bootstrap.ps1
.\scripts\windows\validate.ps1 -Milestone F0   # unit/contract only; F1 integration needs Docker/Redis
python -m pytest tests/unit -q
python -m pytest tests/integration -q -m integration   # skips without Redis
```

### Validation evidence (2026-12-04, local Windows)

- `ruff check .` → All checks passed.
- `ruff format --check .` → all files formatted.
- `mypy src` → Success: no issues found in 12 source files.
- `pytest tests/unit -q` → 16 passed.
- `pytest tests/integration -q -m integration` → 6 skipped (Redis unavailable),
  which confirms the clean-skip behaviour; Codespaces will execute them.
- `python tools/validate_contracts.py` → 0 errors (unchanged baseline).

### Notes / decisions

- Redis client `redis>=5.0` installed locally as 8.2.0; the server target remains
  Redis 7 per the contract.
- `redis.*` is excluded from mypy's strict import following because redis-py's
  sync/async union signatures are not strict-friendly; our adapter's own
  signatures remain fully typed.
- Non-stream keys get the `mdr:` deployment prefix; stream keys equal the logical
  stream name per `stream_key_template = "{logical_stream}"`.
- No service/domain code consumes the broker yet; F1 is foundation-only. The
  first consumers arrive in later workstreams.

---

## F2 — Configuration, Schema Validation & Contract Loading

**Status:** Pending — not started.

## F3 — Persistence Base, Repositories & Migrations

**Status:** Pending — not started.

## F4 — Observability & Security Baseline

**Status:** Pending — not started.

## F5 — Local Environment, Test Harness & Synthetic Generator Hook

**Status:** Pending — not started.

---

## Change log

| Date | Milestone | Summary |
| :--- | :--- | :--- |
| 2026-12-04 | F0 | Python/Rust scaffolds, CI, contract validation, conventions, `.env.example`; all local checks green. |
| 2026-12-04 | F0.1 | Codespaces/Windows validation harness; Linux backend and Windows backend+agent paths separated. |
| 2026-12-04 | F1 | Broker abstraction + Redis Streams adapter, envelopes, stream policies, idempotency, DLQ, retry; unit green, integration ready for Codespaces. |
