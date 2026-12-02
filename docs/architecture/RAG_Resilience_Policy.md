# RAG Resilience Policy — Circuit Breaker + Retry/Backoff for MITRE ATT&CK RAG

**Status:** PROPOSED - AWAITING GATE 2 APPROVAL (addendum to MIT_RET_AI_Enrichment_Architecture)
**Date:** 2026-11-30
**References:** ADR-0006 (pgvector + PostgreSQL FTS); ADR-0014 Decisions 6 (failure mode), 7 (LLM timeout 5s), 8 (token budget 4K); `docs/implementation-approach/rag-implementation-plan.md` §A line 20 (pre-flight requirement C1); `common_project_rules.md` §2.4, §2.7.
**Scope:** Phase 1 Windows MVP. Addendum only — does not modify `MIT_RET_AI_Enrichment_Architecture.md`, ADR-0014, the implementation plan, or any contract.

---

## 1. Understanding and Scope

This document defines the resilience policy for the MITRE ATT&CK RAG component: where circuit breakers and retry/backoff live, how they interact with per-stage timeouts and the 5-second generation hard cap, how failures map to `enrichment_status`, and the guarantees that RAG never blocks deterministic detection, risk scoring, or incident creation. It is a design artifact only; implementation is owned by `@rag-backend-engineer` (R4/R5/R6/R9) and measurement by `@rag-evaluation-engineer`.

Assumptions (stated, not requirements):
- MVP runs as stateless Python 3.12 async workers on a single host; horizontal scale-out is Phase 2+.
- Redis is available (already required for correlation windows/idempotency) and is used as the shared breaker/idempotency state store.
- The LLM provider is OpenAI-compatible behind a provider interface; provider-level idempotency is not guaranteed, so idempotency is enforced at the orchestrator layer.

---

## 2. Architecture and Component Boundaries for Resilience

### 2.1 Where resilience lives

Resilience is owned by the **RAG Orchestrator** and applied **per stage** (retrieval, rerank, generation). The orchestrator is the single resilience boundary; downstream components (Retrieval Service, Reranking Service, Generation Service) remain focused on their function and expose typed errors/timeouts rather than their own retry policy.

```
Pipeline boundary (backend-engineer)
  └── Risk Scorer (deterministic, already complete) ──► DetectionFinding
        └── RAG Orchestrator  (optional, non-blocking, try/catch)
              ├── Idempotency cache check (Redis)  ──► return cached if present
              ├── Circuit breaker: cb.retrieval
              │     └── Retry policy: retrieval (max 3 attempts)
              │           └── Retrieval Service (BM25 + pgvector, tenant filters)
              │                 └── on vector/embedding error → lexical-only fallback (degraded)
              ├── Circuit breaker: cb.rerank
              │     └── Retry policy: rerank (max 2 attempts)
              │           └── Reranking Service (cross-encoder top-50→top-10)
              │                 └── on failure → fused candidate set (degraded)
              ├── End-to-end deadline check
              ├── Circuit breaker: cb.generation
              │     └── Retry policy: generation (max 1 attempt, no retry)
              │           └── Generation Service (LLM, 5s hard cap, 4K tokens)
              │                 └── on timeout → timeout; on 5xx/unavailable → unavailable
              ├── Citation Resolver
              ├── Output Assembler
              └── Idempotency cache write (Redis, TTL)
        └── enrichment_status propagated to DetectionFinding
  └── Incident Builder (never re-runs RAG)
```

### 2.2 Statelessness

- Workers are stateless: no breaker or retry state lives in process memory as the source of truth.
- Circuit-breaker state and idempotency cache live in Redis (shared across workers) so all workers observe consistent dependency health and no duplicate enrichment content is produced.
- Each worker keeps a short-lived in-process mirror (refreshed on transition and at most every 1s) to avoid a Redis round-trip on every call; the mirror is advisory only.
- If Redis is unreachable, workers fall back to an in-process breaker (fail-open to attempting calls, but locally protected) and skip the idempotency cache (accepting possible duplicate content, logged as a degraded condition). This keeps RAG functional when its state store is down.

