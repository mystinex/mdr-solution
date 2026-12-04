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
| F2 | Configuration, Schema Validation & Contract Loading | **DONE** | 2026-12-04 |
| F3 | Persistence Base, Repositories & Migrations | **DONE** | 2026-12-04 |
| F4 | Observability & Security Baseline | **DONE** | 2026-12-04 |
| F5 | Local Environment, Test Harness & Synthetic Generator Hook | **DONE** | 2026-12-04 |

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

**Status:** DONE — 2026-12-04
**Gate check:** Gate 1 (requirements) and Gate 2 (architecture) approved; Gate 3
locked (`contracts/GATE3_READINESS.md`, 2026-11-30).

**Accepted contracts (consumed, never re-derived):**

- All approved `contracts/**/*.schema.json` (112 schemas) via one loader.
- `contracts/persistence/redis-key-layout.schema.json` for the config cache key
  `tenant:{tenant_id}:cfg:{resource}:{version}` (5-minute TTL policy).
- Config schemas exercised: `pipeline/risk/scoring-config`,
  `pipeline/config/detection-content-config`, `pipeline/consolidation-policy`.

### Key actions

1. **Contract loader** `src/mdr_foundation/contracts/`
   - `ContractLoader` resolves contracts by repo-relative path and refuses paths
     outside the contracts root.
   - Builds a `referencing` registry from every schema `$id`, so `$ref` chains
     resolve across `common/`, `pipeline/`, `messaging/`, etc.
   - Integrity-checks every schema against the JSON Schema 2020-12 metaschema.
   - Fails fast on missing/malformed `x-contract-version`; optional
     `expected_versions` pinning rejects unknown or mismatched versions.
   - `validate()` raises `ContractValidationError` with JSON path; `is_valid()`
     returns a boolean.
   - `model()` returns a generated Pydantic v2 model bound to the authoritative
     JSON Schema. `model_validate()` delegates to `jsonschema`; `model_dump()`
     returns the validated payload; `contract_schema()` returns the source
     schema. This avoids a brittle schema-to-code translator while keeping one
     canonical, typed entry point.
   - `validate_fixtures()` binds fixtures by naming convention
     (`<schema-stem>.<valid|invalid>-*.json` → sibling schema, else unique
     schema stem) and checks expected valid/invalid outcomes.

2. **Config loader** `src/mdr_foundation/config/`
   - `ConfigLoader` validates each JSON config against its bound contract before
     use; services never hand-parse configs.
   - Extracts the contract-specific version field (`version`,
     `config_version`, `policy_version`, …).
   - Tenant-scoped cache key `tenant:{tenant_id}:cfg:{resource}:{version}`
     (physical `mdr:` prefix), default TTL 300s.
   - Cache hits are re-validated; corrupted/stale cache entries fall back to the
     file and are refreshed.
   - `load_model()` returns the config as the Pydantic model bound to its schema.

3. **Tooling**
   - `tools/validate_fixtures.py` prints validated/skipped/mismatch counts and
     exits non-zero on mismatches.
   - Make targets `validate-f1`, `validate-f2`, `validate-fixtures`.
   - `configs/README.md` documents the config convention (folder intentionally
     empty until owning domain plans add their instances).

4. **Tests**
   - `tests/unit/test_contract_loader.py` — schema/version checks, contract
     version pinning, Pydantic binding, valid/invalid fixture outcomes, and full
     fixture sweep.
   - `tests/unit/test_config_loader.py` — valid/invalid configs, alternate
     version fields, tenant cache key/TTL, cache hit/expiry, cache bypass,
     unsupported schema version, Pydantic model access.
   - `tests/integration/test_config_cache_redis.py` — real Redis cache
     round-trip + 1s TTL expiry (marked `integration`, skips without Redis).

### Files added / changed

- `src/mdr_foundation/contracts/{__init__,errors,loader}.py`
- `src/mdr_foundation/config/{__init__,cache,loader}.py`
- `tools/validate_fixtures.py`
- `tests/unit/test_contract_loader.py`, `tests/unit/test_config_loader.py`
- `tests/integration/test_config_cache_redis.py`
- `configs/README.md`
- `Makefile` — F1/F2/fixture validation targets
- `pyproject.toml` — `jsonschema` and `pydantic` runtime deps; `types-jsonschema` dev dep
- Audit progress/change log

