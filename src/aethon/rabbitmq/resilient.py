"""ResilientConnection — sync pika wrapper with reconnection.

Requires the [sync] extra.
Lazy import — pika is imported at call time, not module load.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    import pika

from aethon_resilience import AllAttemptsFailedError, RetryPolicy, retry_sync

from aethon.rabbitmq.config import ConnectionConfig

logger = logging.getLogger(__name__)


def _reconnectable_exceptions() -> tuple[type[Exception], ...]:
    """Pika exceptions that warrant reconnection with backoff."""
    import pika.exceptions

    return (
        pika.exceptions.ConnectionClosedByBroker,
        pika.exceptions.StreamLostError,
        pika.exceptions.AMQPHeartbeatTimeout,
        pika.exceptions.ConnectionBlockedTimeout,
    )


def reconnectable_exceptions() -> tuple[type[Exception], ...]:
    """All exceptions callers should catch for TOCTOU retry.

    Includes pika reconnectable exceptions + OS-level network errors.
    Use in caller code instead of importing raw pika exceptions:

        from aethon.rabbitmq import RECONNECTABLE_EXCEPTIONS
        try:
            ch.basic_publish(...)
        except RECONNECTABLE_EXCEPTIONS:
            ch = create_channel(conn.connection, prefetch=1)
            ch.basic_publish(...)
    """
    return (*_reconnectable_exceptions(), OSError)


def _terminal_exceptions() -> tuple[type[Exception], ...]:
    """Pika exceptions that are terminal — no reconnection."""
    import pika.exceptions

    return (
        pika.exceptions.AuthenticationError,
        pika.exceptions.ProbableAuthenticationError,
        pika.exceptions.ProbableAccessDeniedError,
        pika.exceptions.IncompatibleProtocolError,
        pika.exceptions.ConnectionClosedByClient,
    )


class _TerminalEscape(Exception):
    """Wrapper to carry terminal/unknown exceptions through retry_sync.

    retry_sync only retries exceptions matching retryable_exceptions.
    Non-matching exceptions still get wrapped in AllAttemptsFailedError
    (tenacity's reraise=False). This wrapper lets us identify them on
    the other side and re-raise the original.
    """

    def __init__(self, original: Exception) -> None:
        self.original = original
        super().__init__(str(original))


def _extract_cause(exc: AllAttemptsFailedError) -> Exception | None:
    """Extract the real last exception from the retry error chain.

    AllAttemptsFailedError wraps tenacity.RetryError which holds the
    last Future via .last_attempt.
    """
    cause = exc.__cause__  # tenacity.RetryError
    if cause is not None and hasattr(cause, "last_attempt"):
        return cause.last_attempt.exception()  # type: ignore[union-attr]
    return None


class ResilientConnection:
    """Reconnecting pika wrapper with exponential backoff.

    Channels die when the connection reconnects. Re-create them in the
    on_reconnect callback, which receives the new raw connection.

    NOT thread-safe. pika.BlockingConnection is not thread-safe.
    One ResilientConnection per thread.
    """

    def __init__(
        self,
        config: ConnectionConfig,
        *,
        on_reconnect: Callable[[pika.BlockingConnection], None] | None = None,
        on_give_up: Callable[[Exception], None] | None = None,
    ) -> None:
        self._config = config
        self._max_retries = config.max_retries
        self._base_delay = config.base_delay
        self._max_delay = config.max_delay
        self._on_reconnect = on_reconnect
        self._on_give_up = on_give_up
        self._connection: pika.BlockingConnection | None = None

    @property
    def connection(self) -> pika.BlockingConnection:
        """Current connection. Reconnects if closed.

        WARNING: This property BLOCKS during reconnection. Each attempt
        bounded by config.connection_timeout. Worst case with defaults:
        10 retries * 5s timeout + backoff delays ~ 6 minutes.
        Raises ConnectionError after max_retries exhausted.
        """
        if self._connection is not None and self._connection.is_open:
            return self._connection

        is_reconnect = self._connection is not None
        self._connection = self._connect()

        if is_reconnect and self._on_reconnect is not None:
            try:
                self._on_reconnect(self._connection)
            except Exception:
                # on_reconnect failed — connection is open but channels
                # are not set up. Close it so next access retries cleanly.
                try:
                    self._connection.close()
                except Exception:  # deliberate-suppress: best-effort cleanup after on_reconnect failure
                    pass
                self._connection = None
                raise

        return self._connection

    def _connect(self) -> pika.BlockingConnection:
        """Connect with retry logic and exception classification.

        Uses retry_sync for the retry loop. Terminal and unknown exceptions
        are caught inside _attempt and wrapped in _TerminalEscape so they
        propagate through retry_sync without being retried.
        """
        import pika as _pika

        from aethon.rabbitmq.sync_factory import _build_params

        reconnectable = _reconnectable_exceptions()
        terminal = _terminal_exceptions()
        retryable = (*reconnectable, OSError)

        params = _build_params(self._config)

        def _attempt() -> _pika.BlockingConnection:
            try:
                return _pika.BlockingConnection(params)
            except terminal as exc:
                logger.error("Terminal connection error: %s", exc)
                if self._on_give_up:
                    self._on_give_up(exc)
                raise _TerminalEscape(exc) from exc
            except retryable:
                raise  # retry_sync will catch and retry these
            except Exception as exc:
                # Unknown exception — fire on_give_up and escape.
                logger.error("Unexpected connection error: %s", exc)
                if self._on_give_up:
                    self._on_give_up(exc)
                raise _TerminalEscape(exc) from exc

        policy = RetryPolicy(
            max_attempts=self._max_retries,
            wait_seconds=self._base_delay,
            wait_max_seconds=self._max_delay,
            retryable_exceptions=retryable,
        )

        try:
            result = retry_sync(_attempt, policy=policy)
            if result.attempts > 1:
                logger.info("Reconnected after %d attempts", result.attempts - 1)
            return result.value
        except _TerminalEscape as exc:
            # Terminal or unknown — on_give_up already fired in _attempt.
            # tenacity re-raises non-retryable exceptions directly.
            raise exc.original from exc
        except AllAttemptsFailedError as exc:
            # Genuine exhaustion of retryable attempts.
            last_exc = _extract_cause(exc)

            if self._on_give_up and last_exc:
                self._on_give_up(last_exc)

            msg = (
                f"Failed to connect after {self._max_retries} attempts. "
                f"Last error: {last_exc}"
            )
            raise ConnectionError(msg) from exc

    def close(self) -> None:
        """Close the connection if open."""
        if self._connection is not None and self._connection.is_open:
            try:
                self._connection.close()
            except Exception:  # deliberate-suppress: best-effort teardown on already-broken connection
                pass
        self._connection = None

    def __enter__(self) -> ResilientConnection:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
