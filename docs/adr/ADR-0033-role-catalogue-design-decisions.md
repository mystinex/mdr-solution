# ADR-0033: Role Catalogue Design Decisions

Status: APPROVED - ALL PHASES
Date: 2026-11-26
Gate 2 Approval: 2026-11-28
Related Requirements: IAM-004, IAM-005, UI-003, API-001, API-009
Related Architecture: `docs/architecture/MDR_IAM_Tenancy_Architecture.md`,
  `docs/architecture/MDR_End_to_End_Architecture.md`,
  `docs/adr/ADR-0024-identity-session-token-strategy.md`,
  `docs/adr/ADR-0016-risk-scoring-design-decisions.md`,
  `docs/adr/ADR-0013-incident-builder-design-decisions.md`,
  `docs/adr/ADR-0014-mitre-ret-ai-enrichment-design-decisions.md`

## Context

The MDR platform requires a canonical role-based access control (RBAC) model to govern
analyst, administrator, and agent interactions across tenants. The role catalogue
(`docs/requirements/MDR_Glossary.md`) defines six roles that must satisfy the following
mandates from approved requirements:

- **IAM-004(1):** Six roles named (Platform administrator, MSP administrator,
  Tenant administrator, SOC analyst, Read-only analyst, Detection-content administrator).
- **IAM-004(2):** Deny-by-default permissions.
- **IAM-004(3):** Role assignment within tenant scope.
- **IAM-004(5):** Tenant administrators cannot grant permissions outside their tenant.
- **IAM-004(6):** Detection-content activation needs a role separate from read-only.
- **IAM-004(7):** A new role can be added without changing detection, scoring or incident logic.
- **IAM-005(1-5):** MSP delegation rules (time-bounded, revocable, tenant-scoped).
- **UI-003(4):** Tenant scope from authenticated identity, never client input.
- **API-001(3,4,5):** Authorization scopes for API calls.

No existing ADR documents the role catalogue as a standalone architectural decision.
Existing ADRs reference IAM requirements but do not formalize the role definitions
themselves as a design decision.

## Design Decision 1: Six Canonical Roles as MVP Foundation

**Decision:** Adopt exactly six canonical roles (ROLE-01 → ROLE-06) as the MVP RBAC
foundation. These roles are the sole permission grantees; all other callers receive
deny-by-default per IAM-004(2).

**Rationale:**
- Requirement IAM-004(1) explicitly names six roles; deviating would require a
  requirement change.
- Principle P8 (IAM-004(7)) guarantees that additional roles can be added later
  without modifying detection, scoring, or incident logic.
- Minimizes initial complexity while preserving extensibility seams.

**Rejected alternatives:**
- Fewer than six roles: Would fail to cover all mandated role types (e.g., no
  separate detection-content administrator would violate IAM-004(6)).
- More than six roles with overlap: Would contravene IAM-004(7) by coupling role
  addition to detection/scoring/incident logic changes.

## Design Decision 2: Tenant-Isolated Permission Boundaries

**Decision:** All permissions are scoped by `tenant_id` derived from the authenticated
identity. Platform and MSP administrators may only act on explicitly authorized
tenants (IAM-004(8), IAM-005). Tenant administrators are restricted to their own
tenant only (IAM-004(5), UI-003(4)). Cross-tenant access is denied and recorded
(API-001(4), common_project_rules §2.3).

**Rationale:**
- Ensures multi-tenancy isolation per common_project_rules §2.3 and §2.7.
- Mitigates cross-tenant data leakage without relying on developer discipline.
- Aligns with ADR-0016 Decision 4 (`tenant_id` leading composite keys and indexes).

**Rejected alternatives:**
- Query-level filtering only: Depends on developer discipline; risk of leakage
  (rejected per ADR-0016 Decision 4).
- No `tenant_id` isolation: Violates IAM-005 and multi-tenancy requirements.

## Design Decision 3: Separate Detection-Content Administrator Role

**Decision:** ROLE-06 (Detection-content administrator) is a distinct role from
ROLE-05 (Read-only analyst). ROLE-05 must never be able to activate detection
content (IAM-004(6)). DTC-2 ("Validate, activate and roll back detection content")
is granted only to ROLE-06 (section 5, row DTC-2).

**Rationale:**
- IAM-004(6) explicitly requires a role separate from read-only for content
  activation.
- Enables content owners to manage detection bundles without granting analysis
  privileges.
- Preserves P7 principle and IAM-004(6) compliance.

**Rejected alternatives:**
- Merging activation into ROLE-05: Would violate IAM-004(6) and P7.
- Activation via platform admin only: Would bottleneck content changes and
  violate the separation-of-duties principle.

## Design Decision 4: MFA Requirements Aligned with Privileged Roles

