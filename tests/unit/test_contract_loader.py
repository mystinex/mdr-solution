"""Unit tests for the contract loader, Pydantic binding and fixture coverage."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import BaseModel

from mdr_foundation.contracts import (
    ContractLoader,
    ContractNotFoundError,
    ContractValidationError,
    ContractVersionError,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
MESSAGING_SCHEMA = "messaging/messaging-envelope.schema.json"
MESSAGING_VALID = REPO_ROOT / "contracts/fixtures/messaging/messaging-envelope.valid-full.json"
MESSAGING_INVALID = (
    REPO_ROOT / "contracts/fixtures/messaging/messaging-envelope.invalid-bad-stream.json"
)


def _load_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def test_schema_loads_and_reports_contract_version() -> None:
    loader = ContractLoader()
    assert loader.contract_version(MESSAGING_SCHEMA) == "1.0.0"
    schema = loader.schema(MESSAGING_SCHEMA)
    assert schema["title"] == "MessagingEnvelope"
    assert MESSAGING_SCHEMA in loader.list_contracts()


def test_validate_accepts_valid_and_rejects_invalid_fixtures() -> None:
    loader = ContractLoader()
    loader.validate(MESSAGING_SCHEMA, _load_json(MESSAGING_VALID))
    assert loader.is_valid(MESSAGING_SCHEMA, _load_json(MESSAGING_VALID)) is True

    with pytest.raises(ContractValidationError):
        loader.validate(MESSAGING_SCHEMA, _load_json(MESSAGING_INVALID))
    assert loader.is_valid(MESSAGING_SCHEMA, _load_json(MESSAGING_INVALID)) is False


def test_missing_contract_raises() -> None:
    loader = ContractLoader()
    with pytest.raises(ContractNotFoundError):
        loader.schema("messaging/does-not-exist.schema.json")


def _write_schema(root: Path, name: str, version: object) -> None:
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": f"https://mdr.local/test/{name}",
        "title": "TestContract",
        "type": "object",
    }
    if version is not None:
        schema["x-contract-version"] = version
    (root / f"{name}.schema.json").write_text(json.dumps(schema), encoding="utf-8")


def test_invalid_or_missing_x_contract_version_is_rejected(tmp_path: Path) -> None:
    _write_schema(tmp_path, "bad-version", "not-a-version")
    _write_schema(tmp_path, "missing-version", None)

    loader = ContractLoader(tmp_path)
    with pytest.raises(ContractVersionError):
        loader.schema("bad-version.schema.json")
    with pytest.raises(ContractVersionError):
        loader.schema("missing-version.schema.json")


def test_expected_version_pinning_is_enforced(tmp_path: Path) -> None:
    _write_schema(tmp_path, "pinned", "1.0.0")

    ok = ContractLoader(tmp_path, expected_versions={"pinned.schema.json": "1.0.0"})
    assert ok.contract_version("pinned.schema.json") == "1.0.0"

    mismatched = ContractLoader(tmp_path, expected_versions={"pinned.schema.json": "2.0.0"})
    with pytest.raises(ContractVersionError):
        mismatched.schema("pinned.schema.json")

    unknown = ContractLoader(tmp_path, expected_versions={})
    with pytest.raises(ContractVersionError):
        unknown.schema("pinned.schema.json")


def test_pydantic_model_is_bound_to_contract_schema() -> None:
    loader = ContractLoader()
    model = loader.model(MESSAGING_SCHEMA)

    instance = model.model_validate(_load_json(MESSAGING_VALID))
    assert isinstance(instance, BaseModel)
    dumped = instance.model_dump()
    assert dumped["tenant_id"] == "tenant-acme-001"
    assert dumped["stream"] == "mdr.gold.detect"

    assert model.contract_schema()["title"] == "MessagingEnvelope"

    with pytest.raises(ContractValidationError):
        model.model_validate(_load_json(MESSAGING_INVALID))


def test_fixture_binding_has_no_mismatches() -> None:
    loader = ContractLoader()
    results = loader.validate_fixtures()

    mismatches = [result for result in results if not result.passed]
    assert mismatches == []

    validated = [result for result in results if not result.skipped]
    skipped = [result for result in results if result.skipped]
    assert len(validated) >= 300
    assert any(result.fixture.startswith("fixtures/golden/") for result in skipped)
