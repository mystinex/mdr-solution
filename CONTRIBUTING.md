# Contributing — MDR Platform

## Gates

No implementation starts until the three gates are approved:

1. **Gate 1 (requirements):** `docs/requirements/`.
2. **Gate 2 (architecture):** `docs/architecture/` and `docs/adr/`.
3. **Gate 3 (contracts):** `contracts/` (status: `contracts/GATE3_READINESS.md`).

If a gate is missing or unapproved, stop and run `/requirement`, `/design`, or
`/contract` first.

## Branch naming

- `feature/<workstream>-<short-description>` — new capability.
- `fix/<workstream>-<short-description>` — defect fix.
- `chore/<short-description>` — tooling, CI, docs.
- `contract/<short-description>` — contract-only changes.

Keep branches scoped to one implementation plan or one contract change.

## Ownership

- `contracts/` — owned by `@mdr-contract`; never hand-edit generated models.
- `db/migrations/` — owned by `@backend-engineer`; forward-only, one reviewer,
  keep `contracts/persistence/postgres-schema.manifest.json` in lock-step.
- `docs/requirements/`, `docs/architecture/`, `docs/adr/` — owned by the
  requirement/architecture gates; implementation agents consume, never rewrite.
- One owner per implementation plan; one plan in progress per person.

## Secrets

- Never commit secrets, tokens, certificates, or real connection strings.
- Commit `.env.example` only; copy it to `.env` locally (`.env` is ignored).
- Resolve deployed credentials through the secret-manager interface using
  `secret_ref`; never hardcode them.

## Environment matrix

The platform has two distinct development/validation environments:

| Environment | Scope | Entry points |
| :--- | :--- | :--- |
| **Linux / GitHub Codespaces** | Python backend, contracts, Postgres/Redis integration | `scripts/linux/bootstrap.sh`, `scripts/linux/validate.sh`, `Makefile` |
| **Windows** | Python backend **plus** the Rust endpoint agent (`agent/`) | `scripts/windows/bootstrap.ps1`, `scripts/windows/validate.ps1` |

The Rust agent is **Windows-only** and is never validated in Linux/Codespaces.

## Local verification

Linux / Codespaces:

```bash
bash scripts/linux/bootstrap.sh            # or: make bootstrap
bash scripts/linux/validate.sh F0          # milestone checks
bash scripts/linux/validate.sh all --with-services   # or: make validate
```

Windows (PowerShell):

```powershell
.\scripts\windows\bootstrap.ps1
.\scripts\windows\validate.ps1 -Milestone F0
.\scripts\windows\validate.ps1 -Milestone all   # includes cargo check/test
```

Raw commands (same checks the scripts run):

```powershell
python -m ruff check .
python -m ruff format --check .
python -m mypy src
python -m pytest tests/unit -q
python tools/validate_contracts.py
python -m pip_audit --skip-editable
cargo check --manifest-path agent/Cargo.toml   # Windows only
```

Integration tests are marked `integration` and require the dev services:

```bash
docker compose -f deploy/compose/dev.yml up -d
python -m pytest tests/integration -q -m integration
```

