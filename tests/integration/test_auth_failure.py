"""Integration test — AuthenticationError is terminal, no retry."""

from __future__ import annotations

import threading

import pika.exceptions
import pytest

from aethon.rabbitmq.config import ConnectionConfig
from aethon.rabbitmq.resilient import ResilientConnection

BAD_CONFIG = ConnectionConfig(
    url="amqp://wrong:wrong@localhost:5673/", connection_timeout=5.0
)


@pytest.mark.timeout(10)
class TestAuthFailure:
    """Terminal exceptions must fail fast, not retry."""

    def test_auth_failure_does_not_reconnect(self) -> None:
        give_up_called = threading.Event()

        conn = ResilientConnection(
            BAD_CONFIG,
            max_retries=3,
            on_give_up=lambda exc: give_up_called.set(),
        )

        with pytest.raises(pika.exceptions.ProbableAuthenticationError):
            _ = conn.connection

        assert give_up_called.is_set()
