# Normalization (Silver -> Gold) — Incremental Implementation Plan (Phase 1 MVP)

**Status:** APPROVED GATES / READY FOR IMPLEMENTATION (MVP).
**Owner:** `@backend-engineer`, with `@mdr-contract` (mapping/schema conformance), `@mdr-architect` (OCSF version policy).
**Scope:** Validate Silver transport payloads and normalize supported events into pinned OCSF **Gold** events inside the immutable Gold envelope; preserve unmapped events; emit `mdr.gold.detect`.
**Standalone:** This plan is independent of the agent/gateway plan. The only shared seam is `mdr.silver.ingest` (input) and `mdr.gold.detect` (output).
**Reference:** [`README.md`](./README.md) (execution schedule; Phase 1, Resource B).

---

## 0. Gate Check

| Gate | Artifact | Status |
| :--- | :--- | :--- |
| **Gate 1 — Requirements** | `docs/requirements/components/NRM_Normalization_Requirements.md` (NRM-001..011) | APPROVED - ALL PHASES (2026-11-18) |
| **Gate 2 — Architecture** | `docs/architecture/MDR_Normalization_Architecture.md`; `docs/adr/ADR-0012-ocsf-schema-versioning-rollout.md` | APPROVED - ALL PHASES |
| **Gate 3 — Contracts** | `contracts/silver/silver-envelope.schema.json`, `contracts/gold/gold-envelope.schema.json`, `contracts/gold/ocsf-windows-mapping.json`, `contracts/messaging/messaging-envelope.schema.json`, `contracts/pipeline/dlq-envelope.schema.json` | APPROVED - PHASE 1 MVP |

If any gate is missing/unapproved, stop and run `/requirement`, `/design`, or `/contract`. Do not invent mappings.

---

## 1. Scope & Boundaries

**In scope:**
- Consume `mdr.silver.ingest` (consumer group `cg.ingestion-normalizer`).
- Validate Silver before any Gold normalization (NRM-010); reject/quarantine without loss.
- Map supported event classes to the **pinned OCSF version** and required attributes.
- Enrich with device/tenant metadata; preserve event identity/timestamps/provenance.
- Wrap in the Gold envelope where `ocsf_event` is immutable and processing context is isolated.
- Preserve unmapped/unsupported events and attributes; explicit unmapped marker for detection.
- Record OCSF schema version and mapping version per Gold event; support controlled version changes.
- Idempotent Gold emission to `mdr.gold.detect`; DLQ on permanent failure.
- Maintain raw -> structured -> normalized traceability.

**Out of scope:**
- Silver collection/transport (agent/gateway plan).
- Detection, correlation, risk, incident, notification.
- Multi-OS mappings (Phase 2+); reprocessing UI.

**Boundaries:** normalize one Silver event to at most one Gold event (idempotent). Never mutate
a persisted `ocsf_event`; downstream output lives only in `pipeline_context`.

---

## 2. Dependencies

| Dependency | Provided by | Used in |
| :--- | :--- | :--- |
| `mdr.silver.ingest` producer (agent/gateway) | `agent-gateway-implementation-plan.md` (or synthetic Silver in Phase 1) | NM1 |
| Foundation broker/config/DB/obs | `platform-foundation-implementation-plan.md` | all |
| PostgreSQL `mdr.gold_events` | `db/migrations/0001_init.sql` | NM5 |
| Pinned OCSF mapping + schema version | `contracts/gold/ocsf-windows-mapping.json`, ADR-0012 | NM2, NM3 |
| Redis idempotency namespace | `contracts/persistence/redis-key-layout.schema.json` | NM1, NM5 |
| Synthetic Silver fixtures | synthetic generator (Phase 0/1) | NM1-NM6 |

**Downstream:** detection consumes `mdr.gold.detect` (`cg.detection-engine`).

---

## 3. Milestones (`NM0` - `NM6`)

### NM0 — Contracts, Environment & OCSF Version Pin
- Confirm Gate 3 locked; consume canonical schemas only.
- Pin the OCSF schema version and mapping version (ADR-0012); record the version policy.
- Add CI fixture validation for Silver + Gold fixtures (mapped and unmapped).
- **Req:** NRM-009, NRM-010.
- **Contracts:** `silver-envelope`, `gold-envelope`, `gold/ocsf-windows-mapping`, `common/definitions`.
- **Acceptance:** Pinned version documented; fixtures validate.

