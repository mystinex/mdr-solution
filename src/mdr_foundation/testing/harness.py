"""Reusable stream/topic test harness for consuming canonical streams."""

from __future__ import annotations

from mdr_foundation.broker.interface import MessageBroker
from mdr_foundation.broker.models import (
    MessageEnvelope,
    ReceivedMessage,
    StreamName,
)


class StreamHarness:
    """Small wrapper around ``MessageBroker`` for local/dev stream smoke tests."""

    def __init__(
        self,
        broker: MessageBroker,
        stream: StreamName,
        group: str,
        consumer: str = "harness-consumer",
    ) -> None:
        self._broker = broker
        self._stream = stream
        self._group = group
        self._consumer = consumer

    @property
    def stream(self) -> StreamName:
        return self._stream

    @property
    def group(self) -> str:
        return self._group

    async def prepare(self) -> StreamHarness:
        await self._broker.ensure_group(self._stream, self._group)
        return self

    async def publish(self, envelope: MessageEnvelope) -> str:
        return await self._broker.publish(envelope)

    async def consume(
        self,
        *,
        count: int = 10,
        block_ms: int = 50,
    ) -> list[ReceivedMessage]:
        return await self._broker.consume(
            self._stream,
            self._group,
            self._consumer,
            count=count,
            block_ms=block_ms,
        )

    async def drain(
        self,
        *,
        max_batches: int = 10,
        count: int = 10,
        block_ms: int = 20,
    ) -> list[ReceivedMessage]:
        messages: list[ReceivedMessage] = []
        for _ in range(max_batches):
            batch = await self.consume(count=count, block_ms=block_ms)
            if not batch:
                break
            messages.extend(batch)
        return messages

    async def ack_all(self, messages: list[ReceivedMessage]) -> None:
        for message in messages:
            await self._broker.ack(message)
