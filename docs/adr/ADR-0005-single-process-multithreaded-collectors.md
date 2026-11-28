# ADR-0005: Single-Process Multithreaded Collector Model

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: AGT-002, AGT-004, AGT-005, AGT-012, AGT-014, AGT-015
Related Architecture: `docs/architecture/AGT_Windows_Endpoint_Agent_Architecture.md`

## Context

The agent must collect multiple Windows telemetry sources (Event Log, ETW,
Defender, PowerShell, device/network) while bounding resource usage, isolating
source failures, and remaining extensible to Linux/macOS in Phase 2+
(`AGT-004`, `AGT-005`, `AGT-014`). It must run as a single Windows service
(`AGT-002`) with protected installation (`AGT-012`).

## Options Considered

1. **Multiple processes (one per collector).** Strong crash isolation but higher
   memory/CPU overhead, more complex IPC, and heavier footprint on endpoints.
2. **Single process with single-threaded event loop.** Lower overhead but risks
   one slow source blocking others.
3. **Single process with a multi-threaded async runtime and supervised
   collector tasks.** Balanced resource use, task-level isolation and simple
   deployment as one service.

## Decision

Adopt option 3.

- The agent is a single process using the multi-threaded Tokio runtime.
- Each collector is an independent async task supervised by the Collector
  Manager; a failing collector is restarted or marked unhealthy without
  terminating the service or other collectors.
- CPU-bound decode work runs on a bounded blocking pool to protect async I/O.
- Collectors implement a common `Collector` trait so OS-specific sources are
  interchangeable.

## Trade-offs

- Process-level crash isolation is weaker than a multi-process model; heavy
  native faults could still affect the process. This is mitigated by bounded
  resource use, panic containment and supervisor restarts.
- Shared memory increases blast radius versus separate processes, but
  substantially reduces endpoint footprint, which is a core MVP goal.

## Security and Failure Impact

- Running as a single protected Windows service simplifies ACLs and tamper
  resistance (`AGT-012`).
- Task supervision prevents one failed source from stopping unrelated
  collection (`AGT-004`, `AGT-015`).
- Resource governor applies CPU/memory/disk caps across the process.

## Migration Path

Because collectors sit behind a trait, insolation can be increased later (for
example isolating a specific collector into a helper process) without changing
the Silver serializer, buffer or transport. The same model maps to Linux/macOS
services in Phase 2+.