### 2.3 Breaker granularity

Three breakers, one per external dependency:
- `cb.retrieval` — PostgreSQL/pgvector/FTS + embedding model.
- `cb.rerank` — cross-encoder reranker service.
- `cb.generation` — LLM provider.

Breakers are **per-dependency (global across tenants)** for MVP. Per-tenant breakers are a Phase 2+ option (noted in §7). Breaker state is operational telemetry, not tenant data, so cross-tenant sharing of health state is acceptable and does not violate tenant isolation (data filters remain per-request).

### 2.4 What each component must NOT do

- Retrieval/Rerank/Generation services must not implement their own retry or breaker logic; they return typed results/errors and let the orchestrator decide.
- No component may mutate `ocsf_event` or influence `risk_score`/`severity`.
- Breaker open state must never raise into the pipeline; it is converted to a fallback result + status.

---

## 3. End-to-End Failure/Retry Data Flow (single DetectionFinding)

1. DetectionFinding emitted; Risk Scorer completes deterministically (no RAG dependency).
2. Pipeline invokes RAG Orchestrator as optional downstream step inside `try/catch`.
3. Orchestrator extracts query features + `tenant_id`, `trace_id`, `finding_id`, `idempotency_key`.
4. **Idempotency check:** Redis `GET tenant:{tenant_id}:rag:enrichment:{idempotency_key}`. If present and unexpired → return cached enrichment (status preserved); skip all stages. (MIT-004 AC-4: no duplicate enrichment content.)
5. **Retrieval stage** (guarded by `cb.retrieval`, deadline-aware):
   - If breaker OPEN → skip retrieval → status `unavailable`, abort enrichment (no candidates).
   - Else attempt retrieval with retry policy (max 3 attempts, backoff). On each attempt enforce `timeout.retrieval_ms`.
   - On vector/embedding error → fall back to lexical-only (BM25) and mark stage degraded (counts as success-with-degradation for breaker? No — degraded fallback counts as a **failure** for breaker tracking so persistent degradation opens the breaker and skips the vector path; see §5.3).
   - On hard failure (DB down, timeout exhausted) → breaker records failure; if breaker opens → status `unavailable`.
6. **Rerank stage** (guarded by `cb.rerank`, only if retrieval produced candidates):
   - If breaker OPEN → skip rerank, use fused candidate set, mark degraded.
   - Else attempt rerank with retry (max 2 attempts). On failure → fused set, degraded.
7. **End-to-end deadline check:** if elapsed ≥ `timeout.end_to_end_ms` → abort remaining, status `timeout`.
8. **Generation stage** (guarded by `cb.generation`):
   - If breaker OPEN → skip generation, metadata only, status `unavailable`.
   - Effective timeout = `min(timeout.generation_ms, timeout.end_to_end_ms - elapsed)`. If ≤ 0 → status `timeout`, skip.
   - Single attempt (no retry by default). On LLM timeout → cancel call, status `timeout`. On 5xx/unavailable → status `unavailable`. On success → status `completed` (or `completed` truncated if token budget exceeded).
9. Citation Resolver + Output Assembler build envelope; classification assigned.
10. **Idempotency write:** cache enrichment in Redis with TTL (default 24h).
11. `enrichment_status` attached to DetectionFinding; Incident Builder consumes it. Pipeline continues regardless of outcome.

All failures logged with `trace_id`, `finding_id`, `tenant_id`. Unhandled exceptions in the orchestrator are caught at the pipeline boundary → status `unavailable`, pipeline continues.

---

## 4. Key Decisions and Alternatives

