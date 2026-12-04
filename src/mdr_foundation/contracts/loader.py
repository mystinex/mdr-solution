"""Central contract loader for the approved Gate 3 schemas.

Responsibilities:
- resolve contracts by repo-relative path (never hand-parse a contract);
- validate JSON instances against JSON Schema 2020-12 with ``$ref`` support;
- fail fast on missing/invalid/unsupported ``x-contract-version``;
- generate Pydantic v2 models bound to the authoritative JSON Schema;
- bind fixtures by naming convention and verify valid/invalid expectations.

Field-level code generation is intentionally not performed here: JSON Schema is
the single source of truth, and each generated Pydantic model delegates
``model_validate`` to that schema. This avoids a brittle schema-to-code
translator while still giving services one typed, canonical entry point.
"""

from __future__ import annotations

import copy
import json
import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError, ValidationError
from pydantic import BaseModel, ConfigDict, model_validator
from referencing import Registry, Resource

from mdr_foundation.contracts.errors import (
    ContractError,
    ContractNotFoundError,
    ContractValidationError,
    ContractVersionError,
)

SEMVER_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")
_SCHEMA_SUFFIX = ".schema.json"

_MODEL_CONTRACTS: dict[type[BaseModel], tuple[str, Draft202012Validator]] = {}
_MODEL_SCHEMAS: dict[type[BaseModel], dict[str, Any]] = {}


def default_contracts_root() -> Path:
    """Return the contracts directory, overridable via ``MDR_CONTRACTS_DIR``."""

    override = os.environ.get("MDR_CONTRACTS_DIR")
    if override:
        return Path(override).expanduser().resolve()

    repo_relative = Path(__file__).resolve().parents[3] / "contracts"
    if repo_relative.is_dir():
        return repo_relative

    raise ContractNotFoundError(
        "contracts directory not found; set MDR_CONTRACTS_DIR to the repo contracts folder"
    )


class SchemaBackedModel(BaseModel):
    """Pydantic v2 model whose validation is the bound JSON Schema."""

    model_config = ConfigDict(extra="allow")

    @model_validator(mode="before")
    @classmethod
    def _validate_contract(cls, value: Any) -> Any:
        binding = _MODEL_CONTRACTS.get(cls)
        if binding is not None and not isinstance(value, BaseModel):
            contract, validator = binding
            try:
                validator.validate(value)
            except ValidationError as exc:
                raise ContractValidationError(contract, [exc]) from exc
        return value

    @classmethod
    def contract_schema(cls) -> dict[str, Any]:
        """Return a copy of the contract JSON Schema bound to this model."""

        return copy.deepcopy(_MODEL_SCHEMAS[cls])


def _build_model(
    name: str,
    contract: str,
    validator: Draft202012Validator,
    schema: dict[str, Any],
) -> type[SchemaBackedModel]:
    model = cast(
        type[SchemaBackedModel],
        type(name, (SchemaBackedModel,), {"__doc__": schema.get("description", "")}),
    )
    _MODEL_CONTRACTS[model] = (contract, validator)
    _MODEL_SCHEMAS[model] = schema
    return model


@dataclass(frozen=True, slots=True)
class FixtureValidation:
    """Outcome of binding one fixture to its contract schema."""

    fixture: str
    contract: str
    expected_valid: bool
    actual_valid: bool
    skipped: bool
    error: str | None = None

    @property
    def passed(self) -> bool:
        return self.skipped or self.expected_valid == self.actual_valid


