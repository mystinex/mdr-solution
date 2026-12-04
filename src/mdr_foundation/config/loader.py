"""Load versioned JSON config instances bound to approved contract schemas.

Every config is validated against a canonical Gate 3 schema before use. A short
tenant-scoped cache (default 5 minutes) avoids re-reading/re-validating hot
configs. Configs are never hand-parsed by services.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from mdr_foundation.config.cache import (
    AsyncCache,
    build_config_cache_key,
    physical_cache_key,
)
from mdr_foundation.contracts import (
    ContractLoader,
    ContractValidationError,
)
from mdr_foundation.contracts.loader import SchemaBackedModel


class ConfigError(Exception):
    """Base error for configuration loading."""


class ConfigNotFoundError(ConfigError):
    """Raised when a config file does not exist or is not JSON."""


class ConfigValidationError(ConfigError):
    """Raised when a config instance fails its contract schema."""


class ConfigVersionError(ConfigError):
    """Raised when the config instance has no usable version."""


@dataclass(frozen=True, slots=True)
class ConfigDocument:
    """A validated config instance plus cache/provenance metadata."""

    resource: str
    version: str
    schema_path: str
    tenant_id: str
    data: dict[str, Any]
    source: str


class ConfigLoader:
    """Validate and cache versioned config instances against contracts."""

    def __init__(
        self,
        contract_loader: ContractLoader | None = None,
        cache: AsyncCache | None = None,
        *,
        key_prefix: str = "mdr",
        ttl_seconds: int = 300,
        version_field: str = "version",
    ) -> None:
        self._contracts = contract_loader or ContractLoader()
        self._cache = cache
        self._key_prefix = key_prefix
        self._ttl_seconds = ttl_seconds
        self._version_field = version_field

    async def load(
        self,
        config_path: str | Path,
        *,
        schema_path: str,
        resource: str,
        tenant_id: str = "platform",
        version_field: str | None = None,
        use_cache: bool = True,
    ) -> ConfigDocument:
        path = Path(config_path)
        data = self._read(path)
        self._validate(schema_path, data)

        field = version_field or self._version_field
        version = self._extract_version(data, field, path)

        if self._cache is not None and use_cache:
            logical = build_config_cache_key(tenant_id, resource, version)
            key = physical_cache_key(self._key_prefix, logical)
            cached = await self._cache.get(key)
            if cached is not None:
                try:
                    cached_data = json.loads(cached)
                    self._validate(schema_path, cached_data)
                except (json.JSONDecodeError, ConfigValidationError):
                    pass
                else:
                    return ConfigDocument(
                        resource=resource,
                        version=version,
                        schema_path=schema_path,
                        tenant_id=tenant_id,
                        data=cached_data,
                        source="cache",
                    )

            await self._cache.set(key, json.dumps(data), ex=self._ttl_seconds)

        return ConfigDocument(
            resource=resource,
            version=version,
            schema_path=schema_path,
            tenant_id=tenant_id,
            data=data,
            source="file",
        )

    async def load_model(
        self,
        config_path: str | Path,
        *,
        schema_path: str,
        resource: str,
        tenant_id: str = "platform",
        version_field: str | None = None,
        use_cache: bool = True,
    ) -> SchemaBackedModel:
        """Load a config and return it as the Pydantic model bound to the schema."""

        document = await self.load(
            config_path,
            schema_path=schema_path,
            resource=resource,
            tenant_id=tenant_id,
            version_field=version_field,
            use_cache=use_cache,
        )
        return self._contracts.model(schema_path).model_validate(document.data)

    def contract_loader(self) -> ContractLoader:
        return self._contracts

    def _read(self, path: Path) -> dict[str, Any]:
        if not path.is_file():
            raise ConfigNotFoundError(f"config not found: {path}")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ConfigNotFoundError(f"{path}: invalid JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise ConfigNotFoundError(f"{path}: config must be a JSON object")
        return data

    def _validate(self, schema_path: str, data: object) -> None:
        try:
            self._contracts.validate(schema_path, data)
        except ContractValidationError as exc:
            raise ConfigValidationError(str(exc)) from exc

    @staticmethod
    def _extract_version(data: dict[str, Any], field: str, path: Path) -> str:
        version = data.get(field)
        if not isinstance(version, str) or not version:
            raise ConfigVersionError(f"{path}: missing or empty '{field}'")
        return version
