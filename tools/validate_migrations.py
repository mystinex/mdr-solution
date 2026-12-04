"""Statically validate the forward-only migration set and manifest coverage.

Usage:
    python tools/validate_migrations.py
"""

from __future__ import annotations

import json
import sys

from mdr_foundation.persistence import MigrationError, MigrationRunner


def main() -> int:
    runner = MigrationRunner()
    try:
        discovered = runner.discover()
        released = runner.validate()
    except MigrationError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1

    drafts = [migration for migration in discovered if migration.is_draft]
    manifest = json.loads(runner.manifest_path.read_text(encoding="utf-8"))
    print(f"manifest_contract_version={manifest.get('contract_version')}")
    print(f"discovered={len(discovered)} released={len(released)} drafts={len(drafts)}")
    print("released=" + ",".join(migration.filename for migration in released))
    print("drafts=" + ",".join(migration.filename for migration in drafts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
