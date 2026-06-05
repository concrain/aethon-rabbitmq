"""aethon-rabbitmq — RabbitMQ connection management, channel lifecycle, reconnection.

Phase C exports (config + factories + reconnection). Full API added in Phases D–E.
"""

from aethon.rabbitmq.async_factory import create_async_channel
from aethon.rabbitmq.async_resilient import AsyncResilientConnection
from aethon.rabbitmq.config import ConnectionConfig
from aethon.rabbitmq.resilient import ResilientConnection
from aethon.rabbitmq.sync_factory import create_channel, create_connection

__all__ = [
    # Config
    "ConnectionConfig",
    # Sync (requires [sync] extra)
    "create_connection",
    "create_channel",
    "ResilientConnection",
    # Async (requires [async] extra)
    "create_async_channel",
    "AsyncResilientConnection",
]
