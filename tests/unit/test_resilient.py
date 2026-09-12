"""Tests for ResilientConnection — sync reconnection wrapper."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pika
import pika.exceptions
import pytest

from aethon.rabbitmq.config import ConnectionConfig
from aethon.rabbitmq.resilient import ResilientConnection

CONFIG = ConnectionConfig(url="amqp://guest:guest@localhost/")


class TestResilientConnectionBasic:
    """Basic connection lifecycle tests."""

    @patch("pika.BlockingConnection")
    def test_connection_property_connects(
        self, mock_bc: MagicMock
    ) -> None:
        mock_conn = MagicMock()
        mock_conn.is_open = True
        mock_bc.return_value = mock_conn

        resilient = ResilientConnection(CONFIG)
        result = resilient.connection

        assert result is mock_conn
        mock_bc.assert_called_once()

    @patch("pika.BlockingConnection")
    def test_connection_reuses_open(self, mock_bc: MagicMock) -> None:
        mock_conn = MagicMock()
        mock_conn.is_open = True
        mock_bc.return_value = mock_conn

        resilient = ResilientConnection(CONFIG)
        _ = resilient.connection
        _ = resilient.connection

        mock_bc.assert_called_once()

    @patch("pika.BlockingConnection")
    def test_context_manager(self, mock_bc: MagicMock) -> None:
        mock_conn = MagicMock()
        mock_conn.is_open = True
        mock_bc.return_value = mock_conn

        with ResilientConnection(CONFIG) as resilient:
            _ = resilient.connection

        mock_conn.close.assert_called_once()

    @patch("pika.BlockingConnection")
    def test_close_sets_none(self, mock_bc: MagicMock) -> None:
        mock_conn = MagicMock()
        mock_conn.is_open = True
        mock_bc.return_value = mock_conn

        resilient = ResilientConnection(CONFIG)
        _ = resilient.connection
        resilient.close()

        assert resilient._connection is None


class TestReconnection:
    """Reconnection with backoff tests."""

    @patch("time.sleep")
    @patch("pika.BlockingConnection")
    def test_reconnects_after_transient_failure(
        self, mock_bc: MagicMock, mock_sleep: MagicMock
    ) -> None:
        mock_conn = MagicMock()
        mock_conn.is_open = True
        mock_bc.side_effect = [
            pika.exceptions.StreamLostError("lost"),
            mock_conn,
        ]

        cfg = ConnectionConfig(url=CONFIG.url, max_retries=3, base_delay=0.1)
        resilient = ResilientConnection(cfg)
        result = resilient.connection

        assert result is mock_conn
        assert mock_bc.call_count == 2
        mock_sleep.assert_called_once()

    @patch("pika.BlockingConnection")
    def test_on_reconnect_fires_on_stale_connection(
        self, mock_bc: MagicMock
    ) -> None:
        first_conn = MagicMock()
        first_conn.is_open = True
        second_conn = MagicMock()
        second_conn.is_open = True
        mock_bc.side_effect = [first_conn, second_conn]

        callback = MagicMock()
        resilient = ResilientConnection(CONFIG, on_reconnect=callback)

        # First access — initial connect, no on_reconnect
        _ = resilient.connection
        callback.assert_not_called()

        # Simulate connection death
        first_conn.is_open = False

        # Second access — reconnect, on_reconnect fires
        result = resilient.connection
        assert result is second_conn
        callback.assert_called_once_with(second_conn)

    @patch("time.sleep")
    @patch("pika.BlockingConnection")
    def test_exponential_backoff(
        self, mock_bc: MagicMock, mock_sleep: MagicMock
    ) -> None:
        mock_conn = MagicMock()
        mock_conn.is_open = True
        mock_bc.side_effect = [
            pika.exceptions.StreamLostError("1"),
            pika.exceptions.StreamLostError("2"),
            pika.exceptions.StreamLostError("3"),
            mock_conn,
        ]

        cfg = ConnectionConfig(
            url=CONFIG.url, max_retries=5, base_delay=1.0, max_delay=10.0
        )
        resilient = ResilientConnection(cfg)
        resilient.connection

        delays = [call.args[0] for call in mock_sleep.call_args_list]
        assert delays == [1.0, 2.0, 4.0]

    @patch("time.sleep")
    @patch("pika.BlockingConnection")
    def test_max_delay_cap(
        self, mock_bc: MagicMock, mock_sleep: MagicMock
    ) -> None:
        failures = [
            pika.exceptions.StreamLostError(str(i)) for i in range(5)
        ]
        mock_conn = MagicMock()
        mock_conn.is_open = True
        mock_bc.side_effect = [*failures, mock_conn]

        cfg = ConnectionConfig(
            url=CONFIG.url, max_retries=6, base_delay=1.0, max_delay=5.0
        )
        resilient = ResilientConnection(cfg)
        resilient.connection

        delays = [call.args[0] for call in mock_sleep.call_args_list]
        assert all(d <= 5.0 for d in delays)

    @patch("time.sleep")
    @patch("pika.BlockingConnection")
    def test_max_retries_exhausted_raises(
        self, mock_bc: MagicMock, mock_sleep: MagicMock
    ) -> None:
        mock_bc.side_effect = pika.exceptions.StreamLostError("fail")

        cfg = ConnectionConfig(url=CONFIG.url, max_retries=3, base_delay=0.1)
        resilient = ResilientConnection(cfg)

        with pytest.raises(ConnectionError, match="Failed to connect after 3"):
            resilient.connection

    @patch("time.sleep")
    @patch("pika.BlockingConnection")
    def test_on_give_up_fires_on_exhaustion(
        self, mock_bc: MagicMock, mock_sleep: MagicMock
    ) -> None:
        mock_bc.side_effect = pika.exceptions.StreamLostError("fail")

        give_up = MagicMock()
        cfg = ConnectionConfig(url=CONFIG.url, max_retries=2, base_delay=0.1)
        resilient = ResilientConnection(cfg, on_give_up=give_up)

        with pytest.raises(ConnectionError):
            resilient.connection

        give_up.assert_called_once()
        assert isinstance(
            give_up.call_args[0][0], pika.exceptions.StreamLostError
        )


class TestOSErrorRetry:
    """OS-level network errors retry with backoff (Phase 2 — L2)."""

    @patch("time.sleep")
    @patch("pika.BlockingConnection")
    def test_connection_refused_retries(
        self, mock_bc: MagicMock, mock_sleep: MagicMock
    ) -> None:
        mock_conn = MagicMock()
        mock_conn.is_open = True
        mock_bc.side_effect = [
            ConnectionRefusedError("Connection refused"),
            mock_conn,
        ]

        cfg = ConnectionConfig(url=CONFIG.url, max_retries=3, base_delay=0.1)
        resilient = ResilientConnection(cfg)
        result = resilient.connection

        assert result is mock_conn
        assert mock_bc.call_count == 2
        mock_sleep.assert_called_once()

    @patch("time.sleep")
    @patch("pika.BlockingConnection")
    def test_os_error_retries(
        self, mock_bc: MagicMock, mock_sleep: MagicMock
    ) -> None:
        mock_conn = MagicMock()
        mock_conn.is_open = True
        mock_bc.side_effect = [
            OSError("Network unreachable"),
            mock_conn,
        ]

        cfg = ConnectionConfig(url=CONFIG.url, max_retries=3, base_delay=0.1)
        resilient = ResilientConnection(cfg)
        result = resilient.connection

        assert result is mock_conn
        assert mock_bc.call_count == 2

    @patch("time.sleep")
    @patch("pika.BlockingConnection")
    def test_unknown_exception_fires_give_up_and_raises(
        self, mock_bc: MagicMock, mock_sleep: MagicMock
    ) -> None:
        mock_bc.side_effect = RuntimeError("something unexpected")

        give_up = MagicMock()
        resilient = ResilientConnection(CONFIG, on_give_up=give_up)

        with pytest.raises(RuntimeError, match="something unexpected"):
            resilient.connection

        give_up.assert_called_once()
        assert mock_bc.call_count == 1  # no retry


class TestOnReconnectFailure:
    """on_reconnect callback failure safety (Phase 3 — L3)."""

    @patch("pika.BlockingConnection")
    def test_on_reconnect_failure_closes_connection(
        self, mock_bc: MagicMock
    ) -> None:
        first_conn = MagicMock()
        first_conn.is_open = True
        second_conn = MagicMock()
        second_conn.is_open = True
        mock_bc.side_effect = [first_conn, second_conn]

        def bad_callback(conn: object) -> None:
            raise ValueError("channel setup failed")

        resilient = ResilientConnection(CONFIG, on_reconnect=bad_callback)

        # First access — initial connect
        _ = resilient.connection

        # Simulate connection death
        first_conn.is_open = False

        # Reconnect — on_reconnect fails
        with pytest.raises(ValueError, match="channel setup failed"):
            _ = resilient.connection

        # New connection should be closed, _connection reset to None
        second_conn.close.assert_called_once()
        assert resilient._connection is None

    @patch("pika.BlockingConnection")
    def test_on_reconnect_failure_allows_retry(
        self, mock_bc: MagicMock
    ) -> None:
        first_conn = MagicMock()
        first_conn.is_open = True
        second_conn = MagicMock()
        second_conn.is_open = True
        third_conn = MagicMock()
        third_conn.is_open = True
        mock_bc.side_effect = [first_conn, second_conn, third_conn]

        call_count = 0

        def flaky_callback(conn: object) -> None:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise ValueError("first attempt fails")

        resilient = ResilientConnection(CONFIG, on_reconnect=flaky_callback)
        _ = resilient.connection
        first_conn.is_open = False

        # First reconnect fails in on_reconnect
        with pytest.raises(ValueError):
            _ = resilient.connection

        # Second reconnect succeeds (on_reconnect works this time)
        result = resilient.connection
        assert result is third_conn


class TestTerminalExceptionRegression:
    """Regression guard: terminal exceptions must NEVER enter retry loop.

    R7-XXII: If someone widens the exception catch to base AMQPConnectionError,
    auth failures would retry forever. This test catches that regression by
    verifying all three properties: fast failure, no sleep, on_give_up fires.
    """

    @pytest.mark.timeout(10)
    @patch("time.sleep")
    @patch("pika.BlockingConnection")
    def test_auth_failure_no_retry_no_sleep_give_up_fires(
        self, mock_bc: MagicMock, mock_sleep: MagicMock
    ) -> None:
        mock_bc.side_effect = pika.exceptions.AuthenticationError(
            0, "bad credentials"
        )

        give_up = MagicMock()
        cfg = ConnectionConfig(url=CONFIG.url, max_retries=10)
        resilient = ResilientConnection(cfg, on_give_up=give_up)

        with pytest.raises(pika.exceptions.AuthenticationError):
            resilient.connection

        # All three regression properties:
        assert mock_bc.call_count == 1  # no retry — single attempt
        mock_sleep.assert_not_called()  # no backoff delay
        give_up.assert_called_once()    # on_give_up fired
        assert isinstance(
            give_up.call_args[0][0], pika.exceptions.AuthenticationError
        )


class TestTerminalExceptions:
    """Terminal exceptions must not trigger retry."""

    @patch("pika.BlockingConnection")
    def test_auth_error_raises_immediately(
        self, mock_bc: MagicMock
    ) -> None:
        mock_bc.side_effect = pika.exceptions.AuthenticationError(
            0, "bad creds"
        )

        cfg = ConnectionConfig(url=CONFIG.url, max_retries=5)
        resilient = ResilientConnection(cfg)

        with pytest.raises(pika.exceptions.AuthenticationError):
            resilient.connection

        assert mock_bc.call_count == 1

    @patch("pika.BlockingConnection")
    def test_on_give_up_fires_on_terminal(
        self, mock_bc: MagicMock
    ) -> None:
        mock_bc.side_effect = pika.exceptions.AuthenticationError(0, "bad")

        give_up = MagicMock()
        cfg = ConnectionConfig(url=CONFIG.url, max_retries=5)
        resilient = ResilientConnection(cfg, on_give_up=give_up)

        with pytest.raises(pika.exceptions.AuthenticationError):
            resilient.connection

        give_up.assert_called_once()

    @patch("pika.BlockingConnection")
    def test_incompatible_protocol_is_terminal(
        self, mock_bc: MagicMock
    ) -> None:
        mock_bc.side_effect = pika.exceptions.IncompatibleProtocolError(
            0, 0, 0, 0
        )

        cfg = ConnectionConfig(url=CONFIG.url, max_retries=5)
        resilient = ResilientConnection(cfg)

        with pytest.raises(pika.exceptions.IncompatibleProtocolError):
            resilient.connection

        assert mock_bc.call_count == 1

    @patch("pika.BlockingConnection")
    def test_probable_access_denied_is_terminal(
        self, mock_bc: MagicMock
    ) -> None:
        mock_bc.side_effect = pika.exceptions.ProbableAccessDeniedError(
            0, "denied"
        )

        cfg = ConnectionConfig(url=CONFIG.url, max_retries=5)
        resilient = ResilientConnection(cfg)

        with pytest.raises(pika.exceptions.ProbableAccessDeniedError):
            resilient.connection

        assert mock_bc.call_count == 1


class TestReconnectableExceptionsPublic:
    """Public reconnectable_exceptions() includes OSError (line 46)."""

    def test_reconnectable_includes_pika_and_os_error(self) -> None:
        from aethon.rabbitmq.resilient import reconnectable_exceptions

        result = reconnectable_exceptions()
        # Must include OSError alongside pika reconnectable exceptions
        assert OSError in result
        # Must include at least one pika exception
        assert pika.exceptions.StreamLostError in result
        assert pika.exceptions.ConnectionClosedByBroker in result
        assert pika.exceptions.AMQPHeartbeatTimeout in result
        assert pika.exceptions.ConnectionBlockedTimeout in result
        # Sanity: tuple with at least 5 members (4 pika + OSError)
        assert len(result) >= 5


class TestOnReconnectDoubleFault:
    """on_reconnect double-fault where close() also raises (lines 110-111)."""

    @patch("pika.BlockingConnection")
    def test_on_reconnect_failure_close_also_raises(
        self, mock_bc: MagicMock
    ) -> None:
        """When on_reconnect fails AND connection.close() also raises,
        the original on_reconnect exception still propagates and
        _connection is set to None."""
        first_conn = MagicMock()
        first_conn.is_open = True
        second_conn = MagicMock()
        second_conn.is_open = True
        # Closing the second connection also fails
        second_conn.close.side_effect = OSError("close failed too")
        mock_bc.side_effect = [first_conn, second_conn]

        def bad_callback(conn: object) -> None:
            raise ValueError("channel setup failed")

        resilient = ResilientConnection(CONFIG, on_reconnect=bad_callback)

        # First access — initial connect
        _ = resilient.connection

        # Simulate connection death
        first_conn.is_open = False

        # Reconnect — on_reconnect fails, close also fails
        with pytest.raises(ValueError, match="channel setup failed"):
            _ = resilient.connection

        # close() was attempted (even though it raised)
        second_conn.close.assert_called_once()
        # _connection reset to None despite close failure
        assert resilient._connection is None


class TestCloseExceptionSuppressed:
    """close() when connection.close() raises (lines 181-182)."""

    @patch("pika.BlockingConnection")
    def test_close_suppresses_exception(self, mock_bc: MagicMock) -> None:
        """close() swallows exceptions from connection.close() and sets
        _connection to None."""
        mock_conn = MagicMock()
        mock_conn.is_open = True
        mock_conn.close.side_effect = OSError("close failed")
        mock_bc.return_value = mock_conn

        resilient = ResilientConnection(CONFIG)
        _ = resilient.connection

        # close() should not raise even though connection.close() fails
        resilient.close()

        # _connection is set to None
        assert resilient._connection is None
        mock_conn.close.assert_called_once()


class TestExtractCauseFallback:
    """_extract_cause returns None when cause has no last_attempt."""

    def test_returns_none_when_no_cause(self) -> None:
        from aethon_resilience import AllAttemptsFailedError
        from aethon.rabbitmq.resilient import _extract_cause

        exc = AllAttemptsFailedError("test")
        assert _extract_cause(exc) is None