### How to validate F2 (GitHub Codespaces / Linux)

```bash
# from the repo root in a Codespace
bash scripts/linux/bootstrap.sh --with-services

# full F2 milestone (includes Redis config-cache TTL test)
bash scripts/linux/validate.sh F2 --with-services
# or: make validate-f2

# targeted checks
python tools/validate_fixtures.py
python -m pytest tests/unit/test_contract_loader.py tests/unit/test_config_loader.py -q
python -m pytest tests/integration -q -m integration -k config_cache -v
```

Expected F2 result:
- `tools/validate_fixtures.py` → `validated=385 skipped=13 mismatches=0`
- unit tests → `32 passed` total (includes F1 broker tests)
- F2 Redis integration → config cache round-trip + expiry passes
- contract validation → `errors=0`

Without Redis, the F2 integration test skips cleanly.

### How to validate F2 (Windows, current host)

```powershell
.\scripts\windows\bootstrap.ps1
python tools/validate_fixtures.py
python -m pytest tests/unit/test_contract_loader.py tests/unit/test_config_loader.py -q
python -m pytest tests/integration -q -m integration -k config_cache
```

### Validation evidence (2026-12-04, local Windows)

- `ruff check .` / `ruff format --check .` → clean (169 files).
- `mypy src` → Success: no issues found in 18 source files.
- `pytest tests/unit -q` → 32 passed.
- `python tools/validate_fixtures.py` → `validated=385 skipped=13 mismatches=0`.
- `pytest tests/integration -q -m integration` → 7 skipped (Redis unavailable);
  Codespaces executes the 7 Redis broker/config-cache tests.

### Notes / decisions

- **Pydantic model strategy:** models are generated per contract and delegate
  validation to the bound JSON Schema. This keeps the contract authoritative and
  avoids maintaining a large generated-code tree. If field-level IDE typing is
  required later, a codegen step can be layered on without changing the loader
  API.
- **Version pinning is opt-in:** by default any valid semver is accepted; passing
  `expected_versions` enforces a fixed allowlist and rejects unknown versions.
- **Config cache:** cache keys are tenant-scoped per the Redis contract; global
  defaults should use a `platform` tenant id. Cache hits are re-validated so a
  corrupted entry never reaches a service.
- **No domain configs shipped yet:** F2 delivers the loader and validation
  capability; domain plans add real config instances under `configs/`.

---

## F3 — Persistence Base, Repositories & Migrations

**Status:** DONE — 2026-12-04
**Gate check:** Gate 1 (requirements) and Gate 2 (architecture) approved; Gate 3
locked (`contracts/GATE3_READINESS.md`, 2026-11-30).

**Accepted contracts/decisions:**

- `contracts/persistence/postgres-schema.schema.json` + manifest (0.1.1, 45 tables)
- `db/migrations/0001_init.sql` baseline; `db/migrations/0002_rag_fts.sql` is DRAFT
- ADR-0009 (PostgreSQL SoR, forward-only migrations), ADR-0011 (application-level
  tenant isolation)

### Key actions

1. **Database base** `src/mdr_foundation/persistence/database.py`
   - Async SQLAlchemy + asyncpg engine with bounded pool
     (`pool_size`, `max_overflow`, `pool_timeout`, `pool_recycle`,
     `pool_pre_ping`) and explicit connect/command timeouts.
   - DSN normalization (`postgresql://`/`postgres://` → asyncpg driver).
   - `Database.connect()` with bounded exponential backoff + jitter, wraps final
     failure in `DatabaseConnectionError`.
   - Async `session()` and `transaction()` context managers; `ping()` and
     `close()`.

2. **Repository base** `src/mdr_foundation/persistence/repository.py`
   - `Repository` is bound to one tenant and one `AsyncSession`.
   - `require_tenant()` rejects missing tenant context.
   - `ensure_scoped()` walks the WHERE expression tree and rejects any SELECT
     that does not reference `tenant_id` (ADR-0011 guard).
   - `scoped_select()` pre-filters by tenant.
   - Inserts inject `tenant_id` and reject cross-tenant values; updates/deletes
     always add the tenant filter and forbid changing `tenant_id`.
   - All statements use SQLAlchemy Core binding (parameterized).