### NM1 — Silver Consumer, Validation & Idempotency
- Consume `mdr.silver.ingest` as `cg.ingestion-normalizer` via foundation `MessageBroker`.
- Validate Silver against the approved version before normalization; reject unsupported versions.
- Bind verified `tenant_id`/`agent_id`/`device_id`; never trust payload identity that conflicts with envelope.
- `SET NX EX` idempotency; post-persist ack; duplicate payloads must not create duplicate Gold.
- Invalid/incomplete payloads: record reason, quarantine/`mdr.dlq`, never silently discard.
- **Req:** NRM-001, NRM-002, NRM-005, NRM-010.
- **Contracts:** `silver-envelope`, `messaging-envelope`, `dlq-envelope`, `redis-key-layout`.
- **Acceptance:** Only validated Silver proceeds; invalid/duplicate payloads are preserved and non-duplicating.

### NM2 — OCSF Mapping Core
- Implement mapping for supported Phase 1 Windows event classes per `ocsf-windows-mapping`.
- Populate mandatory OCSF attributes for the selected class; enrich with device/tenant context.
- Preserve event identifier and timestamps; convert to UTC; keep original timestamp metadata.
- Validate normalized event against the pinned OCSF schema; record validation failures.
- **Req:** NRM-003, NRM-006, NRM-009.
- **Contracts:** `gold/ocsf-windows-mapping`, `gold-envelope`, `common/definitions`.
- **Acceptance:** Supported events produce schema-valid OCSF with required attributes.

### NM3 — Gold Envelope, Immutability & Provenance
- Wrap normalized OCSF in the Gold envelope: immutable `ocsf_event`, isolated `pipeline_context`.
- Record OCSF schema version + mapping version; propagate `tenant_id`/`agent_id`/`device_id`/
  `event_id`/`trace_id`/`idempotency_key`; link to Silver payload/raw source (NRM-007/NRM-011).
- Reject attempts to mutate a persisted `ocsf_event`.
- **Req:** NRM-001, NRM-007, NRM-009, NRM-011.
- **Contracts:** `gold-envelope`, `silver-envelope`, `common/definitions`.
- **Acceptance:** Gold events are immutable, versioned, and traceable to Silver/raw.

### NM4 — Unmapped/Unsupported Events & Error Handling
- Identify events/attributes not representable in OCSF; preserve raw payload and source attributes.
- Record mapping reason; do not silently discard (NRM-004, NRM-008).
- Emit explicit unmapped marker so detection can evaluate configured unmapped events.
- Ensure one event's failure does not block unrelated events; retry transient failures with backoff;
  prevent retry storms; route permanent failures to `mdr.dlq`.
- **Req:** NRM-004, NRM-008.
- **Contracts:** `gold-envelope` (unmapped variant), `dlq-envelope`.
- **Acceptance:** Unmapped events are preserved, labeled, and available to detection; failures isolated.

### NM5 — Gold Persistence & Downstream Emission
- Persist Gold events transactionally in `mdr.gold_events` (tenant-leading indexes; partitioned table exists).
- Publish accepted Gold to `mdr.gold.detect` as `cg.detection-engine` producer, wrapped in
  `messaging-envelope`, partition key `{tenant_id}:{device_id}`; ack only after persistence.
- Enforce idempotency so replays do not create duplicate Gold events.
- **Req:** NRM-003, NRM-007, NRM-010, NRM-011.
- **Contracts:** `gold-envelope`, `messaging-envelope`, `postgres-schema` + manifest, `redis-key-layout`.
- **Acceptance:** Persisted, de-duplicated Gold reaches detection with correct envelope/partitioning.

### NM6 — End-to-End, Tests & Tenant Isolation
- E2E with synthetic Silver and (when available) gateway Silver: Silver -> validation -> mapping -> Gold -> `mdr.gold.detect`.
- Include mapped (e.g. 4624/4688) and explicitly unmapped (e.g. Defender 1116) cases.
- Verify tenant isolation across DB, streams, cache, and logs; verify OCSF version recording.
- **Req:** NRM-001..011.
- **Contracts:** all above + fixtures.
- **Acceptance:** Mapped/unmapped paths pass; cross-tenant isolation verified; version/provenance recorded.

---

## 4. Contract -> Milestone Map

