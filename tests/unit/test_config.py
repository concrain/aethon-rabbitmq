"""Tests for ConnectionConfig — URL construction, from_env, immutability."""

from __future__ import annotations

import pytest

from aethon.rabbitmq.config import ConnectionConfig


class TestConnectionConfig:
    """ConnectionConfig dataclass tests."""

    def test_url_only(self) -> None:
        cfg = ConnectionConfig(url="amqp://guest:guest@localhost:5672/")
        assert cfg.url == "amqp://guest:guest@localhost:5672/"
        assert cfg.heartbeat == 60
        assert cfg.connection_timeout == 5.0

    def test_custom_heartbeat_and_timeout(self) -> None:
        cfg = ConnectionConfig(
            url="amqp://localhost/", heartbeat=30, connection_timeout=10.0
        )
        assert cfg.heartbeat == 30
        assert cfg.connection_timeout == 10.0

    def test_zero_heartbeat_disables(self) -> None:
        cfg = ConnectionConfig(url="amqp://localhost/", heartbeat=0)
        assert cfg.heartbeat == 0

    def test_frozen_immutability(self) -> None:
        cfg = ConnectionConfig(url="amqp://localhost/")
        with pytest.raises(AttributeError):
            cfg.url = "amqp://other/"  # type: ignore[misc]

    def test_frozen_heartbeat(self) -> None:
        cfg = ConnectionConfig(url="amqp://localhost/")
        with pytest.raises(AttributeError):
            cfg.heartbeat = 999  # type: ignore[misc]


class TestFromEnv:
    """ConnectionConfig.from_env() tests."""

    def test_from_env_reads_variable(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RABBITMQ_URL", "amqp://prod:5672/")
        cfg = ConnectionConfig.from_env()
        assert cfg.url == "amqp://prod:5672/"

    def test_from_env_custom_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("CUSTOM_RMQ", "amqp://custom:5672/")
        cfg = ConnectionConfig.from_env("CUSTOM_RMQ")
        assert cfg.url == "amqp://custom:5672/"

    def test_from_env_with_overrides(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RABBITMQ_URL", "amqp://localhost/")
        cfg = ConnectionConfig.from_env(heartbeat=30, connection_timeout=2.0)
        assert cfg.heartbeat == 30
        assert cfg.connection_timeout == 2.0

    def test_from_env_missing_raises(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("RABBITMQ_URL", raising=False)
        with pytest.raises(ValueError, match="RABBITMQ_URL.*not set"):
            ConnectionConfig.from_env()

    def test_from_env_empty_raises(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RABBITMQ_URL", "")
        with pytest.raises(ValueError, match="RABBITMQ_URL.*not set"):
            ConnectionConfig.from_env()

    def test_from_env_custom_var_missing(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("MY_VAR", raising=False)
        with pytest.raises(ValueError, match="MY_VAR.*not set"):
            ConnectionConfig.from_env("MY_VAR")