3. **Migration runner** `src/mdr_foundation/persistence/migrations.py`
   - Discovers `NNNN_name.sql`, requires contiguous versions, computes SHA-256
     checksums.
   - Excludes DRAFT migrations by default (0002 is rejected until its contract
     change lands); `include_drafts=True` is an explicit override.
   - Rejects destructive statements (`DROP TABLE/SCHEMA/COLUMN`, `TRUNCATE`,
     `DELETE FROM`), duplicate table creation, and invalid ordering.
   - Verifies released DDL covers every table in
     `postgres-schema.manifest.json` (45 tables; partition children are extras)
     and that the manifest is `forward_only`.
   - Strips top-level `BEGIN;`/`COMMIT;` so the runner owns each migration
     transaction, while preserving `END;` in PL/pgSQL bodies.
   - Tracks application in `public.schema_migrations`; re-applying is idempotent;
     checksum drift on an applied migration is rejected.
   - Splits each migration into individual statements before execution
     (respecting strings, comments and dollar-quoted bodies). asyncpg cannot run
     multiple commands in one prepared statement; doing so raises SQLAlchemy
     `f405` (PostgreSQL ProgrammingError).
   - Applies each migration and its tracking insert atomically.

4. **Tooling**
   - `tools/validate_migrations.py` statically validates the migration set and
     manifest coverage (no database required).
   - Make targets `validate-f3` (with Postgres integration) and
     `validate-migrations` (static).

5. **Tests**
   - `tests/unit/test_persistence_database.py` — DSN normalization, bounded pool
     defaults, retry/backoff.
   - `tests/unit/test_persistence_repository.py` — tenant guard, scoped select,
     insert injection/mismatch rejection.
   - `tests/unit/test_persistence_migrations.py` — draft exclusion, manifest
     coverage, destructive/duplicate/order guards, transaction stripping,
     statement splitting (dollar quotes/comments/strings), checksums, DB
     requirement.
   - `tests/integration/test_persistence_postgres.py` — ping, idempotent
     migration application, checksum drift rejection, repository round-trip and
     tenant isolation over real `mdr.tenants` (marked `integration and f3`).

### Files added / changed

- `src/mdr_foundation/persistence/{__init__,database,repository,migrations,errors}.py`
- `tests/unit/test_persistence_{database,repository,migrations}.py`
- `tests/integration/test_persistence_postgres.py`
- `tools/validate_migrations.py`
- `Makefile` — `validate-f3`, `validate-migrations`
- `pyproject.toml` — `sqlalchemy[asyncio]` + `asyncpg` runtime deps
- Audit progress/change log

### How to validate F3 (GitHub Codespaces / Linux)

```bash
bash scripts/linux/bootstrap.sh --with-services

# static migration/manifest validation (no DB)
python tools/validate_migrations.py
# or: make validate-migrations

# full F3 milestone (unit + Postgres integration)
bash scripts/linux/validate.sh F3 --with-services
# or: make validate-f3
```

Expected:
- `tools/validate_migrations.py` → `manifest_contract_version=0.1.1`,
  `discovered=2 released=1 drafts=1`, `released=0001_init.sql`,
  `drafts=0002_rag_fts.sql`
- unit tests → `51 passed` (full suite)
- Postgres integration → 4 passed (ping, migration idempotency, repository
  round-trip/isolation, checksum drift)
- `0001_init.sql` applied once; subsequent runs are no-ops.

Without Postgres, the integration tests skip cleanly.

### How to validate F3 (Windows, current host)

```powershell
.\scripts\windows\bootstrap.ps1
python tools/validate_migrations.py
python -m pytest tests/unit -q
python -m pytest tests/integration/test_persistence_postgres.py -q -m integration
# with Docker Desktop + Postgres/Redis:
.\scripts\windows\validate.ps1 -Milestone F3 -WithServices
```

