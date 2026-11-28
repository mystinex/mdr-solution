---
name: javascript
description: TypeScript, Node.js, React/Next.js, typed API clients,
  XSS-safe rendering, and Vitest/Playwright conventions for Windows MDR.
---

# JavaScript / TypeScript Stack Rules & Guidelines

## 1. Runtime, Tooling & Layout
- **Language:** Strict TypeScript (`"strict": true`, no `any` in domain or API boundary code).
- **Package Manager & Linting:** `pnpm` (or `npm` per lockfile), ESLint, and Prettier.
- **Frontend Structure:**
  - `src/api/` — Typed API client and generated contract interfaces from `contracts/`
  - `src/features/<domain>/` — Analyst workflows (incidents, timeline, detections, templates)
  - `src/components/` — Reusable UI primitives and safe telemetry renderers
  - `src/lib/` — UTC date formatters, auth/tenant context, and trace ID helpers

## 2. Coding & Security Conventions
- **Contract Types:** Consume generated TypeScript types from `contracts/`; validate runtime API payloads at boundaries with `zod` where applicable.
- **XSS-Safe Telemetry Display:** Render all Windows telemetry (`cmd_line`, file paths, registry keys, process names) inside safe text nodes (`<code>` / `<pre>`); **never** use `dangerouslySetInnerHTML` on telemetry data.
- **State & Error Handling:** Handle `loading`, `empty`, `error` (displaying `error_code` and `trace_id`), and `403 Forbidden` states explicitly on every view.
- **Node Backend Services (if applicable):** Use Fastify/Express with structured JSON logging (`pino`), graceful `SIGTERM` shutdown, and `zod`/JSON Schema validation.

## 3. Canonical Commands
- **Lint & Format:** `pnpm lint && pnpm format:check`
- **Type Check:** `pnpm typecheck`
- **Unit Tests:** `pnpm test:unit`
- **Integration / E2E Tests:** `pnpm test:integration`
- **Production Build:** `pnpm build`