class ContractLoader:
    """Load, validate and model contracts under a contracts root."""

    def __init__(
        self,
        contracts_root: str | Path | None = None,
        *,
        expected_versions: Mapping[str, str] | None = None,
    ) -> None:
        root = Path(contracts_root) if contracts_root is not None else default_contracts_root()
        self._root = root.expanduser().resolve()
        if not self._root.is_dir():
            raise ContractNotFoundError(f"contracts root does not exist: {self._root}")
        self._expected_versions = (
            {str(key): str(value) for key, value in expected_versions.items()}
            if expected_versions is not None
            else None
        )
        self._schemas: dict[str, dict[str, Any]] = {}
        self._validators: dict[str, Draft202012Validator] = {}
        self._models: dict[str, type[SchemaBackedModel]] = {}
        self._registry: Registry | None = None

    @property
    def root(self) -> Path:
        return self._root

    def _relative_key(self, relative_path: str | Path) -> str:
        candidate = Path(relative_path)
        if candidate.is_absolute():
            try:
                candidate = candidate.resolve().relative_to(self._root)
            except ValueError as exc:
                raise ContractNotFoundError(
                    f"contract path is outside the contracts root: {relative_path}"
                ) from exc
        key = candidate.as_posix()
        if not key.endswith(_SCHEMA_SUFFIX):
            raise ContractNotFoundError(f"not a contract schema: {key}")
        resolved = (self._root / key).resolve()
        if not resolved.is_relative_to(self._root):
            raise ContractNotFoundError(f"contract path escapes the contracts root: {key}")
        return key

    def registry(self) -> Registry:
        """Build (once) the ``$ref`` registry from every schema ``$id``."""

        if self._registry is None:
            resources: list[tuple[str, Resource[Any]]] = []
            for path in sorted(self._root.rglob(f"*{_SCHEMA_SUFFIX}")):
                try:
                    document = json.loads(path.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    continue
                if isinstance(document, dict) and isinstance(document.get("$id"), str):
                    resources.append((document["$id"], Resource.from_contents(document)))
            self._registry = Registry().with_resources(resources)
        return self._registry

    def schema(self, relative_path: str | Path) -> dict[str, Any]:
        """Load and integrity-check a contract schema."""

        key = self._relative_key(relative_path)
        if key in self._schemas:
            return copy.deepcopy(self._schemas[key])

        path = self._root / key
        if not path.is_file():
            raise ContractNotFoundError(f"contract not found: {key}")
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ContractError(f"{key}: invalid JSON: {exc}") from exc
        if not isinstance(document, dict):
            raise ContractError(f"{key}: contract schema must be a JSON object")

        try:
            Draft202012Validator.check_schema(document)
        except SchemaError as exc:
            raise ContractError(f"{key}: invalid JSON Schema: {exc.message}") from exc

        version = document.get("x-contract-version")
        if not isinstance(version, str) or not SEMVER_PATTERN.match(version):
            raise ContractVersionError(f"{key}: missing or invalid x-contract-version: {version!r}")
        if self._expected_versions is not None:
            expected = self._expected_versions.get(key)
            if expected is None:
                raise ContractVersionError(f"{key}: contract is not a pinned/known version")
            if expected != version:
                raise ContractVersionError(
                    f"{key}: expected x-contract-version {expected}, found {version}"
                )

        self._schemas[key] = document
        return copy.deepcopy(document)

    def contract_version(self, relative_path: str | Path) -> str:
        document = self.schema(relative_path)
        return str(document["x-contract-version"])

    def validator(self, relative_path: str | Path) -> Draft202012Validator:
        key = self._relative_key(relative_path)
        if key not in self._validators:
            self.schema(key)
            self._validators[key] = Draft202012Validator(
                self._schemas[key], registry=self.registry()
            )
        return self._validators[key]

    def validate(self, relative_path: str | Path, instance: object) -> object:
        """Validate an instance; raise ``ContractValidationError`` on failure."""

        key = self._relative_key(relative_path)
        errors = sorted(
            self.validator(key).iter_errors(instance),
            key=lambda error: list(error.absolute_path),
        )
        if errors:
            raise ContractValidationError(key, errors)
        return instance

    def is_valid(self, relative_path: str | Path, instance: object) -> bool:
        try:
            self.validate(relative_path, instance)
        except ContractValidationError:
            return False
        return True

    def model(self, relative_path: str | Path) -> type[SchemaBackedModel]:
        """Return a Pydantic v2 model bound to the contract schema."""

        key = self._relative_key(relative_path)
        if key in self._models:
            return self._models[key]

        document = self.schema(key)
        title = document.get("title")
        name = str(title) if isinstance(title, str) and title else Path(key).stem.split(".")[0]
        model = _build_model(name, key, self.validator(key), document)
        self._models[key] = model
        return model

    def list_contracts(self) -> list[str]:
        return sorted(
            path.relative_to(self._root).as_posix()
            for path in self._root.rglob(f"*{_SCHEMA_SUFFIX}")
        )

    def _infer_contract_for_fixture(self, fixture: Path) -> str | None:
        fixtures_root = self._root / "fixtures"
        relative = fixture.relative_to(fixtures_root)
        stem = fixture.name.split(".", 1)[0]
        direct = self._root / relative.parent / f"{stem}{_SCHEMA_SUFFIX}"
        if direct.is_file():
            return direct.relative_to(self._root).as_posix()

        candidates = sorted(self._root.rglob(f"{stem}{_SCHEMA_SUFFIX}"))
        if len(candidates) == 1:
            return candidates[0].relative_to(self._root).as_posix()
        return None

    def validate_fixtures(self) -> list[FixtureValidation]:
        """Bind fixtures by naming convention and check valid/invalid outcomes."""

        results: list[FixtureValidation] = []
        fixtures_root = self._root / "fixtures"
        if not fixtures_root.is_dir():
            return results

        for fixture in sorted(fixtures_root.rglob("*.json")):
            relative = fixture.relative_to(self._root).as_posix()
            contract = self._infer_contract_for_fixture(fixture)
            lower_name = fixture.name.lower()
            expected_valid = ".valid" in lower_name
            expected_invalid = ".invalid" in lower_name

            if contract is None or not (expected_valid or expected_invalid):
                results.append(
                    FixtureValidation(
                        fixture=relative,
                        contract=contract or "",
                        expected_valid=expected_valid,
                        actual_valid=False,
                        skipped=True,
                    )
                )
                continue

            try:
                instance = json.loads(fixture.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                results.append(
                    FixtureValidation(
                        fixture=relative,
                        contract=contract,
                        expected_valid=expected_valid,
                        actual_valid=False,
                        skipped=False,
                        error=f"invalid JSON: {exc}",
                    )
                )
                continue

            error: str | None = None
            try:
                self.validate(contract, instance)
                actual_valid = True
            except ContractValidationError as exc:
                actual_valid = False
                error = str(exc)

            results.append(
                FixtureValidation(
                    fixture=relative,
                    contract=contract,
                    expected_valid=expected_valid,
                    actual_valid=actual_valid,
                    skipped=False,
                    error=error,
                )
            )
        return results

    def fixture_mismatches(self) -> Sequence[FixtureValidation]:
        return [result for result in self.validate_fixtures() if not result.passed]