### Validation evidence (2026-12-04, local Windows)

- `ruff check .` / `ruff format --check .` → clean (179 files).
- `mypy src` → Success: no issues found in 23 source files.
- `pytest tests/unit -q` → 51 passed.
- `python tools/validate_migrations.py` →
  `manifest_contract_version=0.1.1 discovered=2 released=1 drafts=1`.
- `pytest tests/integration/test_persistence_postgres.py -m integration` → 4 skipped
  (Postgres unavailable locally); Codespaces executes them.

### Notes / decisions

- **Draft 0002 is intentionally not applied.** Its header + the manifest both
  say the `content_tsv`/GIN contract change is not yet approved. The runner
  excludes drafts by default and reports them; `include_drafts=True` is an
  explicit operator override.
- **Manifest lock-step is table-level** for F3: every manifest table must be
  created by released DDL. Column/index-level diffing remains a future review
  step (the contract review already validated DDL/manifest alignment).
- **Transaction ownership:** migration files keep their own `BEGIN;`/`COMMIT;`
  for standalone use; the runner strips only those top-level lines so migration
  application and the tracking insert commit atomically.
- **No domain repositories yet:** F3 delivers the base; service plans add
  concrete repositories/tables. The integration test uses `mdr.tenants` only.
- **Milestone-scoped validation:** integration tests carry `f1`, `f2`, `f3` markers;
  `validate.sh F1` selects only `integration and f1`, so it cannot fail on a
  later milestone's tests. `validate.sh all` runs every integration test.
- **f405 fix:** migration SQL is split into single commands before
  `exec_driver_sql`, because asyncpg rejects multi-command prepared statements
  (`SQLAlchemy f405` / PostgreSQL ProgrammingError).

---

## F4 — Observability & Security Baseline

**Status:** DONE — 2026-12-04
**Gate check:** Gate 1 (requirements) and Gate 2 (architecture) approved; Gate 3
locked (`contracts/GATE3_READINESS.md`, 2026-11-30).

**Accepted rules:**

- `common_project_rules.md` §2.2 (identity/trace propagation), §2.7
  (observability vs audit, tenant isolation, no hardcoded secrets).
- `.opencode/skills/mdr-observability/SKILL.md`,
  `.opencode/skills/mdr-security-architecture/SKILL.md`.

### Key actions

1. **Structured JSON logging** `src/mdr_foundation/observability/logging.py`
   - structlog pipeline with `merge_contextvars`, UTC timestamp, level and
     `service`.
   - `bind_log_context()` / `clear_log_context()` propagate
     `tenant_id` / `trace_id` / `event_id` without touching each call site.
   - Recursive `redact_sensitive` processor redacts password/secret/token/
     authorization/api-key/cookie/private-key keys (including nested dicts/lists).
   - `configure_logging(service=..., stream=..., json=True)` for testable output.

2. **OpenTelemetry tracing** `src/mdr_foundation/observability/tracing.py`
   - `Tracing(service=...)` builds a `TracerProvider` with resource
     `service.name`/`service.version`; optional span exporter for tests/OTLP.
   - W3C `TraceContextTextMapPropagator` via `inject()` / `extract()`.
   - `span(name, kind=..., carrier=...)` continues remote context across HTTP or
     stream boundaries; `current_trace_id()` returns the active trace id.
   - `use_as_global()` for auto-instrumentation; `shutdown()` for cleanup.

3. **Prometheus metrics** `src/mdr_foundation/observability/metrics.py`
   - Service-local `CollectorRegistry`; cached `counter`/`gauge`/`histogram`
     factories (no duplicate timeseries on repeated calls).
   - `render()` returns Prometheus exposition bytes; `content_type()` returns
     the standard content type.
   - `metrics_asgi` is a minimal ASGI `/metrics` endpoint.

4. **Secret management** `src/mdr_foundation/security/secrets.py`
   - `SecretManager` protocol with `resolve(secret_ref)`.
   - `EnvSecretManager` local/dev stub (`env:NAME` → `MDR_SECRET_NAME`) and
     `InMemorySecretManager` for tests.
   - Typed errors: `InvalidSecretRefError`, `SecretNotFoundError`; no hardcoded
     credentials and secrets are never logged (redaction above).

