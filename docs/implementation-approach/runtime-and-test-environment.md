# Runtime & Test Environment — Reference (Phase 1 Windows MVP)

This file defines where each implementation plan runs and how acceptance is
performed. It complements [`README.md`](./README.md) (execution schedule).

**Verdict:** GitHub Codespaces is the primary Linux dev/acceptance environment for
backend, RAG, notification, and console work. It **cannot** validate Windows
endpoint behavior (ETW, Windows Event Log, SCM service lifecycle, DPAPI/CNG,
Defender). Those require a Windows 10/11 VM or self-hosted Windows runner.

---

## 1. Hybrid Topology

| Lane | Runtime | Used for |
| :--- | :--- | :--- |
| **L1 — Codespaces** | Ubuntu devcontainer + Docker Compose | Python services, normalization, detection, risk, RAG, incident, notification, console backend/frontend, most integration tests |
| **L2 — Windows VM / self-hosted runner** | Windows 10/11 + Rust toolchain + admin | Rust agent, ETW/Event Log/Service/DPAPI, gateway<->agent E2E, Windows acceptance |
| **L3 — GitHub Actions** | `ubuntu-latest` + `windows-latest` matrix + service containers | Contract/schema validation, lint/type-check, unit/stage tests, packaging |
| **L4 — Staging (Phase 6, optional)** | Linux containers + one Windows VM in the same network/VNet | Full E2E, cross-tenant/security/performance |

Do not attempt Windows agent tests inside Codespaces or Windows containers.

---

## 2. Codespaces Baseline

### 2.1 Devcontainer / services
- Ubuntu 22.04/24.04 base with Python 3.12, Node 20, Rust, Docker-in-Docker.
- PostgreSQL 16 with **pgvector** (`pgvector/pgvector:pg16`) for RAG.
- Redis 7 with `--appendonly yes` (Streams + AOF).
- Teams webhook **mock**; secret-manager **stub**; LLM **mock or approved provider**.
- Ports: 5432 (PG), 6379 (Redis), 8000 (API), 5173 (UI), WS, mock endpoints.

### 2.2 Database baseline
- Apply `db/migrations/0001_init.sql`.
- Apply `db/migrations/0002_rag_fts.sql`; enable pgvector before RAG.
- Seed deterministic tenant A/B data; use the synthetic generator fixtures.

### 2.3 Machine size
| Work | Recommended |
| :--- | :--- |
| Phase 0, 1, 4, 5 | 4-core / 16 GB, 64 GB disk |
| Phase 2 (embeddings/rerank), Phase 6 | 8-core / 32 GB, or externalize LLM/embeddings |
| Default 2-core | Too tight for PG + Redis + services + caches |

### 2.4 Practices
- Use prebuilds; cache pip/cargo/npm and embedding models in persistent volumes.
- Codespaces storage is ephemeral unless volumes are configured.
- Use Codespaces secrets only for approved LLM/Teams credentials; never commit secrets.
- Use `cargo check`/`cargo test` on Linux only for non-Windows code paths.
- Each resource uses their own Codespace; integrate via branches/PRs.
- One plan in progress per Codespace (per README).

---

## 3. Per-Phase Runtime Plan

