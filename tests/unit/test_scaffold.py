"""F0 scaffold smoke tests: the toolchain layout is importable and valid."""

from __future__ import annotations

import importlib

import pytest

from mdr_foundation import __version__

SERVICE_MODULES = [
    "ingestion_normalizer",
    "detection_correlation",
    "mitre_rag",
    "scoring_incident",
]


def test_foundation_version_is_semver_like() -> None:
    parts = __version__.split(".")
    assert len(parts) == 3
    assert all(part.isdigit() for part in parts)


@pytest.mark.parametrize("module_name", SERVICE_MODULES)
def test_service_package_is_importable(module_name: str) -> None:
    module = importlib.import_module(module_name)
    assert module.__doc__
