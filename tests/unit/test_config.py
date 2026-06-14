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


class TestFromEnvTunables:
    """from_env() resilience tunable env var coverage (Story 1.1).

    Verifies: all 6 env vars are read, env vars beat defaults, kwargs beat env vars.
    """

    def test_heartbeat_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RABBITMQ_URL", "amqp://localhost/")
        monkeypatch.setenv("RABBITMQ_HEARTBEAT", "120")
        cfg = ConnectionConfig.from_env()
        assert cfg.heartbeat == 120

    def test_connect_timeout_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RABBITMQ_URL", "amqp://localhost/")
        monkeypatch.setenv("RABBITMQ_CONNECT_TIMEOUT", "15.5")
        cfg = ConnectionConfig.from_env()
        assert cfg.connection_timeout == 15.5

    def test_max_retries_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RABBITMQ_URL", "amqp://localhost/")
        monkeypatch.setenv("RABBITMQ_MAX_RETRIES", "25")
        cfg = ConnectionConfig.from_env()
        assert cfg.max_retries == 25

    def test_retry_base_delay_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RABBITMQ_URL", "amqp://localhost/")
        monkeypatch.setenv("RABBITMQ_RETRY_BASE_DELAY", "2.5")
        cfg = ConnectionConfig.from_env()
        assert cfg.base_delay == 2.5

    def test_retry_max_delay_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RABBITMQ_URL", "amqp://localhost/")
        monkeypatch.setenv("RABBITMQ_RETRY_MAX_DELAY", "120.0")
        cfg = ConnectionConfig.from_env()
        assert cfg.max_delay == 120.0

    def test_async_connect_timeout_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RABBITMQ_URL", "amqp://localhost/")
        monkeypatch.setenv("RABBITMQ_ASYNC_CONNECT_TIMEOUT", "45.0")
        cfg = ConnectionConfig.from_env()
        assert cfg.connect_timeout == 45.0

    def test_all_env_vars_together(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """All 6 tunables set via env vars simultaneously."""
        monkeypatch.setenv("RABBITMQ_URL", "amqp://localhost/")
        monkeypatch.setenv("RABBITMQ_HEARTBEAT", "30")
        monkeypatch.setenv("RABBITMQ_CONNECT_TIMEOUT", "10.0")
        monkeypatch.setenv("RABBITMQ_MAX_RETRIES", "5")
        monkeypatch.setenv("RABBITMQ_RETRY_BASE_DELAY", "0.5")
        monkeypatch.setenv("RABBITMQ_RETRY_MAX_DELAY", "30.0")
        monkeypatch.setenv("RABBITMQ_ASYNC_CONNECT_TIMEOUT", "15.0")
        cfg = ConnectionConfig.from_env()
        assert cfg.heartbeat == 30
        assert cfg.connection_timeout == 10.0
        assert cfg.max_retries == 5
        assert cfg.base_delay == 0.5
        assert cfg.max_delay == 30.0
        assert cfg.connect_timeout == 15.0

    def test_kwargs_override_env_vars(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """kwargs beat env vars — overrides take precedence."""
        monkeypatch.setenv("RABBITMQ_URL", "amqp://localhost/")
        monkeypatch.setenv("RABBITMQ_HEARTBEAT", "120")
        monkeypatch.setenv("RABBITMQ_MAX_RETRIES", "25")
        cfg = ConnectionConfig.from_env(heartbeat=10, max_retries=3)
        # kwargs win over env vars
        assert cfg.heartbeat == 10
        assert cfg.max_retries == 3

    def test_env_vars_beat_defaults(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Env vars beat dataclass defaults."""
        monkeypatch.setenv("RABBITMQ_URL", "amqp://localhost/")
        monkeypatch.setenv("RABBITMQ_HEARTBEAT", "999")
        cfg = ConnectionConfig.from_env()
        # Default heartbeat is 60; env var should override
        assert cfg.heartbeat == 999
        assert cfg.heartbeat != 60
