"""aethon-rabbitmq — RabbitMQ connection management, channel lifecycle, reconnection.

Phase B exports (config + factories). Full API added in Phases C–E.
"""

from aethon.rabbitmq.async_factory import create_async_channel
from aethon.rabbitmq.config import ConnectionConfig
from aethon.rabbitmq.sync_factory import create_channel, create_connection

__all__ = [
    # Config
    "ConnectionConfig",
    # Sync (requires [sync] extra)
    "create_connection",
    "create_channel",
    # Async (requires [async] extra)
    "create_async_channel",
]