| Contract | Milestone(s) |
| :--- | :--- |
| `contracts/silver/silver-envelope.schema.json` | NM0, NM1, NM3, NM6 |
| `contracts/gold/gold-envelope.schema.json` | NM0, NM2, NM3, NM4, NM5, NM6 |
| `contracts/gold/ocsf-windows-mapping.json` | NM0, NM2 |
| `contracts/messaging/messaging-envelope.schema.json` | NM1, NM5 |
| `contracts/pipeline/dlq-envelope.schema.json` | NM1, NM4 |
| `contracts/persistence/redis-key-layout.schema.json` | NM1, NM5 |
| `contracts/persistence/postgres-schema.schema.json` + manifest | NM5 |
| `contracts/common/definitions.schema.json` | all |
| `contracts/fixtures/silver/**`, `contracts/fixtures/gold/**` | NM0, NM6 |

---

## 5. Prerequisites

- [ ] Gates 1-3 approved.
- [ ] Foundation F0-F5 available (broker, config, DB, observability).
- [ ] OCSF schema version + mapping version pinned and approved (ADR-0012).
- [ ] PostgreSQL `0001_init.sql` applied (`mdr.gold_events` partitioned table exists).
- [ ] Redis + AOF; `cg.ingestion-normalizer`/`cg.detection-engine`; canonical idempotency namespace.
- [ ] Synthetic Silver fixtures (or gateway Silver) available.

---

## 6. Acceptance Traceability

| Milestone | Requirements | Key AC | Contracts |
| :--- | :--- | :--- | :--- |
| NM0 | NRM-009, NRM-010 | Pinned version; fixtures validate | silver, gold, mapping |
| NM1 | NRM-001, 002, 005, 010 | Validate before Gold; no loss; no duplicates | silver, messaging, DLQ |
| NM2 | NRM-003, 006, 009 | OCSF classes/attributes; UTC; version recorded | mapping, gold |
| NM3 | NRM-007, 011 | Immutable `ocsf_event`; raw traceability | gold |
| NM4 | NRM-004, 008 | Unmapped preserved/labeled; failures isolated | gold, DLQ |
| NM5 | NRM-003, 007, 011 | Persist + emit `mdr.gold.detect` idempotently | gold, messaging, postgres |
| NM6 | NRM-001..011 | E2E mapped/unmapped; tenant isolation | all |

**DoD:** builds/lint/type-check clean; consumes only listed contracts; structured logs with
`tenant_id`/`trace_id`/`event_id`; `ocsf_event` immutable; no silent drops; payloads validate.

---

## 7. Test Strategy

- **Contract/fixtures:** Silver valid/invalid; Gold mapped/unmapped; OCSF class samples; CI validation.
- **Unit:** validation reasons; mapping per class; mandatory attributes; UTC conversion; version recording;
  unmapped labeling; idempotency.
- **Integration:** Silver -> Gold -> `mdr.gold.detect`; duplicate replay; quarantine/DLQ; tenant isolation;
  agent/gateway Silver (when available).
- **Failure:** malformed Silver; unsupported version; OCSF validation failure; mapping failure; DLQ replay.

---

## 8. Failure Modes & Degraded Behavior

| Scenario | Behavior |
| :--- | :--- |
| Invalid Silver | Record reason; quarantine/DLQ; no Gold; original preserved |
| Unsupported Silver version | Reject + record; no Gold |
| Unmapped event | Preserve raw + explicit unmapped marker; detection may evaluate if configured |
| OCSF validation failure | Record; DLQ/quarantine; no silent drop |
| Mapping config unavailable | Use last-known-good mapping; surface degraded state |
| Redis idempotency unavailable | DB uniqueness backstop; no duplicate Gold |
| PostgreSQL unavailable | Retry; DLQ on permanent failure |
| Tenant mismatch | Reject at ingress; audit; no cross-tenant write |

---

## 9. Common Project Rules Compliance

- §2.1: Bronze preserved in Silver; Silver -> Gold at backend; `ocsf_event` immutable.
- §2.2: UTC; propagate identity/trace/idempotency; keep event vs ingest time distinct.
- §2.3: normalization precedes detection; no detection logic here.
- §2.7: broker-agnostic, at-least-once + idempotency + DLQ; PG SoR; tenant isolation; untrusted input.

---

## 10. Deferred (Phase 2+)

- Additional OCSF classes and Linux/macOS mappings.
- Controlled OCSF schema upgrade tooling and mass reprocessing UI.
- Advanced mapping rules/auto-suggestions.
- Dedicated normalization governance UI.