| Phase | Primary runtime | Services/toolchain | Windows needed? | Acceptance |
| :--- | :--- | :--- | :--- | :--- |
| **0 — Foundations** | Codespaces 4c/16GB | Compose PG+Redis, Python/Rust/Node, CI, mocks | No (agent scaffold only) | Env up, fixtures validate, foundation tests |
| **1 — Detection + Normalization** | Codespaces 4c/16GB | PG+Redis, Python | No (synthetic Silver/Gold) | Stage integration, tenant isolation, schema validation |
| **2 — Risk + RAG core** | Codespaces 8c/32GB (or 4c + external LLM) | PG+**pgvector**, Redis, embedding model, LLM mock/provider | No | Risk determinism; RAG retrieval/rerank/generation tests |
| **3 — Incident + Gateway** | Split: Codespaces for gateway backend; **Windows VM** for agent | PG+Redis on Linux; Windows Rust/ETW/SCM | **Yes** for agent H0–H8 | Gateway acceptance in Codespaces; agent + WSS E2E on Windows VM |
| **4 — Notification core + Console foundation** | Codespaces 4c/16GB | PG+Redis, Teams mock, WS, auth | No | Notification pipeline, auth/RBAC/WS, browser checks |
| **5 — Notification surface + RAG integration + Console experience** | Codespaces 4c/16GB (8c if embeddings) | PG+pgvector, Redis, Playwright, RAG | No (unless agent E2E) | Console read/workflow, WS/catch-up, RAG enrichment |
| **6 — E2E hardening** | Hybrid: Linux services + Windows VM | Full stack; staging network | **Yes** for agent path | Full Agent->Gateway->...->Console UC-01..06; cross-tenant/security/perf |

---

## 4. Acceptance Strategy

### 4.1 L1 — Codespaces acceptance
- Per-plan unit + stage-integration tests (`pytest`).
- Contract/fixture validation in CI and locally.
- Tenant isolation checks (data, streams, cache, logs).
- Browser/E2E checks via Playwright where applicable.
- Compose services identical to CI service containers.
- Covers Phases 0, 1, 2, 4, 5 and the gateway half of Phase 3.

### 4.2 L2 — Windows VM acceptance
- `cargo test`; Windows service install/start/stop; graceful shutdown.
- ETW session lifecycle; Windows Event Log bookmarks/continuity.
- Defender/PowerShell event decoding; DPAPI/CNG credential store.
- WSS registration/reconnect; priority buffer/ack-before-delete.
- Required for Phase 3 agent and Phase 6 agent E2E.

### 4.3 L3 — CI gates
- `ubuntu-latest` matrix: Python/TS lint/type-check/unit, schema/fixture validation.
- `windows-latest`: Rust build/unit. Hosted runners are **not reliable** for real
  ETW/Defender/Security log/service lifecycle; use L2 for those.
- Packaging check; dependency/license scan.

### 4.4 L4 — Cross-environment E2E
- Run Windows agent + gateway against Linux services on a private network/VPN, or
  run Linux services in Docker Desktop/WSL2 on the Windows VM for a self-contained
  E2E.
- Avoid exposing Codespaces ports publicly.
- Phase 6 runs UC-01..UC-06, cross-tenant isolation, retry/DLQ, performance.

---

## 5. Constraints & Mitigations

| Constraint | Mitigation |
| :--- | :--- |
| Codespaces is Linux-only | Windows VM/self-hosted runner for agent/ETW/SMC/DPAPI |
| Hosted `windows-latest` lacks real Defender/Event Log fidelity | Self-hosted Windows 10/11 VM for acceptance |
| Default Codespace is small | 4c/16GB min; 8c/32GB for RAG; prebuilds + caches |
| Ephemeral storage | Persistent volumes for DB/embedding cache; seed scripts |
| Idle stop/timeouts | Prebuild; stop after use; CI for long-running jobs |
| LLM/Teams egress and secrets | Mocks by default; Codespaces secrets only when required |
| Rust target/caches large | `sccache`, clean caches, larger disk |
| Cross-tenant/security tests | Tenant A/B fixtures in Codespaces; full isolation in Phase 6 |

---

## 6. Quick Start Checklist (per phase)

- [ ] Codespace created from the shared devcontainer/prebuild.
- [ ] Compose up: PostgreSQL (pgvector) + Redis 7 (AOF).
- [ ] Migrations applied (`0001`, `0002` when RAG is in scope).
- [ ] Mock Teams/secret-manager/LLM configured.
- [ ] Synthetic fixtures for the phase loaded/validated.
- [ ] Only the assigned plan's services are running.
- [ ] Acceptance commands run: lint/type-check, unit, stage integration, tenant isolation.
- [ ] Windows-dependent steps routed to the Windows VM (Phase 3/6).
