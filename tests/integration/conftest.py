"""Shared fixtures for integration tests."""

from __future__ import annotations

import uuid

import pytest

from aethon.rabbitmq.config import ConnectionConfig

TEST_URL = "amqp://guest:guest@localhost:5673/"


@pytest.fixture
def config() -> ConnectionConfig:
    """Test ConnectionConfig pointing at the test broker."""
    return ConnectionConfig(url=TEST_URL, heartbeat=5, connection_timeout=5.0)


@pytest.fixture
def queue_name() -> str:
    """Unique queue name per test to avoid cross-test interference."""
    return f"test-{uuid.uuid4().hex[:12]}"