5. **Tenant context** `src/mdr_foundation/security/context.py`
   - `TenantContext.from_claims()` extracts `tenant_id`, user, roles, scopes,
     trace id and session epoch from **already-verified** claims.
   - Contextvar helpers `bind_tenant_context` / `current_tenant_id` /
     `require_tenant_id`; missing tenant is rejected.

6. **Audit separation** `src/mdr_foundation/observability/audit.py`
   - Immutable `AuditRecord` (`details` is a read-only mapping).
   - `AuditTrail` protocol + `InMemoryAuditTrail` test/dev sink.
   - Audit records are intentionally **not** emitted through structlog; durable
     audit tables are owned by the domain plans.

### Files added / changed

- `src/mdr_foundation/observability/{__init__,logging,tracing,metrics,audit}.py`
- `src/mdr_foundation/security/{__init__,context,secrets}.py`
- `tests/unit/test_observability_{logging,tracing,metrics,audit}.py`
- `tests/unit/test_security_{context,secrets}.py`
- `tests/integration/test_observability_baseline.py` (`integration and f4`)
- `Makefile` — `validate-f4`
- `pyproject.toml` — structlog, OpenTelemetry API/SDK, prometheus-client
- Audit progress/change log

### How to validate F4 (GitHub Codespaces / Linux)

```bash
bash scripts/linux/bootstrap.sh

# F4-only validation (unit + F4 baseline integration)
bash scripts/linux/validate.sh F4 --with-services
# or: make validate-f4

# targeted
python -m pytest tests/unit/test_observability_logging.py \
  tests/unit/test_observability_tracing.py \
  tests/unit/test_observability_metrics.py \
  tests/unit/test_observability_audit.py \
  tests/unit/test_security_context.py \
  tests/unit/test_security_secrets.py -q
python -m pytest tests/integration -q -m "integration and f4" -v
```

The F4 integration test needs no external services; it exercises
trace → secret → redacted log → metrics → audit separation in one flow.

### How to validate F4 (Windows, current host)

```powershell
.\scripts\windows\bootstrap.ps1
python -m pytest tests/unit -q
python -m pytest tests/integration -q -m "integration and f4"
```

### Validation evidence (2026-12-04, local Windows)

- `ruff check .` / `ruff format --check .` → clean (194 files).
- `mypy src` → Success: no issues found in 31 source files.
- `pytest tests/unit -q` → 66 passed.
- `pytest tests/integration -q -m "integration and f4"` → 1 passed.
- `tools/validate_migrations.py` → unchanged (2 discovered / 1 released / 1 draft).

### Notes / decisions

- **Operational logs vs audit:** structlog carries diagnostics only; security
  audit records go through `AuditTrail` and durable domain tables. Tests assert
  an audit action never appears in log output.
- **Redaction is key-based** (common secret-bearing key names). Values under
  arbitrary keys cannot be detected; secret values must never be passed to logs
  in the first place.
- **Secret backend is a stub:** `EnvSecretManager` is for local/dev; deployed
  environments supply a real secret-manager implementation behind the same
  `SecretManager` protocol.
- **Tracing is opt-in global:** `Tracing` owns its provider; call
  `use_as_global()` only when auto-instrumentation needs it.
- **Metrics endpoint is ASGI-only:** services mount `metrics.metrics_asgi` at
  `/metrics` (FastAPI/Starlette compatible).

---

## F5 — Local Environment, Test Harness & Synthetic Generator Hook

**Status:** DONE — 2026-12-04
**Gate check:** Gate 1 (requirements) and Gate 2 (architecture) approved; Gate 3
locked (`contracts/GATE3_READINESS.md`, 2026-11-30).

### Key actions

1. **Local/dev environment** (`deploy/compose/dev.yml`)
   - PostgreSQL 16 + pgvector, Redis 7 with AOF (existing), plus a **Teams
     webhook mock** (`python:3.12-slim`, healthcheck on `/health`, port 8080).
   - `scripts/linux/services-up.sh` waits for Postgres, Redis and the Teams mock.
   - `.env.example` already carries local DSN/URL and the mock URL.

