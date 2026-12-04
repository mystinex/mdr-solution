"""Secret-manager interface and local/dev stubs.

Secrets are resolved by reference (``env:NAME`` / ``memory:NAME`` / plain name)
and are never hardcoded or logged. Deployed environments provide a real
secret-manager implementation behind the same interface.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from typing import Protocol, runtime_checkable

_SECRET_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_ALLOWED_SCHEMES = {"env", "memory"}


class SecretError(Exception):
    """Base error for secret resolution."""


class InvalidSecretRefError(SecretError):
    """Raised when a secret reference is malformed or unsupported."""


class SecretNotFoundError(SecretError):
    """Raised when the referenced secret does not exist."""


def secret_name(secret_ref: str) -> str:
    """Parse a secret reference and return the bare secret name."""

    if not isinstance(secret_ref, str) or not secret_ref.strip():
        raise InvalidSecretRefError("secret_ref must be a non-empty string")

    if "://" in secret_ref:
        scheme, _, name = secret_ref.partition("://")
    elif ":" in secret_ref:
        scheme, _, name = secret_ref.partition(":")
    else:
        scheme, name = "env", secret_ref

    if scheme.lower() not in _ALLOWED_SCHEMES:
        raise InvalidSecretRefError(f"unsupported secret ref scheme: {scheme}")
    if not _SECRET_NAME.match(name):
        raise InvalidSecretRefError(f"invalid secret name: {name!r}")
    return name


@runtime_checkable
class SecretManager(Protocol):
    async def resolve(self, secret_ref: str) -> str: ...


class EnvSecretManager:
    """Local/dev stub: resolve ``env:NAME`` from ``MDR_SECRET_NAME``."""

    def __init__(
        self,
        *,
        prefix: str = "MDR_SECRET_",
        environ: Mapping[str, str] | None = None,
    ) -> None:
        self._prefix = prefix
        self._environ = environ if environ is not None else os.environ

    async def resolve(self, secret_ref: str) -> str:
        name = secret_name(secret_ref)
        env_key = name if name.startswith(self._prefix) else f"{self._prefix}{name}"
        value = self._environ.get(env_key)
        if value is None:
            raise SecretNotFoundError(f"secret not found: {secret_ref}")
        return value


class InMemorySecretManager:
    """Test/dev stub backed by an in-memory mapping."""

    def __init__(self, secrets: Mapping[str, str]) -> None:
        self._secrets = dict(secrets)

    async def resolve(self, secret_ref: str) -> str:
        name = secret_name(secret_ref)
        try:
            return self._secrets[name]
        except KeyError:
            raise SecretNotFoundError(f"secret not found: {secret_ref}") from None
