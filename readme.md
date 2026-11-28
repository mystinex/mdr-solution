# Multi-Platform MDR Solution (Windows MVP) — OpenCode Agent & Skill Architecture

This repository uses a modular OpenCode multi-agent setup separating **shared platform invariants**, **role-based sub-agents**, **reusable domain/stack/RAG skills**, and **lifecycle slash commands** with explicit human-approval gates.

- **Phase 1 (MVP Target):** Windows endpoints with a lean initial deployment footprint.
- **Phase 2+ (Future Target):** Extensible to Linux/macOS endpoints and on-prem/cloud servers with horizontal container scale-out.
- **Development Approach:** **Holistic Design, MVP-Scoped Implementation** — `/requirement` and `/design` plan across Phase 1 and Phase 2+ so extensibility seams stay clean, while `/contract` and `/implement` build **Phase 1 (MVP) deliverables only**.
- **Data Flow:** **Bronze** (raw OS event at endpoint) $\rightarrow$ **Silver** (agent-decoded & metadata-enriched JSON sent to backend) $\rightarrow$ **Gold** (backend-validated & OCSF-normalized event processed by threat detection).

---

## 1. Complete Repository & OpenCode Structure

```text
mdr-solution/
├── opencode.json                                 # Master OpenCode config (auto-loads rules & assigns models)
├── common_project_rules.md                       # Shared platform invariants, 3-gate rules & ownership map
├── README.md                                     # Root project overview & quickstart
├── Makefile                                      # Unified shortcuts for lint, codegen, migrations, test & compose
│
├── .opencode/                                    # OpenCode multi-agent governance layer
│   ├── README.md                                 # Human developer guide (not injected into LLM context)
│   ├── agents/                                   # 11 specialist sub-agents (Role, Workflow, Do's & Don'ts)
│   │   ├── mdr_architect.md                      # @mdr-architect (opencode/beam-free)
│   │   ├── mdr_contract.md                       # @mdr-contract (opencode/beam-free)
│   │   ├── windows_endpoint_agent.md             # @windows-endpoint-agent (opencode/deepseek-v4.1-flash-free)
│   │   ├── backend_engineer.md                   # @backend-engineer (opencode/deepseek-v4.1-flash-free)
│   │   ├── frontend_engineer.md                  # @frontend-engineer (opencode/glm-5.3-flash-free)
│   │   ├── rag_architect.md                      # @rag-architect (opencode/beam-free)
│   │   ├── rag_backend_engineer.md               # @rag-backend-engineer (opencode/deepseek-v4.1-flash-free)
│   │   ├── rag_evaluation_engineer.md            # @rag-evaluation-engineer (opencode/deepseek-v4.1-flash-free)
│   │   ├── unit_test_engineer.md                 # @unit-test-engineer (opencode/deepseek-v4.1-flash-free)
│   │   ├── integration_test_engineer.md          # @integration-test-engineer (opencode/deepseek-v4.1-flash-free)
│   │   └── cicd_engineer.md                      # @cicd-engineer (opencode/deepseek-v4.1-flash-free)
│   ├── skills/                                   # 25 on-demand domain, RAG & stack rules
│   │   ├── mdr-system-architecture/SKILL.md
│   │   ├── mdr-component-design/SKILL.md
│   │   ├── mdr-contract-design/SKILL.md
│   │   ├── ocsf-normalization/SKILL.md
│   │   ├── mdr-event-processing-pipeline/SKILL.md
│   │   ├── mdr-messaging-architecture/SKILL.md
│   │   ├── mdr-data-persistence/SKILL.md
│   │   ├── mdr-security-architecture/SKILL.md
│   │   ├── mdr-observability/SKILL.md
│   │   ├── windows-telemetry-collection/SKILL.md
│   │   ├── endpoint-buffering-transport/SKILL.md
│   │   ├── windows-service-lifecycle/SKILL.md
│   │   ├── synthetic-event-generation/SKILL.md
│   │   ├── rag-architecture/SKILL.md
│   │   ├── document-processing/SKILL.md
│   │   ├── chunking-strategies/SKILL.md
│   │   ├── embedding-management/SKILL.md
│   │   ├── hybrid-retrieval/SKILL.md
│   │   ├── reranking/SKILL.md
│   │   ├── llm-integration/SKILL.md
│   │   ├── rag-evaluation/SKILL.md
│   │   ├── rag-testing/SKILL.md
│   │   ├── rust/SKILL.md
│   │   ├── python/SKILL.md
│   │   └── javascript/SKILL.md
│   └── commands/                                 # Lifecycle slash commands with approval gates
│       ├── requirement.md                        # /requirement (Gate 1: What is expected)
│       ├── design.md                             # /design (Gate 2: How components interact)
│       ├── rag-design.md                         # /rag-design (Gate 2: RAG architecture & failure behavior)
│       ├── contract.md                           # /contract (Gate 3: What data & interfaces are exchanged)
│       ├── implement.md                          # /implement (Enforces Gates 1, 2 & 3; Phase 1 MVP scope)
│       ├── rag-implement.md                      # /rag-implement (Enforces Gates 1, 2, 3 & failure/eval specs)
│       ├── test.md                               # /test (Unit & schema-fixture tests)
│       ├── rag-evaluate.md                       # /rag-evaluate (Offline RAG retrieval & faithfulness benchmarks)
│       ├── integration-test.md                   # /integration-test (Live DB, broker, vector & E2E tests)
│       ├── review.md                             # /review (Pre-merge architecture, contract, DB & security audit)
│       └── release.md                            # /release (CI gates, container packaging & deployment)
│
├── docs/                                         # Gate 1 & Gate 2 deliverables
│   ├── requirements/                             # Approved functional & NFR specs (What is expected)
│   ├── architecture/                             # Component & Bronze->Silver->Gold data-flow specs (How it works)
│   ├── adr/                                      # Architectural Decision Records
│   └── uc/                                       # Use-case detection scenario catalogs (DET-010, UC-01..UC-06)
│
├── contracts/                                    # Gate 3: Single source of truth for schemas & fixtures
│   ├── silver/                                   # Agent-decoded JSON transport schemas
│   ├── gold/                                     # Immutable OCSF wrapper, DetectionFinding & Incident schemas
│   ├── pipeline/                                 # Five-stage template & map configuration schemas
│   ├── api/                                      # OpenAPI, error envelope, stream, DLQ & WebSocket schemas
│   ├── fixtures/                                 # Canonical valid, enriched & invalid payload test fixtures
│   └── scripts/                                  # Model codegen (JSON Schema -> Pydantic, TypeScript, Rust)
│
├── db/                                           # Database DDL, forward-only migrations & seed scripts
│   ├── migrations/                               # Versioned migrations (tenant_id indexed, TIMESTAMPTZ)
│   ├── seeds/                                    # Reference data & synthetic tenant seeds
│   └── README.md                                 # Migration commands & indexing conventions
│
├── configs/                                      # Runtime detection templates, maps & deterministic scoring rules
├── agent/                                        # Rust Windows endpoint agent (agent-core, win-collectors, win-service)
├── services/                                     # Backend services (ingestion-normalizer, detection-correlation, mitre-rag, scoring-incident)
├── frontend/                                     # Analyst console UI (TypeScript/React)
├── tools/                                        # Synthetic event generator CLI & offline RAG evaluation datasets/reports
├── tests/                                        # Isolated unit tests (tests/unit/) & live E2E integration suites (tests/integration/)
└── deploy/                                       # Non-root Dockerfiles, MVP Compose & cloud scale-out manifests
```