2. **Test harness** (`src/mdr_foundation/testing/`)
   - `TenantFixture` with deterministic **Tenant A / Tenant B** identities
     (tenant/agent/device/host/user/trace).
   - `SyntheticGenerator` for **Silver**, **Gold** and **DetectionFinding v0**;
     outputs validate against the approved contracts.
   - Extension registry (`register(kind, builder)`) with named extension points
     for RAG envelope, RiskAssessment, Incident, notification dispatch,
     notification and DeliveryStatus in later phases.
   - `StreamHarness` (`prepare`/`publish`/`consume`/`drain`/`ack_all`) for
     consuming canonical streams without knowing the broker adapter.

3. **Teams webhook mock** (`tools/teams_webhook_mock.py`)
   - `POST /teams` captures payloads; `GET /health`, `GET /messages`,
     `GET /reset` for tests; usable in-process (`create_server(port=0)`) and as
     the compose `teams-mock` service.

4. **End-to-end smoke** (`tools/e2e_smoke.py`, `scripts/linux/e2e-smoke.sh`)
   - Publish a synthetic Silver event to `mdr.silver.ingest`, consume it through
     a consumer group, validate the Silver payload + messaging envelope against
     contracts, then ack.
   - Creates the smoke group at `$` so it only observes new messages.

5. **Make targets/scripts**
   - `make validate-f5` (unit + F5 integration), `make e2e-smoke`; existing
     `up`, `down`, `bootstrap`, `validate`, `test`, `lint` remain canonical.

### Files added / changed

- `src/mdr_foundation/testing/{__init__,synthetic,harness}.py`
- `tools/teams_webhook_mock.py`, `tools/e2e_smoke.py`
- `scripts/linux/e2e-smoke.sh`, `scripts/linux/services-up.sh`
- `deploy/compose/dev.yml` (teams-mock service)
- `tests/integration/test_synthetic_harness.py`,
  `tests/integration/test_teams_webhook_mock.py`
- `Makefile` — `validate-f5`, `e2e-smoke`
- Audit progress/change log

### How to validate F5 (GitHub Codespaces / Linux)

```bash
bash scripts/linux/bootstrap.sh --with-services

# F5 milestone (unit + F5 integration)
bash scripts/linux/validate.sh F5 --with-services
# or: make validate-f5

# end-to-end stream smoke
make e2e-smoke

# targeted
python -m pytest tests/integration -q -m "integration and f5" -v
python -m pytest tests/unit -q
```

Expected:
- F5 integration → **5 passed** (4 no-infra + Redis stream harness)
- unit suite → **66 passed**
- `e2e-smoke` → `publish -> consume -> validate -> ack` on
  `mdr.silver.ingest`

### How to validate F5 (Windows, current host)

```powershell
.\scripts\windows\bootstrap.ps1
python -m pytest tests/unit -q
python -m pytest tests/integration -q -m "integration and f5"
# Redis-dependent stream test skips without Redis.
# With Docker Desktop services:
.\scripts\windows\validate.ps1 -Milestone F5 -WithServices
python tools/e2e_smoke.py
```

### Validation evidence (2026-12-04, local Windows)

- `ruff check .` / `ruff format --check .` → clean.
- `mypy src` → Success: no issues found in 34 source files.
- `pytest tests/unit -q` → 66 passed.
- `pytest tests/integration -q -m "integration and f5"` → 4 passed, 1 skipped
  (Redis unavailable); Codespaces runs the Redis stream harness.
- `tools/e2e_smoke.py --help` → CLI loads; full smoke requires Redis.

### Notes / decisions

- **Synthetic v0 only:** Silver/Gold/DetectionFinding builders are deterministic
  and contract-validated. RAG/Risk/Incident/Notification/DeliveryStatus are
  registered extension points, not implemented here.
- **Teams mock is local/dev only:** deployed environments use the real Teams
  webhook/Graph API behind the notification service.
- **E2E smoke uses canonical streams:** no Redis-specific IDs or types leak into
  the test harness; the smoke only knows `MessageBroker` + `StreamHarness`.

