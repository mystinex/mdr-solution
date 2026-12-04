"""Redis key builders from ``contracts/persistence/redis-key-layout``.

Non-stream keys are tenant-scoped and carry a deployment-wide prefix; logical
(stream) keys equal the canonical stream name in the MVP.
"""

from __future__ import annotations

from mdr_foundation.broker.models import SourceStage


def build_idempotency_key(
    tenant_id: str,
    stage: SourceStage | str,
    idempotency_key: str,
) -> str:
    """Build the logical idempotency key ``tenant:{tenant_id}:idem:{stage}:{key}``."""

    stage_value = stage.value if isinstance(stage, SourceStage) else stage
    return f"tenant:{tenant_id}:idem:{stage_value}:{idempotency_key}"


def apply_key_prefix(prefix: str, logical_key: str) -> str:
    """Apply the deployment-wide Redis key prefix to a logical key."""

    return f"{prefix}:{logical_key}" if prefix else logical_key