| Decision | Chosen | Alternative | Trade-off |
|---|---|---|---|
| Breaker scope | Per-dependency (retrieval/rerank/generation), global across tenants | Per-tenant breakers; single global breaker | Per-dependency isolates failure domains (DB vs LLM) and avoids one slow dependency tripping others; per-tenant adds N× state and complexity for MVP; single global breaker conflates unrelated failures |
| Breaker state store | Redis shared state + in-process mirror | In-process only | Shared state gives consistent health view across workers and prevents thundering herd; in-process is simpler but flaps under multi-worker and loses state on restart |
| Retry location | Orchestrator-level, per stage | Inside each service | Centralized policy is testable and consistent; service-level retry hides latency and complicates breaker accounting |
| Generation retries | None by default (max 1 attempt) | 1 retry with shorter timeout | Any retry risks violating the 5s cap and the LLM dominates latency; conditional retry allowed only if remaining budget ≥ 2s (configurable) |
| Degraded fallback counting | Degraded fallbacks count as breaker failures | Count only hard failures | Counting degraded fallbacks lets the breaker open and skip a persistently degraded stage (faster, less load); counting only hard failures keeps breaker closed during partial degradation but wastes attempts |
| Idempotency | Orchestrator Redis cache keyed by `idempotency_key` | Provider-level idempotency | Provider idempotency is not guaranteed by OpenAI-compatible APIs; orchestrator cache guarantees no duplicate enrichment content on retry/replay |
| End-to-end enforcement | Overall deadline cancels remaining work | Sum of per-stage timeouts only | Deadline guarantees the 8s p95 target even when stages overrun; sum-only can exceed 8s under retry backoff |

---

## 5. Concrete Parameters (configuration-driven, not hardcoded)

All values are defaults; every parameter is overridable via config/env (§8). No secrets.

### 5.1 Per-stage timeouts

| Parameter (config key) | Default | Rationale |
|---|---|---|
| `RAG_RETRIEVAL_TIMEOUT_MS` | 2000 ms | Embedding inference (~100–300ms) + DB query (~50–200ms) + margin |
| `RAG_RERANK_TIMEOUT_MS` | 1000 ms | Cross-encoder on 50 pairs (~300–500ms) + margin |
| `RAG_GENERATION_TIMEOUT_MS` | 5000 ms | Hard cap per MIT-006 AC-5 (LLM call) |
| `RAG_END_TO_END_TIMEOUT_MS` | 8000 ms | p95 target per arch §15 |

Generation effective timeout = `min(RAG_GENERATION_TIMEOUT_MS, RAG_END_TO_END_TIMEOUT_MS - elapsed_ms)`, floored at 0 (if ≤ 0 → status `timeout`, skip generation). This guarantees end-to-end ≤ 8s even under retry backoff.

### 5.2 Circuit breaker

Per breaker (retrieval, rerank, generation):

| Parameter | Default |
|---|---|
| Failure-rate threshold | 0.5 (50%) |
| Evaluation window | 60 s (sliding) |
| Minimum requests before evaluating | 10 |
| Open duration | 30 s (base) |
| Half-open trial count | 3 |
| Close condition | All half-open trials succeed (success rate ≥ threshold) → CLOSED |
| Reopen condition | Any half-open trial fails → OPEN (reset open duration) |

**Transitions (precise):**
- **CLOSED → OPEN:** when `requests_in_window ≥ min_requests` AND `failures / requests ≥ threshold`. Window is sliding (not tumbling) to avoid boundary spikes.
- **OPEN → HALF_OPEN:** after `open_duration` elapsed since transition to OPEN (with ±10% jitter to desynchronize workers).
- **HALF_OPEN → CLOSED:** when all `half_open_trial_count` trial calls succeed (or success rate ≥ threshold). Reset window counters.
- **HALF_OPEN → OPEN:** on any trial failure. Reset open duration; apply exponential backoff on consecutive opens (×2, capped at 300s) to prevent flapping; reset to base on successful close.
- **HALF_OPEN (in-flight):** only `half_open_trial_count` concurrent calls are admitted as trials; all other calls short-circuit to the fallback path immediately.

**Flapping mitigation:** minimum requests (10) before rate evaluation; sliding window; conservative close (all trials must succeed); exponential open-duration backoff on repeated opens; jitter on open duration.

### 5.3 Retry/backoff

