# Platform Foundation — Incremental Implementation Plan (Phase 1 MVP)

**Status:** APPROVED GATES / READY FOR IMPLEMENTATION (MVP).
**Owner:** Joint (`@backend-engineer` + assigned resource); `@mdr-contract` validates schemas; `@cicd-engineer` owns CI.
**Scope:** Shared backend infrastructure that every Phase 1 service consumes. No product behavior; no detection/scoring/incident/notification domain logic.
**Reference:** [`README.md`](./README.md) (execution schedule). This plan is **Phase 0**.

---

## 0. Gate Check

This is cross-cutting infrastructure, so it does not add a product requirement.
It is governed by:

- `common_project_rules.md` (especially §2.2 time/identity, §2.7 messaging/persistence/security/observability).
- ADR-0007 (Redis Streams -> Kafka seam), ADR-0009 (PostgreSQL SoR), ADR-0011 (tenant isolation), ADR-0032 (FastAPI).
- Approved Gate 3 contracts: `contracts/messaging/messaging-envelope.schema.json`, `contracts/pipeline/dlq-envelope.schema.json`, `contracts/persistence/redis-key-layout.schema.json`, `contracts/persistence/postgres-schema.schema.json` + manifest, `contracts/common/definitions.schema.json`.
- Existing DB baseline `db/migrations/0001_init.sql` (do not re-create tables).

If the component plans' gates are missing/unapproved, stop and run the relevant `/requirement`, `/design`, or `/contract`.

---

## 1. Milestones (`F0` - `F5`)

### F0 — Repository, Toolchain & CI Baseline
**Owner:** Joint.
- Python 3.12 project scaffold: `pyproject.toml`, ruff, mypy, pytest; package layout per service.
- Rust scaffold placeholder for the endpoint agent (workspace membership only; agent implementation is in the agent/gateway plan).
- CI pipeline: lint, type-check, unit tests, JSON schema/fixture validation, dependency/license scan.
- Branch/ownership conventions; no secrets in repo; `.env.example` only.
- **Acceptance:** empty services build/lint/test; CI green; schema validation job exists.

### F1 — Broker Abstraction & Redis Streams Adapter
**Owner:** Joint.
- Define a broker-agnostic `MessageBroker` interface: publish, consume (consumer group), ack, retry/backoff, DLQ, idempotency.
- Redis Streams adapter: canonical logical streams (`mdr.silver.ingest`, `mdr.gold.detect`,
  `mdr.findings.risk`, `mdr.incidents.build`, `mdr.notifications.dispatch`, `mdr.dlq`),
  consumer groups (`cg.<service>`), `XAUTOCLAIM` recovery, bounded `MAXLEN`, `SET NX EX`
  idempotency keys, post-persistence ack.
- Envelope helpers for `messaging-envelope` + `dlq-envelope`; partition key support.
- Tests: publish/consume round-trip, consumer-group ack, redelivery, idempotent replay,
  DLQ routing, prefixing/tenant isolation, adapter swap seam.
- **Acceptance:** services can publish/consume canonical streams without knowing Redis.

### F2 — Configuration, Schema Validation & Contract Loading
**Owner:** Joint + `@mdr-contract`.
- JSON Schema (2020-12) validator + Pydantic v2 model generation/validation for approved contracts.
- Contract loader keyed by repo-relative path; fail fast on unknown/invalid `x-contract-version`.
- Config loader for versioned JSON config instances (e.g. `configs/risk-scoring/`,
  detection content, consolidation policy, notification throttle) with schema binding.
- Tenant-scoped config cache using `tenant:{tenant_id}:cfg:{resource}:{version}` (5-min TTL).
- Tests: valid/invalid fixtures, unsupported-version rejection, config cache expiry.
- **Acceptance:** no service hand-parses a contract; fixtures validate consistently.

### F3 — Persistence Base, Repositories & Migrations
**Owner:** Joint.
- Async SQLAlchemy + `asyncpg` engine/session management; transaction helpers.
- Repository base enforcing `tenant_id` scoping and parameterized queries.
- Migration runner for `db/migrations/`; apply `0001_init.sql` baseline; support
  forward-only deltas; keep `postgres-schema.manifest.json` in lock-step.
