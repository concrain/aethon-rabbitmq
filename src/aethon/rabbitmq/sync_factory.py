"""Sync connection and channel factories for pika.

Requires the [sync] extra: ``pip install aethon-rabbitmq[sync]``.
Lazy import — pika is imported at call time, not module load.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pika
    import pika.adapters.blocking_connection

from aethon.rabbitmq.config import ConnectionConfig


def create_connection(config: ConnectionConfig) -> pika.BlockingConnection:
    """Create a bare pika BlockingConnection from config.

    No reconnection logic — use ResilientConnection (Phase C) for that.
    Useful for integration tests, health check setup, and one-off scripts.
    """
    import pika as _pika

    params = _pika.URLParameters(config.url)
    params.heartbeat = config.heartbeat
    params.blocked_connection_timeout = config.connection_timeout
    return _pika.BlockingConnection(params)


def create_channel(
    connection: pika.BlockingConnection,
    *,
    prefetch: int = 1,
) -> pika.adapters.blocking_connection.BlockingChannel:
    """Create a channel with QoS prefetch on a raw pika connection.

    Accepts raw pika.BlockingConnection ONLY — not ResilientConnection.
    This prevents reentrancy: calling create_channel() inside on_reconnect
    with a ResilientConnection would reenter the .connection property
    mid-reconnection.
    """
    ch = connection.channel()
    ch.basic_qos(prefetch_count=prefetch)
    return ch
