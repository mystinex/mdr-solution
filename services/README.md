# Backend services

Runtime Python code for each backend service lives under `src/<service>/` (the
layout required by the canonical `mypy src` / `ruff` commands in
`.opencode/skills/python/SKILL.md`).

| Service (docs/readme) | Python package |
| :--- | :--- |
| Ingestion + Silver-to-Gold normalization | `src/ingestion_normalizer/` |
| Detection + correlation | `src/detection_correlation/` |
| MITRE ATT&CK RAG | `src/mitre_rag/` |
| Risk scoring + incident builder | `src/scoring_incident/` |

This `services/` folder is reserved for per-service runbooks, container
definitions, and deployment configuration as each service is implemented. The
packages above currently contain only F0 importable scaffolds.
