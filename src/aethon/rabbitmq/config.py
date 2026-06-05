"""ConnectionConfig — URL-first RabbitMQ connection configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class ConnectionConfig:
    """RabbitMQ connection configuration. URL-first — matches RABBITMQ_URL env var.

    Attributes:
        url: AMQP URI, e.g. "amqp://user:pass@host:5672/vhost".
        heartbeat: Heartbeat interval in seconds. 0 disables.
        connection_timeout: Seconds to wait for initial TCP connection.
    """

    url: str
    heartbeat: int = 60
    connection_timeout: float = 5.0

    @classmethod
    def from_env(
        cls, var: str = "RABBITMQ_URL", **overrides: object
    ) -> ConnectionConfig:
        """Create config from environment variable.

        Raises ValueError if the variable is unset or empty.

        Intentional divergence from redis_from_url() which returns None:
        Redis is optional for some services; RabbitMQ is required for any
        service that imports this package. Raising is the correct behavior.
        """
        url = os.environ.get(var)
        if not url:
            raise ValueError(f"{var} environment variable is not set or empty")
        return cls(url=url, **overrides)  # type: ignore[arg-type]
