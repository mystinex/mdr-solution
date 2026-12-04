"""Unit tests for broker envelope models, stream policies, keys and backoff."""

from __future__ import annotations

import json

import pytest
from tests.contract_support import REPO_ROOT, contract_validator

from mdr_foundation.broker import MessageBroker, RedisStreamsBroker
from mdr_foundation.broker.keys import apply_key_prefix, build_idempotency_key
from mdr_foundation.broker.models import (
    DlqEnvelope,
    FailureCategory,
    FailureOutcome,
    MessageEnvelope,
    SourceStage,
    StreamName,
)
from mdr_foundation.broker.retry import RetryPolicy, compute_backoff_ms
from mdr_foundation.broker.streams import DEFAULT_STREAM_POLICIES, get_policy


def _envelope(**overrides: object) -> MessageEnvelope:
    values: dict[str, object] = {
        "stream": StreamName.GOLD_DETECT,
        "tenant_id": "tenant-acme-001",
        "trace_id": "trace-0000000000000001",
        "idempotency_key": "idem-unit-0001",
        "producer": "unit-test",
        "schema_ref": "https://mdr.local/contracts/silver/silver-envelope.schema.json@1.0.0",
        "schema_version": "1.0.0",
        "payload": {"EventID": 4624},
        "partition_key": "tenant-acme-001:win-endpoint-0001",
    }
    values.update(overrides)
    return MessageEnvelope(**values)  # type: ignore[arg-type]


def _dlq(**overrides: object) -> DlqEnvelope:
    values: dict[str, object] = {
        "source_stage": SourceStage.DETECTION,
        "source_stream": StreamName.GOLD_DETECT,
        "consumer_group": "cg.detection-engine",
        "failure_category": FailureCategory.DETECTION_ERROR,
        "error_code": "E_PATTERN_ERROR",
        "error_message": "pattern evaluation failed",
        "attempt": 5,
        "tenant_id": "tenant-acme-001",
        "trace_id": "trace-0000000000000001",
        "idempotency_key": "idem-unit-0001",
        "original_envelope": _envelope().to_dict(),
    }
    values.update(overrides)
    return DlqEnvelope(**values)  # type: ignore[arg-type]


def test_message_envelope_validates_against_contract() -> None:
    contract_validator("messaging/messaging-envelope.schema.json").validate(_envelope().to_dict())


def test_dlq_envelope_validates_against_contract() -> None:
    contract_validator("pipeline/dlq-envelope.schema.json").validate(_dlq().to_dict())


def test_valid_full_fixture_round_trips_through_models() -> None:
    fixture = json.loads(
        (REPO_ROOT / "contracts/fixtures/messaging/messaging-envelope.valid-full.json").read_text(
            encoding="utf-8"
        )
    )
    envelope = MessageEnvelope.from_dict(fixture)
    contract_validator("messaging/messaging-envelope.schema.json").validate(envelope.to_dict())
    assert envelope.stream is StreamName.GOLD_DETECT
    assert envelope.tenant_id == fixture["tenant_id"]


def test_wire_round_trip_preserves_envelope() -> None:
    envelope = _envelope()
    assert MessageEnvelope.from_wire(envelope.to_wire()) == envelope


def test_next_attempt_is_redelivered_with_new_message_id() -> None:
    envelope = _envelope(attempt=2)
    retried = envelope.next_attempt()
    assert retried.attempt == 3
    assert retried.redelivered is True
    assert retried.message_id != envelope.message_id
    assert retried.payload == envelope.payload


def test_stream_policies_match_redis_key_layout_contract() -> None:
    assert len(DEFAULT_STREAM_POLICIES) == 8
    assert get_policy(StreamName.GOLD_DETECT).consumer_groups == ("cg.detection-engine",)
    assert get_policy(StreamName.GOLD_DETECT).maxlen == 100_000
    assert get_policy(StreamName.GOLD_DETECT).max_delivery_attempts == 5
    assert get_policy(StreamName.NOTIFICATIONS_DISPATCH).maxlen == 50_000
    assert get_policy(StreamName.DLQ).max_delivery_attempts == 1
    assert get_policy(StreamName.DLQ).claim_idle_ms == 300_000


def test_idempotency_key_is_tenant_and_stage_scoped() -> None:
    key = build_idempotency_key("tenant-a", SourceStage.DETECTION, "abc")
    assert key == "tenant:tenant-a:idem:detection:abc"
    assert apply_key_prefix("mdr", key) == "mdr:tenant:tenant-a:idem:detection:abc"
    assert apply_key_prefix("", key) == key


def test_backoff_is_exponential_bounded_and_jittered() -> None:
    policy = RetryPolicy(max_attempts=5, base_delay_ms=100, max_delay_ms=1_000, jitter_ratio=0.2)
    assert compute_backoff_ms(1, policy) == 100
    assert compute_backoff_ms(2, policy) == 200
    assert compute_backoff_ms(9, policy) == 1_000
    assert compute_backoff_ms(3, policy, random_value=0.5) == 400
    assert compute_backoff_ms(1, policy, random_value=0.0) == 80
    assert compute_backoff_ms(1, policy, random_value=1.0) == 120
    with pytest.raises(ValueError):
        compute_backoff_ms(0, policy)


def test_failure_outcome_is_immutable_value() -> None:
    outcome = FailureOutcome(action="retried", broker_message_id="1-0", attempt=2)
    assert outcome.action == "retried"
    assert outcome.attempt == 2


def test_broker_interface_is_abstract_and_redis_adapter_conforms() -> None:
    assert issubclass(RedisStreamsBroker, MessageBroker)
    with pytest.raises(TypeError):
        MessageBroker()  # type: ignore[abstract]