| Parameter | Default |
|---|---|
| Max attempts — retrieval | 3 (2 retries) |
| Max attempts — rerank | 2 (1 retry) |
| Max attempts — generation | 1 (0 retries) |
| Base delay | 100 ms |
| Multiplier | 2.0 |
| Max delay | 1000 ms |
| Jitter | full jitter (uniform random in [0, computed_delay]) |

Computed delay for attempt n: `min(max_delay, base_delay * multiplier^(n-1))`, then `random(0, computed_delay)` (full jitter).

**Retryable outcomes:** 5xx, 429 (rate limit), timeout, connection error, transient DB error.
**Non-retryable outcomes:** 4xx (except 429), validation errors, tenant mismatch, auth errors, circuit-breaker-open, idempotency cache hit (no retry needed).

**Retry amplification mitigation:** per-stage caps above; end-to-end deadline aborts remaining retries; breaker opens on sustained failures and stops retries entirely; only transient outcomes retried.

**Idempotency:** retries and replays use the same `idempotency_key` from the retrieval request. The orchestrator checks/writes the Redis cache `tenant:{tenant_id}:rag:enrichment:{idempotency_key}` (TTL `RAG_IDEMPOTENCY_CACHE_TTL_SECONDS`, default 86400s). A cache hit returns the prior enrichment without re-running stages, guaranteeing no duplicate enrichment content (MIT-004 AC-4). Cache key includes `tenant_id` to preserve isolation.

### 5.4 Breaker failure accounting (what counts as a failure)

