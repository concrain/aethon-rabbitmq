"""aethon-rabbitmq — RabbitMQ connection management, channel lifecycle, reconnection.

Phase A exports (config only). Full API added in Phases B–E.
"""

from aethon.rabbitmq.config import ConnectionConfig

__all__ = [
    "ConnectionConfig",
]
