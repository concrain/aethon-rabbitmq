"""ConnectionConfig — URL-first RabbitMQ connection configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class ConnectionConfig:
    """RabbitMQ connection configuration. URL-first — matches RABBITMQ_URL env var.

    All tunables are env-configurable via from_env() per §29.

    Attributes:
        url: AMQP URI, e.g. "amqp://user:pass@host:5672/vhost".
        heartbeat: Heartbeat interval in seconds. 0 disables.
        connection_timeout: TCP socket timeout in seconds.
        max_retries: Max reconnection attempts (sync ResilientConnection).
        base_delay: Initial backoff delay in seconds.
        max_delay: Maximum backoff delay cap in seconds.
        connect_timeout: Startup timeout for async connect_robust().
    """

    url: str
    heartbeat: int = 60
    connection_timeout: float = 5.0
    max_retries: int = 10
    base_delay: float = 1.0
    max_delay: float = 60.0
    connect_timeout: float = 30.0

    @classmethod
    def from_env(
        cls, var: str = "RABBITMQ_URL", **overrides: object
    ) -> ConnectionConfig:
        """Create config from environment variable.

        Reads all tunables from env with sensible defaults per §29.
        Raises ValueError if the URL variable is unset or empty.

        Intentional divergence from redis_from_url() which returns None:
        Redis is optional for some services; RabbitMQ is required for any
        service that imports this package. Raising is the correct behavior.
        """
        url = os.environ.get(var)
        if not url:
            raise ValueError(f"{var} environment variable is not set or empty")
        defaults: dict[str, object] = {
            "heartbeat": int(os.environ.get("RABBITMQ_HEARTBEAT", "60")),
            "connection_timeout": float(
                os.environ.get("RABBITMQ_CONNECT_TIMEOUT", "5.0")
            ),
            "max_retries": int(
                os.environ.get("RABBITMQ_MAX_RETRIES", "10")
            ),
            "base_delay": float(
                os.environ.get("RABBITMQ_RETRY_BASE_DELAY", "1.0")
            ),
            "max_delay": float(
                os.environ.get("RABBITMQ_RETRY_MAX_DELAY", "60.0")
            ),
            "connect_timeout": float(
                os.environ.get("RABBITMQ_ASYNC_CONNECT_TIMEOUT", "30.0")
            ),
        }
        defaults.update(overrides)
        return cls(url=url, **defaults)  # type: ignore[arg-type]
