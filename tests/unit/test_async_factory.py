"""Tests for async channel factory."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from aethon.rabbitmq.async_factory import create_async_channel


class TestCreateAsyncChannel:
    """create_async_channel() tests."""

    async def test_creates_channel_with_default_prefetch(self) -> None:
        import aio_pika

        mock_ch = AsyncMock()
        mock_conn = AsyncMock(spec=aio_pika.RobustConnection)
        mock_conn.channel = AsyncMock(return_value=mock_ch)

        result = await create_async_channel(mock_conn)

        mock_conn.channel.assert_awaited_once()
        mock_ch.set_qos.assert_awaited_once_with(prefetch_count=1)
        assert result is mock_ch

    async def test_creates_channel_with_custom_prefetch(self) -> None:
        import aio_pika

        mock_ch = AsyncMock()
        mock_conn = AsyncMock(spec=aio_pika.RobustConnection)
        mock_conn.channel = AsyncMock(return_value=mock_ch)

        result = await create_async_channel(mock_conn, prefetch=5)

        mock_ch.set_qos.assert_awaited_once_with(prefetch_count=5)
        assert result is mock_ch

    async def test_rejects_non_robust_connection(self) -> None:
        mock_conn = MagicMock()
        # Patch isinstance check — mock is not RobustConnection
        with pytest.raises(TypeError, match="requires aio_pika.RobustConnection"):
            await create_async_channel(mock_conn)

    async def test_creates_channel_with_zero_prefetch(self) -> None:
        """prefetch=0 means unlimited — valid aio-pika config."""
        import aio_pika

        mock_ch = AsyncMock()
        mock_conn = AsyncMock(spec=aio_pika.RobustConnection)
        mock_conn.channel = AsyncMock(return_value=mock_ch)

        await create_async_channel(mock_conn, prefetch=0)

        mock_ch.set_qos.assert_awaited_once_with(prefetch_count=0)