- **Retrieval:** DB error, timeout exhausted, embedding error that cannot fall back, tenant mismatch → failure. A successful lexical-only fallback counts as a **failure** for breaker tracking (so persistent vector degradation opens `cb.retrieval`'s vector path; the breaker then skips vector attempts and goes straight to lexical-only). Hard total failure (no candidates at all) also opens the breaker.
- **Rerank:** reranker error/timeout → failure (fallback to fused set).
- **Generation:** LLM timeout or 5xx/unavailable → failure.

Degraded fallbacks are still returned to the caller with the appropriate status; breaker accounting only affects future calls.

---

## 6. Status Mapping Table

| Trigger | Fallback behavior | `enrichment_status` (rag-output-envelope `status`) | Retrieval response `status` | Breaker impact |
|---|---|---|---|---|
| Vector/embedding error | Lexical-only (BM25) retrieval | `degraded` | `degraded` | `cb.retrieval` failure counted |
| Reranker failure | Use fused candidate set | `degraded` | `degraded` | `cb.rerank` failure counted |
| LLM timeout (>5s or budget exhausted) | Emit enrichment without generation | `timeout` | `timeout` (if retrieval ok) | `cb.generation` failure counted |
| LLM 5xx / unavailable | Metadata only | `unavailable` | `unavailable` | `cb.generation` failure counted |
| Circuit breaker OPEN — retrieval | Bypass RAG entirely | `unavailable` | `unavailable` | n/a (already open) |
| Circuit breaker OPEN — rerank | Skip rerank, use fused set | `degraded` | `degraded` | n/a |
| Circuit breaker OPEN — generation | Skip generation, metadata only | `unavailable` | `unavailable` (or `ok`/`degraded` from retrieval) | n/a |
| Cross-tenant filter mismatch | Reject at ingress; no RAG attempted | `unavailable` | `unavailable` | none (not a dependency failure) |
| Token budget exceeded | Truncate prompt to 4K; surface in `model_metadata` | `completed` (truncated) | `ok` | none |
| Knowledge base version mismatch | Last-successful-version metadata | `completed` (stale version) | `ok` | none |
| No retrieval results | Completed with `missing_evidence` | `completed` | `no_results` | none |
| Success (full pipeline) | none | `completed` | `ok` | success counted |
| Unhandled orchestrator exception | `try/catch` at pipeline boundary | `unavailable` | n/a | none (logged) |

Note: retrieval response `status` has no `degraded`-to-`completed` ambiguity — mapping follows the contract description: `ok→completed`, `no_results→completed` (with `missing_evidence`), `degraded→degraded`, `unavailable→unavailable`, `timeout→timeout`.

---

## 7. Failure Modes, Risks, Trade-offs, and Guarantees

### 7.1 Guarantees (non-blocking)

Per MIT-004 and `common_project_rules` §2.4:
- RAG runs downstream of Risk Scorer; detection, scoring, and incident creation never wait on RAG.
- The orchestrator is wrapped in `try/catch` at the pipeline boundary; any failure sets `enrichment_status` and the pipeline continues.
- Risk Scorer ignores `mitre_mapping_confidence` when unavailable; `risk_score`/`severity` remain deterministic from detection inputs only.
- `ocsf_event` is never mutated; enrichment output lives in `pipeline_context.enrichment`.
- LLM output never computes authoritative `risk_score` or `severity`.
- Breaker open state never raises into the pipeline.

### 7.2 Risks and mitigations

| Risk | Mitigation |
|---|---|
| Breaker flapping under intermittent failures | Min requests (10), sliding 60s window, conservative close (all trials), exponential open-duration backoff (cap 300s), jitter |
| Thundering herd on recovery | Half-open trial cap (3), short-circuit of non-trial calls, full-jitter backoff, idempotency cache |
| Retry amplification | Per-stage caps, end-to-end deadline, breaker stops retries on sustained failure, retryable-only transient outcomes |
| Breaker state loss on worker restart | Redis-backed shared state; in-process mirror is advisory |
| Redis outage | In-process fallback breaker (fail-open to attempting calls, locally protected); idempotency cache skipped (logged) |
| Single noisy tenant tripping global breaker | Accepted for MVP; per-tenant breakers are Phase 2+ |
| Generation retry violating 5s cap | Generation max 1 attempt by default; conditional retry only if remaining budget ≥ 2s |
| Stale idempotency cache serving outdated enrichment | TTL 24h; cache key includes kb/model version? (Phase 2+); for MVP, TTL bounds staleness; `kb_version` in output lets consumers detect staleness |

### 7.3 Trade-offs

- Shared Redis breaker state adds a dependency and a round-trip; mitigated by in-process mirror and in-process fallback.
- Counting degraded fallbacks as failures opens breakers sooner, skipping stages that might have partially worked; this favors latency/load over partial quality during degradation.
- No generation retry favors the 5s cap over recovery from transient LLM errors; transient errors surface as `unavailable`/`timeout` rather than being retried.
- Global (cross-tenant) breakers can be tripped by one tenant's traffic; acceptable at MVP scale.

---

## 8. Implementation Handoff

### 8.1 Tasks (map to plan)

| Plan task | Resilience responsibility |
|---|---|
| R4 (hybrid retrieval) | Implement `cb.retrieval`, retrieval retry (max 3), `timeout.retrieval_ms`, lexical-only fallback on vector error, degraded status, tenant-filter rejection at ingress |
| R5 (reranking) | Implement `cb.rerank`, rerank retry (max 2), `timeout.rerank_ms`, fallback to fused set, degraded status |
| R6 (generation) | Implement `cb.generation`, `timeout.generation_ms` hard cap 5s, effective timeout vs end-to-end deadline, no retry default, LLM timeout→`timeout`, 5xx→`unavailable`, token-budget truncation→`completed` |
| R9 (pipeline wiring) | Orchestrator `try/catch` boundary, end-to-end deadline, idempotency cache check/write, status propagation to DetectionFinding, breaker state sharing (Redis + mirror), metrics/logs/traces |
| R11/R12 (tests) | Breaker transitions, retry idempotency, timeout enforcement, degraded fallbacks, non-blocking pipeline |

### 8.2 Required config keys (no secrets)

```
RAG_RETRIEVAL_TIMEOUT_MS=2000
RAG_RERANK_TIMEOUT_MS=1000
RAG_GENERATION_TIMEOUT_MS=5000
RAG_END_TO_END_TIMEOUT_MS=8000
RAG_CB_FAILURE_RATE_THRESHOLD=0.5
RAG_CB_EVALUATION_WINDOW_SECONDS=60
RAG_CB_MIN_REQUESTS=10
RAG_CB_OPEN_DURATION_SECONDS=30
RAG_CB_HALF_OPEN_TRIAL_COUNT=3
RAG_CB_OPEN_DURATION_MAX_SECONDS=300
RAG_CB_OPEN_DURATION_BACKOFF_MULTIPLIER=2.0
RAG_CB_OPEN_DURATION_JITTER_PCT=0.1
RAG_CB_STATE_BACKEND=redis          # redis | inprocess
RAG_CB_STATE_REDIS_KEY_PREFIX=rag:cb
RAG_RETRY_RETRIEVAL_MAX_ATTEMPTS=3
RAG_RETRY_RERANK_MAX_ATTEMPTS=2
RAG_RETRY_GENERATION_MAX_ATTEMPTS=1
RAG_RETRY_BASE_DELAY_MS=100
RAG_RETRY_MULTIPLIER=2.0
RAG_RETRY_MAX_DELAY_MS=1000
RAG_RETRY_JITTER=full               # full | equal | none
RAG_IDEMPOTENCY_CACHE_TTL_SECONDS=86400
RAG_BREAKER_ENABLED=true            # kill switch (fail-open when false)
```

Secrets (LLM API key, DB credentials) are injected via environment/secret manager and are out of scope here.

### 8.3 Observability

**Metrics (Prometheus):**
- `rag_stage_latency_seconds{stage}` histogram — retrieval, rerank, generation, end_to_end
- `rag_stage_failures_total{stage,reason}` counter
- `rag_circuit_breaker_state{breaker}` gauge — 0=closed, 1=open, 2=half_open
- `rag_circuit_breaker_transitions_total{breaker,from,to}` counter
- `rag_retries_total{stage,outcome}` counter
- `rag_enrichment_status_total{status}` counter
- `rag_idempotency_cache_hits_total` counter
- `rag_timeout_total{stage}` counter
- `rag_degraded_fallback_total{stage,reason}` counter

**Logs (structlog JSON):** `timestamp`, `level`, `service`, `env`, `tenant_id`, `trace_id`, `finding_id`, `stage`, `outcome`, `latency_ms`, `breaker_state`, `retry_attempt`, `error_type`. Secrets redacted.

**Traces (OpenTelemetry):** span per stage with `trace_id` propagation from DetectionFinding; span attributes `tenant_id`, `finding_id`, `breaker_state`.

### 8.4 Test and evaluation acceptance criteria

- **Breaker transitions:** closed→open after `min_requests` with failure rate ≥ threshold; open→half_open after `open_duration` (±jitter); half_open→closed when all trials succeed; half_open→open on any failure; consecutive opens double open duration up to cap.
- **Retry idempotency:** repeated enrichment with same `idempotency_key` returns cached result; no duplicate enrichment content produced (MIT-004 AC-4).
- **Timeout enforcement:** generation never exceeds 5s; end-to-end never exceeds 8s at p95; effective generation timeout recomputed against remaining budget.
- **Degraded fallbacks:** vector error → lexical-only + `degraded`; reranker failure → fused set + `degraded`.
- **Non-blocking:** pipeline produces incident with `enrichment_status` when RAG fully unavailable; risk score identical with/without RAG.
- **Status mapping:** each trigger in §6 produces the specified `enrichment_status` and retrieval `status`.
- **Cross-tenant:** breaker state shared but no data leakage; idempotency cache keyed by `tenant_id`.
- **Redis outage:** in-process fallback breaker activates; logged as degraded condition.

---

## 9. Gate Status

This document is `PROPOSED - AWAITING GATE 2 APPROVAL (addendum to MIT_RET_AI_Enrichment_Architecture)`. It does not alter the approved architecture, ADR-0014, the implementation plan, or any contract. Upon approval, `@rag-backend-engineer` may implement R4/R5/R6/R9 against these parameters, and `@rag-evaluation-engineer` may define evaluation thresholds against the acceptance criteria in §8.4.
