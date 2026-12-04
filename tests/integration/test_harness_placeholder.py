"""Placeholder integration test.

Real integration tests are added per milestone (F1 broker, F3 persistence).
They are marked ``integration`` so unit-only runs can exclude them.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.integration


def test_integration_harness_placeholder() -> None:
    pytest.skip("No integration tests yet; added from F1 onward.")
