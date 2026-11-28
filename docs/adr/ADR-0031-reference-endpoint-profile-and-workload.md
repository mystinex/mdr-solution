# ADR-0031: Reference Endpoint Profile and Workload

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: PRF-001, PRF-002, PRF-003, PRF-004, SCL-001
Related Architecture: `docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/architecture/AGT_Windows_Endpoint_Agent_Architecture.md`

## Context

PRF-001/002/003/004 and SCL-001 are measured against a reference endpoint and
reference workload that were not yet documented, which blocks performance
acceptance.

## Decision

Use the following MVP reference profile and workload for acceptance testing.

### Reference endpoint profile

- Windows 11 23H2 (or Windows 10 22H2) desktop, x64.
- 4 vCPU, 8 GB RAM, SSD, 1 Gbps NIC.
- Standard productivity baseline (browser, office suite, endpoint protection).
- Agent runs as a Windows service under least privilege.

### Reference workload

- 100 concurrently connected endpoints.
- Sustained 250 events/s peak and 10M events/day aggregate.
- Mixed P0/P1/P2 traffic with P0 bursts during incident scenarios.
- Backlog transmission after a simulated 1-hour outage.

## Acceptance Approach

- Measure agent RSS/CPU/bandwidth and P0/P1/P2 latency on the reference profile.
- Run repeatable scripts; record hardware, OS build, workload generator version
  and results.
- P0 transmitted immediately; P1 ≤60s and P2 ≤10min at the 99th percentile,
  including backlog drain.
- Document results in the acceptance record before MVP sign-off.

## Trade-offs

- A fixed reference profile may not represent every customer endpoint; the
  profile is a baseline, not a guarantee for all hardware.
- Synthetic workload must approximate real telemetry distributions.

## Migration Path

The reference profile/workload can be versioned and extended for Phase 2+
multi-OS and higher scale without changing contracts.
