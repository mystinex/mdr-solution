"""Shared helpers to validate instances against the approved Gate 3 contracts."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

REPO_ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = REPO_ROOT / "contracts"


@lru_cache(maxsize=1)
def contract_registry() -> Registry:
    resources = []
    for path in sorted(CONTRACTS.rglob("*.schema.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        schema_id = document.get("$id") if isinstance(document, dict) else None
        if isinstance(schema_id, str):
            resources.append((schema_id, Resource.from_contents(document)))
    return Registry().with_resources(resources)


def contract_validator(relative_path: str) -> Draft202012Validator:
    document = json.loads((CONTRACTS / relative_path).read_text(encoding="utf-8"))
    return Draft202012Validator(document, registry=contract_registry())
