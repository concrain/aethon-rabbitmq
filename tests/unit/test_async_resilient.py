"""Tests for AsyncResilientConnection — async reconnection wrapper."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from aethon.rabbitmq.async_resilient import AsyncResilientConnection
from aethon.rabbitmq.config import ConnectionConfig

CONFIG = ConnectionConfig(url="amqp://guest:guest@localhost/")


class TestAsyncResilientBasic:
    """Basic async connection lifecycle tests."""

    async def test_not_connected_raises(self) -> None:
        resilient = AsyncResilientConnection(CONFIG)

        with pytest.raises(RuntimeError, match="Not connected"):
            _ = resilient.connection

    @patch("aio_pika.connect_robust")
    async def test_connect_sets_connection(
        self, mock_connect: AsyncMock
    ) -> None:
        mock_conn = AsyncMock()
        mock_conn.reconnect_callbacks = MagicMock()
        mock_conn.reconnect_callbacks.add = MagicMock()
        mock_connect.return_value = mock_conn

        resilient = AsyncResilientConnection(CONFIG)
        await resilient.connect()

        assert resilient.connection is mock_conn

    @patch("aio_pika.connect_robust")
    async def test_async_context_manager(
        self, mock_connect: AsyncMock
    ) -> None:
        mock_conn = AsyncMock()
        mock_conn.reconnect_callbacks = MagicMock()
        mock_conn.reconnect_callbacks.add = MagicMock()
        mock_connect.return_value = mock_conn

        async with AsyncResilientConnection(CONFIG) as resilient:
            assert resilient.connection is mock_conn

        mock_conn.close.assert_awaited_once()

    @patch("aio_pika.connect_robust")
    async def test_close_sets_none(self, mock_connect: AsyncMock) -> None:
        mock_conn = AsyncMock()
        mock_conn.reconnect_callbacks = MagicMock()
        mock_conn.reconnect_callbacks.add = MagicMock()
        mock_connect.return_value = mock_conn

        resilient = AsyncResilientConnection(CONFIG)
        await resilient.connect()
        await resilient.close()

        assert resilient._connection is None


class TestDoubleConnect:
    """connect() idempotency guard (Phase 3 — L4)."""

    @patch("aio_pika.connect_robust")
    async def test_double_connect_raises(
        self, mock_connect: AsyncMock
    ) -> None:
        mock_conn = AsyncMock()
        mock_conn.reconnect_callbacks = MagicMock()
        mock_conn.reconnect_callbacks.add = MagicMock()
        mock_connect.return_value = mock_conn

        resilient = AsyncResilientConnection(CONFIG)
        await resilient.connect()

        with pytest.raises(RuntimeError, match="Already connected"):
            await resilient.connect()


class TestAsyncTimeout:
    """Startup timeout tests."""

    async def test_timeout_raises(self) -> None:
        async def slow_connect(*args: object, **kwargs: object) -> None:
            await asyncio.sleep(100)

        cfg = ConnectionConfig(url=CONFIG.url, connect_timeout=0.1)
        with patch("aio_pika.connect_robust", side_effect=slow_connect):
            resilient = AsyncResilientConnection(cfg)

            with pytest.raises(asyncio.TimeoutError):
                await resilient.connect()

    async def test_on_give_up_fires_on_timeout(self) -> None:
        async def slow_connect(*args: object, **kwargs: object) -> None:
            await asyncio.sleep(100)

        give_up = MagicMock()

        cfg = ConnectionConfig(url=CONFIG.url, connect_timeout=0.1)
        with patch("aio_pika.connect_robust", side_effect=slow_connect):
            resilient = AsyncResilientConnection(cfg, on_give_up=give_up)

            with pytest.raises(asyncio.TimeoutError):
                await resilient.connect()

        give_up.assert_called_once()
        assert isinstance(give_up.call_args[0][0], asyncio.TimeoutError)


class TestAsyncReconnectCallback:
    """on_reconnect callback registration."""

    @patch("aio_pika.connect_robust")
    async def test_reconnect_callback_registered(
        self, mock_connect: AsyncMock
    ) -> None:
        mock_conn = AsyncMock()
        mock_conn.reconnect_callbacks = MagicMock()
        mock_conn.reconnect_callbacks.add = MagicMock()
        mock_connect.return_value = mock_conn

        callback = MagicMock()
        resilient = AsyncResilientConnection(
            CONFIG, on_reconnect=callback
        )
        await resilient.connect()

        mock_conn.reconnect_callbacks.add.assert_called_once()

    @patch("aio_pika.connect_robust")
    async def test_no_callback_no_registration(
        self, mock_connect: AsyncMock
    ) -> None:
        mock_conn = AsyncMock()
        mock_conn.reconnect_callbacks = MagicMock()
        mock_conn.reconnect_callbacks.add = MagicMock()
        mock_connect.return_value = mock_conn

        resilient = AsyncResilientConnection(CONFIG)
        await resilient.connect()

        mock_conn.reconnect_callbacks.add.assert_not_called()

    def test_handle_reconnect_calls_user_callback(self) -> None:
        callback = MagicMock()
        resilient = AsyncResilientConnection(
            CONFIG, on_reconnect=callback
        )
        resilient._handle_reconnect(MagicMock())

        callback.assert_called_once_with()

    async def test_handle_reconnect_schedules_async_callable(self) -> None:
        """When on_reconnect is an async callable, _handle_reconnect schedules
        the returned coroutine via asyncio.ensure_future (line 98)."""
        marker: list[str] = []

        async def async_callback() -> None:
            marker.append("called")

        resilient = AsyncResilientConnection(
            CONFIG, on_reconnect=async_callback  # type: ignore[arg-type]
        )
        resilient._handle_reconnect(MagicMock())

        # Let the scheduled task run
        await asyncio.sleep(0)

        assert marker == ["called"]


class TestAsyncCloseExceptionSuppressed:
    """close() when connection.close() raises (lines 105-106)."""

    @patch("aio_pika.connect_robust")
    async def test_close_suppresses_exception(
        self, mock_connect: AsyncMock
    ) -> None:
        """close() swallows exceptions from connection.close() and sets
        _connection to None."""
        mock_conn = AsyncMock()
        mock_conn.reconnect_callbacks = MagicMock()
        mock_conn.reconnect_callbacks.add = MagicMock()
        mock_conn.close = AsyncMock(side_effect=OSError("close failed"))
        mock_connect.return_value = mock_conn

        resilient = AsyncResilientConnection(CONFIG)
        await resilient.connect()

        # close() should not raise even though connection.close() fails
        await resilient.close()

        # _connection is set to None
        assert resilient._connection is None
        mock_conn.close.assert_awaited_once()
