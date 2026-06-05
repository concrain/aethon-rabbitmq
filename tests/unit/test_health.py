"""Tests for health check module."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

from aethon.rabbitmq.health import HealthResult, async_healthcheck, healthcheck


class TestHealthResult:
    """HealthResult dataclass tests."""

    def test_healthy_result(self) -> None:
        r = HealthResult(healthy=True, latency_ms=1.5, details="ok")
        assert r.healthy is True
        assert r.latency_ms == 1.5
        assert r.details == "ok"

    def test_unhealthy_result(self) -> None:
        r = HealthResult(healthy=False, latency_ms=0.0, details="down")
        assert r.healthy is False
        assert r.latency_ms == 0.0

    def test_frozen(self) -> None:
        r = HealthResult(healthy=True, latency_ms=1.0, details="ok")
        try:
            r.healthy = False  # type: ignore[misc]
            assert False, "Should have raised"
        except AttributeError:
            pass


class TestSyncHealthcheck:
    """healthcheck() sync tests."""

    def test_healthy_connection(self) -> None:
        mock_conn = MagicMock()
        mock_ch = MagicMock()
        mock_conn.channel.return_value = mock_ch

        result = healthcheck(mock_conn)

        assert result.healthy is True
        assert result.latency_ms > 0
        assert result.details == "ok"
        mock_conn.channel.assert_called_once()
        mock_ch.close.assert_called_once()

    def test_unhealthy_connection(self) -> None:
        mock_conn = MagicMock()
        mock_conn.channel.side_effect = RuntimeError("connection closed")

        result = healthcheck(mock_conn)

        assert result.healthy is False
        assert result.latency_ms == 0.0
        assert "connection closed" in result.details

    def test_channel_close_fails(self) -> None:
        mock_conn = MagicMock()
        mock_ch = MagicMock()
        mock_ch.close.side_effect = RuntimeError("close failed")
        mock_conn.channel.return_value = mock_ch

        result = healthcheck(mock_conn)

        assert result.healthy is False
        assert "close failed" in result.details


class TestAsyncHealthcheck:
    """async_healthcheck() tests."""

    async def test_healthy_connection(self) -> None:
        mock_ch = AsyncMock()
        mock_conn = AsyncMock()
        mock_conn.channel = AsyncMock(return_value=mock_ch)

        result = await async_healthcheck(mock_conn)

        assert result.healthy is True
        assert result.latency_ms > 0
        assert result.details == "ok"
        mock_conn.channel.assert_awaited_once()
        mock_ch.close.assert_awaited_once()

    async def test_unhealthy_connection(self) -> None:
        mock_conn = AsyncMock()
        mock_conn.channel = AsyncMock(
            side_effect=RuntimeError("not connected")
        )

        result = await async_healthcheck(mock_conn)

        assert result.healthy is False
        assert result.latency_ms == 0.0
        assert "not connected" in result.details

    async def test_channel_close_fails(self) -> None:
        mock_ch = AsyncMock()
        mock_ch.close = AsyncMock(side_effect=RuntimeError("close fail"))
        mock_conn = AsyncMock()
        mock_conn.channel = AsyncMock(return_value=mock_ch)

        result = await async_healthcheck(mock_conn)

        assert result.healthy is False
        assert "close fail" in result.details
