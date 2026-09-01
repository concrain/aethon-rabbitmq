"""Integration tests — reconnection after broker kills all connections."""

from __future__ import annotations

import asyncio
import subprocess
import threading

import pytest

from aethon.rabbitmq.async_resilient import AsyncResilientConnection
from aethon.rabbitmq.config import ConnectionConfig
from aethon.rabbitmq.resilient import ResilientConnection
from aethon.rabbitmq.sync_factory import create_channel

TEST_URL = "amqp://guest:guest@localhost:5673/"
TEST_CONFIG = ConnectionConfig(url=TEST_URL, heartbeat=5, connection_timeout=5.0)


def _kill_connections() -> None:
    """Kill all connections on the test broker via rabbitmqctl."""
    subprocess.run(  # deliberate-suppress: check=True raises CalledProcessError
        ["docker", "exec", "test-rmq", "rabbitmqctl", "close_all_connections", "test"],
        check=True,
        capture_output=True,
    )


@pytest.mark.timeout(30)
class TestSyncReconnection:
    """ResilientConnection reconnects after broker kills connections."""

    def test_reconnect_with_channel_recreation(self, queue_name: str) -> None:
        reconnected = threading.Event()
        channels: list[object] = []

        def on_reconnect(new_conn: object) -> None:
            ch = create_channel(new_conn, prefetch=1)  # type: ignore[arg-type]
            ch.queue_declare(queue=queue_name, durable=True)
            channels.append(ch)
            reconnected.set()

        conn = ResilientConnection(TEST_CONFIG, on_reconnect=on_reconnect)

        # Initial setup — durable non-exclusive queue
        ch = create_channel(conn.connection, prefetch=1)
        ch.queue_declare(queue=queue_name, durable=True)

        # Kill all connections
        _kill_connections()

        # Force pika to detect the closed connection via the raw handle
        import time

        time.sleep(1)  # allow close frame to arrive
        try:
            conn._connection.process_data_events(time_limit=0)  # type: ignore[union-attr]
        except Exception:  # deliberate-suppress: force pika to see closed connection
            pass

        # Access .connection — sees is_open=False, triggers reconnection + on_reconnect
        _ = conn.connection

        # Wait for on_reconnect
        assert reconnected.wait(timeout=20), "Reconnection did not complete"
        assert len(channels) == 1

        # Publish after reconnect — verify channel works
        channels[0].basic_publish(  # type: ignore[union-attr]
            exchange="", routing_key=queue_name, body=b"after"
        )

        # Consume
        method, _, body = channels[0].basic_get(  # type: ignore[union-attr]
            queue=queue_name, auto_ack=True
        )
        assert body == b"after"

        # Cleanup
        channels[0].queue_delete(queue=queue_name)  # type: ignore[union-attr]
        conn.close()


@pytest.mark.timeout(30)
class TestAsyncReconnection:
    """AsyncResilientConnection reconnects after broker kills connections."""

    async def test_channel_survives_reconnection(self, queue_name: str) -> None:
        reconnected = asyncio.Event()

        async with AsyncResilientConnection(
            TEST_CONFIG, on_reconnect=lambda: reconnected.set()
        ) as conn:
            ch = await conn.connection.channel()
            await ch.set_qos(prefetch_count=1)
            queue = await ch.declare_queue(queue_name, durable=True)

            # Kill connections
            _kill_connections()

            # Wait for reconnection
            await asyncio.wait_for(reconnected.wait(), timeout=20)

            # Publish after reconnection
            import aio_pika

            await ch.default_exchange.publish(
                aio_pika.Message(body=b"after-async"),
                routing_key=queue_name,
            )

            # Consume
            msg = await queue.get(timeout=5)
            assert msg.body == b"after-async"
            await msg.ack()

            # Cleanup
            await queue.delete()
