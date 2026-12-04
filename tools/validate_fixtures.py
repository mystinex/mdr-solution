"""Validate every contract fixture against its bound Gate 3 schema.

Usage:
    python tools/validate_fixtures.py
"""

from __future__ import annotations

import sys

from mdr_foundation.contracts import ContractLoader


def main() -> int:
    loader = ContractLoader()
    results = loader.validate_fixtures()
    validated = [result for result in results if not result.skipped]
    skipped = [result for result in results if result.skipped]
    mismatches = [result for result in results if not result.passed]

    print(f"validated={len(validated)} skipped={len(skipped)} mismatches={len(mismatches)}")
    for result in mismatches:
        print(
            f"MISMATCH {result.fixture} -> {result.contract}: {result.error}",
            file=sys.stderr,
        )
    return 1 if mismatches else 0


if __name__ == "__main__":
    raise SystemExit(main())