**Decision:** Multi-factor authentication is required for the four privileged roles:
platform administrator (ROLE-01), MSP administrator (ROLE-02), tenant administrator
(ROLE-03), and detection-content administrator (ROLE-06) (ADR-0024 Consequences,
Section 8 control proposal).

**Rationale:**
- Aligns ADR-0024's MFA proposal with the catalogue's privileged role set.
- Lower-analyst roles (SOC analyst ROLE-04, read-only analyst ROLE-05) operate
  without MFA in MVP, consistent with IAM-003(3) risk-based approach.
- Balances security burden with usability for frequent analyst workflows.

**Rejected alternatives:**
- MFA for all roles: Would impose unnecessary friction on SOC/read-only analysts
  whose risk profile differs from privileged administrators.
- MFA omitted entirely: Would violate IAM-003(3) and reduce posture for
  privileged operations.

## Design Decision 5: Role Permission Matrix Derived from Catalogue

**Decision:** The permission matrix (section 5 of the role catalogue) is the single
source of truth for UI, IAM, and API authorization. All matrices are derived directly
from section 5; no separate permission matrices are maintained.

**Rationale:**
- Section 202 Role names and permission codes are the same in all of them, so the
  UI, IAM and API matrices can be derived from section 5 directly.
- Eliminates divergence risk between permission representations.
- Satisfies API-001 authorization scope requirements.

**Rejected alternatives:**
- Maintaining separate permission tables: Would create synchronization risk and
  potential for inconsistent access decisions.

## Trade-offs

- **Six roles limit initial flexibility** but satisfies IAM-004(1) and enables
  future role addition per IAM-004(7) without logic changes.
- **Tenant-isolated boundaries** add `tenant_id` derivation overhead but prevent
  cross-tenant leakage and satisfy multi-tenancy requirements.
- **Separate detection-content administrator** enforces P7 but requires content
  owners to have a dedicated role (minor operational overhead).
- **MFA only for privileged roles** reduces analyst friction but creates a
  differentiated authentication posture (acceptable per IAM-003(3) risk-based approach).
- **Single permission matrix source** eliminates divergence but requires all
  consumers (UI, IAM, API) to derive from section 5.

## Consequences

- New roles can be added (section 11) without changing detection, scoring or
  incident logic, per IAM-004(7).
- All role-based access decisions are deterministic and tenant-scoped.
- MFA enforcement is consistent with ADR-0024 and the four privileged roles.
- The permission matrix is the unique source; any drift from section 5 causes
  authorization inconsistencies across UI, IAM, and API.
- Future ADRs (e.g., role federation, SSO) must preserve the six canonical roles
  and their permission boundaries until Phase 2+ scope expansion.

## Key Rules

1. **Deny by default:** All permissions denied unless explicitly granted to the
   caller's role (IAM-004(2), principle P1).
2. **Tenant isolation:** `tenant_id` from authenticated identity, never client
   input (IAM-004(5), UI-003(4), common_project_rules §2.3).
3. **Role immutability for detection/scoring/incident:** Adding or modifying roles
   does not change detection, scoring, or incident logic (IAM-004(7), principle P8).
4. **Detection-content activation separation:** ROLE-06 is the sole activator;
   ROLE-05 must not activate (IAM-004(6), principle P7).
5. **MFA for privileged roles only:** Platform admin, MSP admin, tenant admin,
   detection-content admin (ADR-0024, IAM-003(3)).

## Migration Path

- **Phase 2+:** Add new roles per IAM-004(7) without detection/scoring/incident
  logic changes.
- **Phase 2+:** MFA extension to additional roles as risk profile evolves.
- **Phase 2+:** SSO/federation behind same token/claim contract (ADR-0024).
- **Phase 2+:** Role granularity increases (e.g., split SOC analyst into tiered
  sub-roles) without affecting existing six canonical roles.

## Security and Failure Impact

- Role changes recorded in audit log with actor, action, target, timestamp, and
  tenant (IAM-008, ADR-0024 audit control).
- Cross-tenant attempts rejected and recorded (API-001(4)).
- MFA bypass for non-privileged roles would violate IAM-003(3); failures logged
  and treated as authentication failures.
- Invalid role assignments rejected at API gateway; previous valid role set
  retained.
- Tenant isolation failures result in immediate access denial and audit event.

## Dependencies

- `@mdr-contract` defines JWT claim set, roles, and scopes (ADR-0024).
- `@mdr-contract` Silver transport and Gold envelope schemas govern role metadata
  propagation (common_project_rules §2.3).
- Backend gateway enforces `tenant_id` leading keys for all role-scoped queries
  (ADR-0016 Decision 4).
- Incident Builder consumes single `DetectionFinding` contract regardless of
  triggering role (ADR-0013).

## Gate 2 Status

This ADR is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on 2026-11-28.