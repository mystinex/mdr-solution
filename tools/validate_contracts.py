"""Validate contract JSON documents and JSON Schemas.

F0 baseline validation job:

1. Parses every JSON document under ``contracts/``.
2. Checks every ``*.schema.json`` document against the JSON Schema 2020-12
   metaschema.
3. Verifies that local (relative-file) ``$ref`` targets exist.

Fixture-to-schema binding is added in F2/F5 when the contract loader lands.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "contracts"


def _iter_json(path: Path) -> Iterator[Path]:
    yield from sorted(path.rglob("*.json"))


def _iter_refs(node: Any) -> Iterator[str]:
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str):
            yield ref
        for value in node.values():
            yield from _iter_refs(value)
    elif isinstance(node, list):
        for item in node:
            yield from _iter_refs(item)


def _local_ref_target(ref: str) -> str | None:
    if ref.startswith("#") or "://" in ref:
        return None
    return ref.split("#", 1)[0]


def validate() -> list[str]:
    """Return a list of validation errors (empty when contracts are valid)."""

    errors: list[str] = []
    parsed = 0
    schemas = 0
    refs_checked = 0

    for path in _iter_json(CONTRACTS):
        rel = path.relative_to(ROOT).as_posix()
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{rel}: invalid JSON: {exc}")
            continue

        parsed += 1

        if path.name.endswith(".schema.json"):
            schemas += 1
            try:
                Draft202012Validator.check_schema(document)
            except SchemaError as exc:
                errors.append(f"{rel}: invalid JSON Schema: {exc.message}")

        for ref in _iter_refs(document):
            target = _local_ref_target(ref)
            if target is None:
                continue
            refs_checked += 1
            if not (path.parent / target).resolve().is_file():
                errors.append(f"{rel}: unresolved $ref target '{ref}'")

    print(
        "parsed_documents="
        f"{parsed} schemas_checked={schemas} "
        f"local_refs_checked={refs_checked} errors={len(errors)}"
    )
    return errors


def main() -> int:
    errors = validate()
    for error in errors:
        print(f"ERROR {error}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
