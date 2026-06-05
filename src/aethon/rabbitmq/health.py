"""Health check for RabbitMQ connections.

Duck-typed — works with both pika and aio-pika connections without
importing either at runtime. Type annotations use TYPE_CHECKING.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import aio_pika.abc
    import pika


@dataclass(frozen=True)
class HealthResult:
    """RabbitMQ health check result. Binary healthy/unhealthy.

    Attributes:
        healthy: True if a channel could be opened and closed.
        latency_ms: Channel open+close round-trip time (0.0 if unhealthy).
        details: Human-readable diagnostic string.
    """

    healthy: bool
    latency_ms: float
    details: str


def healthcheck(connection: pika.BlockingConnection) -> HealthResult:
    """Sync health probe. Opens and immediately closes a temporary channel.

    Readiness semantics: can we serve traffic right now?
    Mid-reconnect = unhealthy (correct for readiness probes).
    """
    start = time.monotonic()
    try:
        ch = connection.channel()
        ch.close()
        elapsed = (time.monotonic() - start) * 1000
        return HealthResult(
            healthy=True, latency_ms=round(elapsed, 2), details="ok"
        )
    except Exception as exc:
        return HealthResult(
            healthy=False, latency_ms=0.0, details=str(exc)
        )


async def async_healthcheck(
    connection: aio_pika.abc.AbstractRobustConnection,
) -> HealthResult:
    """Async health probe. Opens and immediately closes a temporary channel.

    Readiness semantics: can we serve traffic right now?
    Mid-reconnect = unhealthy (correct for readiness probes).
    """
    start = time.monotonic()
    try:
        ch = await connection.channel()
        await ch.close()
        elapsed = (time.monotonic() - start) * 1000
        return HealthResult(
            healthy=True, latency_ms=round(elapsed, 2), details="ok"
        )
    except Exception as exc:
        return HealthResult(
            healthy=False, latency_ms=0.0, details=str(exc)
        )
