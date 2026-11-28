---
name: mdr-system-architecture
description: Platform-wide topology, Bronze/Silver/Gold data layers,
  MVP single-host to Azure scale-out constraints, and ADR governance.
---

# MDR System Architecture Rules & Constraints

## 1. Scope & Bronze / Silver / Gold Data Layers
- **Scope Evolution:** Build for **Windows endpoints** (Event Log & ETW) in the MVP while keeping backend schemas, OCSF normalization, and detection engines OS-agnostic so **Linux/macOS endpoints and servers** can onboard via new agent collectors and OCSF mappings without core rewrites.
- **Data Layers & Ownership:**
  - **Bronze (Raw Endpoint Source):** Original unmodified OS telemetry (e.g., raw Windows Event Log XML or ETW event) captured at the endpoint before decoding.
  - **Silver (Agent-Enriched JSON Transport):** Created by the endpoint agent—decodes Bronze telemetry into structured JSON, attaches agent/host/tenant metadata (`tenant_id`, `agent_id`, `device_id`, `event_time`, source channel/provider), buffers locally, and transmits securely to the backend.
  - **Gold (Normalized OCSF & Incidents):** Created at the backend ingestion boundary—validates Silver JSON payloads, retains Silver/Bronze traceability references, normalizes events into the pinned **OCSF** version, and wraps them in the immutable processing envelope before threat detection, correlation, scoring, and incident creation run.

## 2. Deployment & Evolution Posture
- **MVP Baseline:** Target a single-host deployment running separately managed containers/processes (e.g., Docker Compose) backed by Redis (Streams + state cache) and relational/document storage.
- **Azure Scale-Out Seams:** Keep services stateless (externalizing correlation windows and deduplication state to Redis/DB), use broker abstractions (Redis Streams portable to Kafka/Event Hubs), and configure all dependencies via environment variables so services scale horizontally on Azure Container Apps or AKS without code rewrites.

## 3. Architectural Decision Records (ADRs)
- Record significant decisions in `docs/adr/ADR-XXXX-<slug>.md` with: Context, Options Considered, Decision, Trade-offs, Security/Failure Impact, and Migration Path.
- Never introduce new infrastructure components (e.g., search clusters, graph DBs, service meshes) unless MVP requirements cannot be met without them.
