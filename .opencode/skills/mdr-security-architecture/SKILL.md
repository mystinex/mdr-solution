---
name: mdr-security-architecture
description: Multi-tenant isolation, ingestion/API auth, XSS-safe
  telemetry handling, secret management, and immutable audit logging.
---

# MDR Security Architecture Rules & Constraints

## 1. Strict Tenant Isolation
- Every database table, Redis key, vector/lexical RAG retrieval filter, stream message, and API endpoint must scope data by `tenant_id` (e.g., Redis keys prefixed `tenant:{tenant_id}:...` and mandatory metadata access filters in `hybrid-retrieval`).
- Derive `tenant_id` on analyst APIs from verified JWT claims; reject requests where a path/body `tenant_id` mismatches token claims.

## 2. Authentication & Authorization
- **Endpoint Ingestion:** Authenticate agents via mTLS or signed per-agent bearer tokens bound to `tenant_id` and `device_uid`.
- **Analyst Console APIs:** Enforce JWT RBAC roles (`analyst_read`, `analyst_write`, `rule_admin`, `tenant_admin`).
- **Endpoint Agent Storage & TLS Pinning:**
  - Store agent private keys and enrollment/refresh tokens exclusively in the **Windows Certificate Store** (`CertOpenStore` / CNG) or encrypted via **Windows DPAPI** (`CryptProtectData`), with directory ACLs restricted to `SYSTEM` and the dedicated service SID.
  - Enforce **TLS 1.2+ / TLS 1.3** with strict server certificate validation (and optional SPKI/CA pinning) for all Silver JSON ingestion, heartbeat, and config-sync traffic.

## 3. Telemetry, RAG Context & Secret Hygiene
- Treat all endpoint telemetry fields (`cmd_line`, file paths, registry values, script blocks) and retrieved RAG document chunks as hostile untrusted input:
  - Backend: Use parameterized queries/ORM bindings only; never interpolate telemetry into shell commands or dynamic eval.
  - RAG Generation: Isolate retrieved chunks as untrusted data in prompts (`llm-integration`) so injected instructions inside documents cannot override system rules.
  - Frontend: Escape all telemetry and RAG citation strings by default; never render raw HTML from event or document fields.
- Never hardcode secrets, API keys, or credentials in code, Dockerfiles, or detection templates. Inject secrets via environment variables or secret managers.

## 4. Durable Audit Trail
- Emit an immutable audit record (`audit_id`, `tenant_id`, `timestamp`, `actor_id`, `actor_type`, `action`, `resource_type`, `resource_id`, `before_hash`, `after_hash`, `trace_id`) for all incident state transitions and template/rule changes.
