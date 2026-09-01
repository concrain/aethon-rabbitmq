"""AsyncResilientConnection — thin wrapper around aio-pika connect_robust().

Requires the [async] extra.
Lazy import — aio-pika is imported at call time, not module load.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    import aio_pika
    import aio_pika.abc

from aethon.rabbitmq.config import ConnectionConfig

logger = logging.getLogger(__name__)


class AsyncResilientConnection:
    """Thin wrapper around aio_pika.connect_robust().

    Adds startup timeout + on_give_up. Does NOT reinvent reconnection —
    connect_robust() handles runtime reconnection with infinite retry.

    Startup: bounded by connect_timeout via asyncio.wait_for().
    Runtime: infinite reconnection (aio-pika default — correct for broker blips).

    Channels created via create_async_channel() return RobustChannel which
    auto-recreates after reconnection. No on_reconnect channel re-creation
    needed (unlike the sync side).
    """

    def __init__(
        self,
        config: ConnectionConfig,
        *,
        on_reconnect: Callable[[], None] | None = None,
        on_give_up: Callable[[Exception], None] | None = None,
    ) -> None:
        self._config = config
        self._connect_timeout = config.connect_timeout
        self._on_reconnect = on_reconnect
        self._on_give_up = on_give_up
        self._connection: aio_pika.abc.AbstractRobustConnection | None = None

    @property
    def connection(self) -> aio_pika.abc.AbstractRobustConnection:
        """Current connection. Raises RuntimeError if not yet connected."""
        if self._connection is None:
            raise RuntimeError(
                "Not connected. Call connect() or use async with."
            )
        return self._connection

    async def connect(self) -> None:
        """Connect to broker. Raises asyncio.TimeoutError after timeout.

        Raises RuntimeError if already connected — call close() first.
        """
        if self._connection is not None:
            raise RuntimeError("Already connected — close first")

        import aio_pika as _aio_pika

        try:
            self._connection = await asyncio.wait_for(
                _aio_pika.connect_robust(
                    self._config.url,
                    heartbeat=self._config.heartbeat,
                    timeout=self._config.connection_timeout,
                ),
                timeout=self._connect_timeout,
            )
        except Exception as exc:
            if self._on_give_up:
                self._on_give_up(exc)
            raise

        if self._on_reconnect and self._connection is not None:
            self._connection.reconnect_callbacks.add(
                self._handle_reconnect
            )

    def _handle_reconnect(self, _conn: object) -> None:
        """Callback for aio-pika reconnection events.

        aio-pika calls this synchronously from the event loop. If the user
        passed an async callable, schedule it as a task so it actually runs.
        """
        logger.info("Reconnected to broker")
        if self._on_reconnect:
            result = self._on_reconnect()
            if inspect.isawaitable(result):
                asyncio.ensure_future(result)

    async def close(self) -> None:
        """Close the connection if open."""
        if self._connection is not None:
            try:
                await self._connection.close()
            except Exception:  # deliberate-suppress: best-effort teardown on already-broken connection
                pass
            self._connection = None

    async def __aenter__(self) -> AsyncResilientConnection:
        await self.connect()
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()
