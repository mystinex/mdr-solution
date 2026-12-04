"""Errors raised by the contract and configuration loaders."""

from __future__ import annotations

from collections.abc import Sequence

from jsonschema.exceptions import ValidationError


class ContractError(Exception):
    """Base error for contract loading and validation."""


class ContractNotFoundError(ContractError):
    """Raised when a contract file does not exist."""


class ContractVersionError(ContractError):
    """Raised when ``x-contract-version`` is missing, malformed or unsupported."""


class ContractValidationError(ContractError):
    """Raised when an instance does not satisfy its contract schema."""

    def __init__(self, contract: str, errors: Sequence[ValidationError]) -> None:
        self.contract = contract
        self.errors = tuple(errors)
        first = self.errors[0]
        location = "/".join(str(part) for part in first.absolute_path) or "$"
        super().__init__(f"{contract}: {location}: {first.message}")
