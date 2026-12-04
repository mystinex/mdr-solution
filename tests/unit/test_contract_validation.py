"""Contract schema validation is part of the foundation test baseline."""

from __future__ import annotations

from tools.validate_contracts import validate


def test_contracts_and_schemas_validate() -> None:
    assert validate() == []
