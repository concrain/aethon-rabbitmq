"""Integration tests — publish/consume round trip, both sync and async."""

from __future__ import annotations

import aio_pika
import pytest

from aethon.rabbitmq.async_factory import create_async_channel
from aethon.rabbitmq.async_resilient import AsyncResilientConnection
from aethon.rabbitmq.config import ConnectionConfig
from aethon.rabbitmq.sync_factory import create_channel, create_connection

TEST_URL = "amqp://guest:guest@localhost:5673/"


@pytest.mark.timeout(15)
class TestSyncRoundTrip:
    """Sync pika publish/consume round trip."""

    def test_publish_consume(self, config: ConnectionConfig, queue_name: str) -> None:
        conn = create_connection(config)
        try:
            ch = create_channel(conn, prefetch=1)
            ch.queue_declare(queue=queue_name, auto_delete=True)

            ch.basic_publish(
                exchange="", routing_key=queue_name, body=b"hello sync"
            )

            method, _, body = ch.basic_get(queue=queue_name, auto_ack=True)
            assert method is not None
            assert body == b"hello sync"
        finally:
            conn.close()


@pytest.mark.timeout(15)
class TestAsyncRoundTrip:
    """Async round trip using AsyncResilientConnection + create_async_channel."""

    async def test_publish_consume(
        self, config: ConnectionConfig, queue_name: str
    ) -> None:
        async with AsyncResilientConnection(config) as conn:
            ch = await create_async_channel(conn.connection, prefetch=1)

            queue = await ch.declare_queue(queue_name, auto_delete=True)

            await ch.default_exchange.publish(
                aio_pika.Message(body=b"hello async"),
                routing_key=queue_name,
            )

            msg = await queue.get(timeout=5)
            assert msg is not None
            assert msg.body == b"hello async"
            await msg.ack()
