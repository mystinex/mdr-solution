---
description: Invoke @cicd-engineer to validate CI gates, package
  containers, and prepare release artifacts for deployment.
agent: cicd-engineer
---

Prepare and verify release packaging and CI/CD pipelines for:

**Target:** $ARGUMENTS

## Instructions
1. Read `common_project_rules.md`, `@mdr-architect` deployment specs, and existing CI/Docker/Compose files.
2. Load `mdr-system-architecture`, `mdr-security-architecture`, `mdr-observability`, and matching `python` / `javascript` skills.
3. Verify or update CI workflows, non-root Dockerfiles, health/readiness probes, and MVP Compose / Azure scale-out configurations.
4. Confirm all release gates pass (lint, type-check, contract validation, unit tests, integration tests, secret/vulnerability hygiene).
5. Output a release checklist, required environment variables, version tags, and rollback steps.
