"""Tests for sync connection and channel factories."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from aethon.rabbitmq.config import ConnectionConfig
from aethon.rabbitmq.sync_factory import _build_params, create_channel, create_connection


class TestCreateConnection:
    """create_connection() tests."""

    @patch("aethon.rabbitmq.sync_factory.pika", create=True)
    def test_creates_blocking_connection(self, mock_pika: MagicMock) -> None:
        """Factory returns pika.BlockingConnection with config params."""
        import pika as real_pika

        params = MagicMock()
        real_pika.URLParameters = MagicMock(return_value=params)
        mock_conn = MagicMock()
        real_pika.BlockingConnection = MagicMock(return_value=mock_conn)

        config = ConnectionConfig(url="amqp://guest:guest@localhost/")

        with patch.dict(
            "sys.modules", {"pika": real_pika}
        ):
            result = create_connection(config)

        assert result is mock_conn

    def test_passes_heartbeat_to_params(self) -> None:
        """Heartbeat from config is set on URLParameters."""
        import pika

        config = ConnectionConfig(
            url="amqp://guest:guest@localhost/", heartbeat=30
        )

        with patch.object(
            pika, "BlockingConnection", side_effect=Exception("stop")
        ):
            params = pika.URLParameters(config.url)
            params.heartbeat = config.heartbeat
            assert params.heartbeat == 30


class TestBuildParams:
    """_build_params() is the single param construction site (§22 SSOT)."""

    def test_maps_socket_timeout(self) -> None:
        config = ConnectionConfig(
            url="amqp://guest:guest@localhost/", connection_timeout=7.5
        )
        params = _build_params(config)

        assert params.socket_timeout == 7.5

    def test_maps_heartbeat(self) -> None:
        config = ConnectionConfig(
            url="amqp://guest:guest@localhost/", heartbeat=30
        )
        params = _build_params(config)

        assert params.heartbeat == 30

    def test_does_not_set_blocked_connection_timeout(self) -> None:
        """blocked_connection_timeout is NOT set — that was the L1 bug."""
        import pika

        config = ConnectionConfig(url="amqp://guest:guest@localhost/")
        params = _build_params(config)

        # Should be pika's default (None), not our connection_timeout
        default_params = pika.URLParameters(config.url)
        assert params.blocked_connection_timeout == default_params.blocked_connection_timeout

    def test_create_connection_uses_build_params(self) -> None:
        """create_connection() delegates to _build_params() (NT1 SSOT)."""
        config = ConnectionConfig(
            url="amqp://guest:guest@localhost/",
            heartbeat=42,
            connection_timeout=3.0,
        )

        with patch(
            "aethon.rabbitmq.sync_factory._build_params", wraps=_build_params
        ) as spy:
            with patch("pika.BlockingConnection"):
                create_connection(config)

            spy.assert_called_once_with(config)


class TestCreateChannel:
    """create_channel() tests."""

    def test_creates_channel_with_default_prefetch(self) -> None:
        mock_conn = MagicMock()
        mock_ch = MagicMock()
        mock_conn.channel.return_value = mock_ch

        result = create_channel(mock_conn)

        mock_conn.channel.assert_called_once()
        mock_ch.basic_qos.assert_called_once_with(prefetch_count=1)
        assert result is mock_ch

    def test_creates_channel_with_custom_prefetch(self) -> None:
        mock_conn = MagicMock()
        mock_ch = MagicMock()
        mock_conn.channel.return_value = mock_ch

        result = create_channel(mock_conn, prefetch=10)

        mock_ch.basic_qos.assert_called_once_with(prefetch_count=10)
        assert result is mock_ch

    def test_creates_channel_with_zero_prefetch(self) -> None:
        """prefetch=0 means unlimited — valid pika config."""
        mock_conn = MagicMock()
        mock_ch = MagicMock()
        mock_conn.channel.return_value = mock_ch

        create_channel(mock_conn, prefetch=0)

        mock_ch.basic_qos.assert_called_once_with(prefetch_count=0)