---

## 2. How the Layers Work Together

1. **`common_project_rules.md` (Always Loaded via `opencode.json`):** Establishes the **Holistic Design, MVP-Scoped Implementation** rule, Bronze $\rightarrow$ Silver (agent JSON) $\rightarrow$ Gold (backend OCSF) data layers, immutable OCSF wrapper, 5-stage detection/correlation separation, non-blocking MITRE RAG separating confirmed observations from hypotheses, deterministic configuration-driven risk scoring, durable vs. ephemeral persistence boundaries, `tenant_id` isolation, and UTC timestamps.
2. **Sub-Agents (`.opencode/agents/` — 11 Specialists):**
   - **Architecture & Contracts:** `@mdr-architect`, `@mdr-contract`, `@rag-architect`
   - **Implementation:** `@windows-endpoint-agent` (Rust), `@backend-engineer` (Python/JS), `@rag-backend-engineer` (Python/JS), `@frontend-engineer` (JS/TS)
   - **Verification, Evaluation & Delivery:** `@unit-test-engineer`, `@rag-evaluation-engineer`, `@integration-test-engineer`, `@cicd-engineer`
3. **Skills (`.opencode/skills/` — 25 On-Demand Modules):** Hold specific technology choices, stack conventions (`rust`, `python`, `javascript`), database/broker rules, and domain constraints—loaded dynamically only when relevant to the active task.
4. **Database vs. Contract Separation:**
   - **`contracts/`** (owned by `@mdr-contract`) governs wire/API/message JSON Schemas and OpenAPI definitions.
   - **`db/migrations/`** (owned by `@backend-engineer` under `@mdr-architect` designs) governs physical relational DDL, composite `tenant_id` indexes, `TIMESTAMPTZ` columns, and append-only audit triggers.

---

## 3. Mandatory Three-Gate Approval & Delivery Workflow

Before any implementation command (`/implement` or `/rag-implement`) runs, three sequential gates must be approved:

| Gate / Step | Command | Owner | What It Confirms & Produces |
| :--- | :--- | :--- | :--- |
| **Gate 1** | `/requirement <desc>` | `plan` | **What** is expected across Phase 1 (MVP) & Phase 2+ (`docs/requirements/`). Must be approved before `/design`. |
| **Gate 2** | /design / /rag-design | @mdr-architect / @rag-architect | **How** components interact holistically with clean extension seams (docs/architecture/, docs/adr/). Must be approved before /contract. |
| **Gate 3** | /contract <target> | @mdr-contract | **What** data and interfaces are exchanged for Phase 1 MVP (contracts/ + fixtures). Must be approved before /implement. |
| **Build** | /implement / /rag-implement | Engineering Agents | Implements Phase 1 (MVP) code, db/migrations/, and UI strictly against approved contracts. |
| **Verify** | /test, /rag-evaluate, /integration-test | Test & Eval Agents | Runs deterministic unit tests, RAG quality benchmarks, and live DB/broker/vector E2E tests. |
| **Audit** | /review <target> | @mdr-architect, @mdr-contract, Test/Eval | Audits diffs, db/migrations/, contract drift, security, and skill conformance (READY FOR RELEASE). |
| **Ship** | /release <target> | @cicd-engineer | Validates CI gates, builds non-root containers, and prepares MVP Compose / cloud deployment artifacts. |