- Single migration reviewer rule; no duplicate tables; no destructive edits.
- Tests: repository round-trip, tenant-isolation query guard, migration idempotency,
  connection retry/pool behavior.
- **Acceptance:** services get a consistent, tenant-safe persistence layer.

### F4 — Observability & Security Baseline
**Owner:** Joint.
- structlog JSON logging with `tenant_id`/`trace_id`/`event_id`/`service`; no secrets.
- OpenTelemetry trace propagation across HTTP, streams, and DB; Prometheus metrics endpoint.
- Secret-manager interface + local/dev stub; no hardcoded credentials; `secret_ref` resolution.
- Tenant context helper derived from verified claims (consumed by API/gateway plans).
- Separate operational telemetry from durable security/audit records.
- Tests: log redaction, trace propagation, metrics scrape, secret-ref resolution.
- **Acceptance:** every service emits consistent telemetry and resolves secrets safely.

### F5 — Local Environment, Test Harness & Synthetic Generator Hook
**Owner:** Joint + generator owner.
- Local/dev environment: PostgreSQL, Redis (Streams + AOF), secret-manager stub, Teams webhook mock.
- Test harness: contract fixture validator, stream integration harness, tenant A/B fixtures.
- Wire the synthetic generator (single owner) for Silver/Gold/DetectionFinding v0; extension points
  for RAG envelope, RiskAssessment, Incident, dispatch, Notification/DeliveryStatus in later phases.
- Make targets/scripts for `up`, `test`, `lint`, `validate`, `e2e-smoke`.
- **Acceptance:** a new service can run locally, consume a canonical stream, validate payloads,
  and pass unit/integration tests without external infrastructure.

---

## 2. Contract -> Milestone Map

| Contract | Milestone(s) |
| :--- | :--- |
| `contracts/common/definitions.schema.json` | F2 |
| `contracts/messaging/messaging-envelope.schema.json` | F1 |
| `contracts/pipeline/dlq-envelope.schema.json` | F1 |
| `contracts/persistence/redis-key-layout.schema.json` | F1, F2 |
| `contracts/persistence/postgres-schema.schema.json` + manifest | F3 |
| All approved component contracts (loader) | F2 |
| `contracts/fixtures/**` | F2, F5 |

---

## 3. Prerequisites

- [ ] Gates for the component plans approved.
- [ ] Phase 0 decisions closed (G4, severity casing, `mixed` aggregation, WS channel,
      default weights/ranges) or explicitly deferred.
- [ ] PostgreSQL and Redis 7 (Streams + AOF) available; secret manager/stub chosen.
- [ ] Teams webhook mock available for notification tests.
- [ ] Python 3.12 and Rust toolchain available (Rust only for agent scaffold).

---

## 4. Definition of Done

- Builds/lint/type-check/tests clean; CI schema validation green.
- `MessageBroker` adapter passes consumer-group/ack/DLQ/idempotency tests.
- Repository base rejects unscoped queries; migrations idempotent.
- Logs/metrics/traces emit `tenant_id`/`trace_id`/`event_id`; no secrets.
- Local environment and synthetic generator can run a smoke test end-to-end across one stream.
- Contracts are loaded, never re-derived.

---

## 5. Risks & Degraded Behavior

| Risk | Mitigation |
| :--- | :--- |
| Foundation becomes a bottleneck | Time-box to Phase 0; expose minimal stable interfaces first. |
| Two people build overlapping infra | Joint ownership + one owner per module; review before Phase 1. |
| Redis/Kafka portability drift | Broker interface is the only seam; no Redis types leak into domain code. |
| Migration conflicts | Single reviewer; forward-only; manifest updated with each migration. |
| No secrets in dev | Stub secret manager; real refs only in deployed environments. |

---

## 6. Deferred (Phase 2+)

- Kafka/Event Hubs adapter (ADR-0007 thresholds).
- Managed HA PostgreSQL/read replicas; Redis Cluster.
- Centralized secrets vault and key rotation automation.
- Full observability backend (dashboards/alerting) beyond metrics/logs/traces.
