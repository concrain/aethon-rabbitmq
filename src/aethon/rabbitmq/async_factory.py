"""Async channel factory for aio-pika.

Requires the [async] extra: ``pip install aethon-rabbitmq[async]``.
Lazy import — aio-pika is imported at call time, not module load.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    import aio_pika
    import aio_pika.abc


async def create_async_channel(
    connection: aio_pika.RobustConnection,
    *,
    prefetch: int = 1,
) -> aio_pika.abc.AbstractRobustChannel:
    """Create a RobustChannel with QoS prefetch on a raw aio-pika connection.

    Accepts raw aio_pika.RobustConnection ONLY — not AsyncResilientConnection.
    Consistent with the sync side (create_channel accepts raw connection only).

    Returns RobustChannel which auto-recreates after reconnection — queue
    declarations and consumer bindings survive broker restarts.
    """
    import aio_pika as _aio_pika  # noqa: F811

    if not isinstance(connection, _aio_pika.RobustConnection):
        msg = (
            "create_async_channel() requires aio_pika.RobustConnection, "
            f"got {type(connection).__name__}"
        )
        raise TypeError(msg)

    ch = await connection.channel()
    await ch.set_qos(prefetch_count=prefetch)
    return cast("aio_pika.abc.AbstractRobustChannel", ch)
