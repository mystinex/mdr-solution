---
name: windows-service-lifecycle
description: Windows Service Control Manager (SCM) lifecycle, graceful
  shutdown, crash recovery, resource throttling, and heartbeat rules.
---

# Windows Service Lifecycle & Resilience Rules

## 1. SCM Integration & Graceful Shutdown
- Register properly with the Windows Service Control Manager (`SERVICE_WIN32_OWN_PROCESS`) and report `SERVICE_START_PENDING`, `SERVICE_RUNNING`, `SERVICE_STOP_PENDING`, and `SERVICE_STOPPED` transitions accurately with valid `dwWaitHint` checkpoints.
- Handle `SERVICE_CONTROL_STOP` and `SERVICE_CONTROL_SHUTDOWN` by:
  1. Stopping new Event Log / ETW ingestion callbacks.
  2. Closing ETW trace sessions cleanly (`ControlTrace(..., EVENT_TRACE_CONTROL_STOP)`).
  3. Flushing in-memory Silver JSON batches to the local disk spool within the SCM shutdown timeout budget.

## 2. Crash Recovery & Resource Guardrails
- Configure Windows Service failure actions (`sc failure` / service installer) for automatic restart on crash with reset periods and escalation backoff.
- Enforce self-protection and host friendliness:
  - Run under least-privilege service identity (`NT SERVICE\<AgentName>` with only `SeSecurityPrivilege` / `Performance Log Users` rights needed for Event Log/ETW—avoid `LocalSystem` unless required by specific kernel ETW providers).
  - Set process priority and CPU/memory watchdogs so sustained agent CPU stays below configured thresholds (e.g., < 3–5% steady state).
- Emit periodic signed agent heartbeats (`agent_id`, `tenant_id`, `agent_version`, `uptime_sec`, `queue_depth`, `dropped_events`, `collector_health`) to the backend control plane.