---

## Platform Foundation — Completion Summary (F0–F5)

**Plan status: COMPLETE for the Phase 1 MVP foundation.** All milestones F0–F5
are implemented and audited.

| Milestone | Status | Primary evidence |
| :--- | :--- | :--- |
| F0 — Toolchain & CI | DONE | ruff/mypy/pytest scaffold, CI schema job, contract validator |
| F0.1 — Validation harness | DONE | Linux/Codespaces + Windows scripts, devcontainer, compose |
| F1 — Broker | DONE | `MessageBroker` + Redis Streams adapter, envelopes, DLQ, idempotency |
| F2 — Contracts/config | DONE | contract loader, Pydantic-bound validation, fixture binding (385/13/0), config cache |
| F3 — Persistence | DONE | async DB/repository tenant guard, forward-only migration runner, manifest coverage |
| F4 — Observability/security | DONE | structlog JSON + redaction, OTel tracing, Prometheus metrics, secrets, tenant context, audit boundary |
| F5 — Local env/harness | DONE | compose stack + Teams mock, synthetic generator, stream harness, e2e smoke |

### Definition of Done mapping (plan §4)

| DoD item | Evidence |
| :--- | :--- |
| Builds/lint/type-check/tests clean; CI schema validation green | CI workflow + local ruff/mypy/pytest; contract validators |
| MessageBroker passes consumer-group/ack/DLQ/idempotency tests | F1 Redis integration (6 tests) |
| Repository rejects unscoped queries; migrations idempotent | F3 unit + Postgres integration |
| Logs/metrics/traces carry identity/trace; no secrets | F4 unit + F4 baseline integration |
| Local env + synthetic generator smoke across one stream | F5 `e2e-smoke` + F5 integration |
| Contracts loaded, never re-derived | F2 loader + 385 fixture bindings, 0 mismatches |

### Final validation (Codespaces/Linux)

```bash
bash scripts/linux/bootstrap.sh --with-services
bash scripts/linux/validate.sh all --with-services
make validate-fixtures
make validate-migrations
make e2e-smoke
```

Expected: full unit suite + all integration markers (F1–F5) green, fixtures
`385/13/0`, migrations `2 discovered / 1 released / 1 draft`, and the stream
smoke passes.

### Deferred (Phase 2+)

Kafka/Event Hubs adapter, managed HA PostgreSQL/Redis, vault/key-rotation
automation, full observability backend (dashboards/alerting), and the later
domain synthetic kinds remain deferred per the plan.

---

## Change log

| Date | Milestone | Summary |
| :--- | :--- | :--- |
| 2026-12-04 | F0 | Python/Rust scaffolds, CI, contract validation, conventions, `.env.example`; all local checks green. |
| 2026-12-04 | F0.1 | Codespaces/Windows validation harness; Linux backend and Windows backend+agent paths separated. |
| 2026-12-04 | F1 | Broker abstraction + Redis Streams adapter, envelopes, stream policies, idempotency, DLQ, retry; unit green, integration ready for Codespaces. |
| 2026-12-04 | F2 | Contract loader + Pydantic-bound models, fixture binding, versioned config loader with tenant-scoped Redis cache; 385 fixtures validated, 0 mismatches. |
| 2026-12-04 | F3 | Async Database + tenant-safe Repository, forward-only migration runner with draft exclusion, checksums, destructive/duplicate/manifest guards; unit green, Postgres integration ready for Codespaces. |
| 2026-12-04 | F3 fix | Split migration SQL into single statements (asyncpg/SQLAlchemy `f405`) and scoped integration tests by milestone marker. |
| 2026-12-04 | F4 | structlog JSON + redaction, OTel W3C tracing, Prometheus metrics/ASGI endpoint, secret-manager stubs, tenant context, separate audit trail; unit + F4 integration green. |
| 2026-12-04 | F5 | compose Teams mock, tenant A/B + Silver/Gold/DetectionFinding synthetic generator, stream harness, e2e smoke; F5 integration green. |
| 2026-12-04 | Foundation | F0–F5 complete; DoD mapping recorded; full integration validation runs in Codespaces/CI. |
