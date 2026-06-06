"""aethon-rabbitmq — RabbitMQ connection management, channel lifecycle, reconnection."""

from aethon.rabbitmq.async_factory import create_async_channel
from aethon.rabbitmq.async_resilient import AsyncResilientConnection
from aethon.rabbitmq.config import ConnectionConfig
from aethon.rabbitmq.health import HealthResult, async_healthcheck, healthcheck
from aethon.rabbitmq.resilient import ResilientConnection, reconnectable_exceptions
from aethon.rabbitmq.sync_factory import create_channel, create_connection

__all__ = [
    # Config
    "ConnectionConfig",
    # Sync (requires [sync] extra)
    "create_connection",
    "create_channel",
    "ResilientConnection",
    "reconnectable_exceptions",
    # Async (requires [async] extra)
    "create_async_channel",
    "AsyncResilientConnection",
    # Health
    "healthcheck",
    "async_healthcheck",
    "HealthResult",
]
