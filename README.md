---
module: infra/sidecar/rabbitmq
type: library
owner: god-node
depends: []
related: [rules:rule:test-coverage-gates, knowledge:arch:service-contract]
last-verified: 2026-12-21T12:13:40Z
---

# aethon-rabbitmq

RabbitMQ connection management, channel lifecycle, and reconnection logic.
Pure transport layer — knows how to connect, create channels, recover from
failures, and report health. Knows nothing about message patterns (dedup,
guard, snapshot).

---

## What breaks without this?

Every service that publishes or consumes RabbitMQ messages manages its own
connection setup, reconnection, and health checks. Without `aethon-rabbitmq`,
connection logic is duplicated across every consuming service — different
reconnection strategies, different failure modes.

**Consumed by:** `aethon-chassis` re-exports every symbol in `__all__`
(`ConnectionConfig`, `ResilientConnection`, `AsyncResilientConnection`,
`create_connection`, `create_channel`, `create_async_channel`, `healthcheck`,
`async_healthcheck`, `HealthResult`, `reconnectable_exceptions`) under its
single-install namespace — see `infra/sidecar/chassis/src/aethon_chassis/__init__.py`.
No other sidecar package imports `aethon.rabbitmq` directly, and this package
has zero internal sidecar dependencies of its own (external-only: `pika`, `aio-pika`).

---

## Local development

```bash
cd infra/sidecar/rabbitmq
pixi install -e dev
pixi run -e dev test       # 84 unit tests, 100% coverage
pixi run -e dev lint       # ruff
pixi run -e dev typecheck  # pyright
```

Integration tests (requires Docker):

```bash
pixi run -e dev broker-up         # start RabbitMQ on port 5673
pixi run -e dev test-integration  # 5 integration tests
pixi run -e dev broker-down       # stop broker
```

---

## Install

This package is part of the aethon sidecar family. Clone it beside the other packages with the one-command bootstrap in the [aethon-chassis README](https://github.com/concrain/aethon-chassis#workspace-layout), then add it to your `pixi.toml` as a path dependency:

```toml
[pypi-dependencies]
aethon-rabbitmq = { path = "../rabbitmq", editable = true, extras = ["all"] }
```

Or take it through the chassis, which re-exports every sidecar from one install:

```toml
[pypi-dependencies]
aethon-chassis = { path = "../chassis", editable = true }
```

Source: https://github.com/concrain/aethon-rabbitmq

---

## Usage

### Config

```python
from aethon.rabbitmq import ConnectionConfig

# From URL directly
config = ConnectionConfig(url="amqp://user:pass@host:5672/vhost")

# From environment variable (raises ValueError if unset)
config = ConnectionConfig.from_env()  # reads RABBITMQ_URL
config = ConnectionConfig.from_env("CUSTOM_RMQ_URL", heartbeat=30)
```

### Sync — ResilientConnection

```python
from aethon.rabbitmq import ConnectionConfig, ResilientConnection, create_channel

config = ConnectionConfig.from_env()

def setup_channels(new_conn):
    ch = create_channel(new_conn, prefetch=1)
    ch.queue_declare(queue="my-queue")
    ch.basic_consume(queue="my-queue", on_message_callback=handler)

with ResilientConnection(config, on_reconnect=setup_channels) as conn:
    setup_channels(conn.connection)  # initial setup
    conn.connection.process_data_events()
```

**Channel lifecycle:** Channels die when the connection reconnects. You MUST
re-create them in the `on_reconnect` callback, which receives the new raw
`pika.BlockingConnection`.

**TOCTOU:** `.connection` checks `is_open` before returning, but the
connection can die after the check. Callers should catch reconnectable
exceptions and re-access `.connection`:

```python
from aethon.rabbitmq import reconnectable_exceptions

RECONNECTABLE = reconnectable_exceptions()  # call once at module level

try:
    ch.basic_publish(exchange="", routing_key=queue, body=msg)
except RECONNECTABLE:
    ch = create_channel(conn.connection, prefetch=1)
    ch.basic_publish(exchange="", routing_key=queue, body=msg)
```

### Async — AsyncResilientConnection

```python
from aethon.rabbitmq import (
    AsyncResilientConnection, ConnectionConfig, create_async_channel,
)

config = ConnectionConfig.from_env()

async with AsyncResilientConnection(config) as conn:
    ch = await create_async_channel(conn.connection, prefetch=1)
    queue = await ch.declare_queue("my-queue")
    await ch.default_exchange.publish(
        aio_pika.Message(body=b"hello"), routing_key="my-queue"
    )
```

**Channel lifecycle:** `RobustChannel` auto-recreates after reconnection.
Queue declarations and consumer bindings survive. No `on_reconnect` channel
re-creation needed (unlike the sync side).

### Health checks

```python
from aethon.rabbitmq import healthcheck, async_healthcheck

result = healthcheck(pika_connection)
# result.healthy: bool, result.latency_ms: float, result.details: str

result = await async_healthcheck(aio_pika_connection)
```

---

## How it works

```mermaid
flowchart TD
    CFG([ConnectionConfig]) --> |url, heartbeat, timeout| SYNC
    CFG --> |url, heartbeat, timeout| ASYNC

    subgraph SYNC[Sync path — pika]
        CC([create_connection]) --> BC[BlockingConnection]
        BC --> CH([create_channel])
        CH --> BCH[BlockingChannel]
        RC([ResilientConnection]) --> |.connection| BC
        RC --> |on_reconnect| CH
    end

    subgraph ASYNC[Async path — aio-pika]
        ARC([AsyncResilientConnection]) --> |connect_robust| RBC[RobustConnection]
        RBC --> ACH([create_async_channel])
        ACH --> RBCH[RobustChannel]
    end

    BC --> HC([healthcheck])
    RBC --> AHC([async_healthcheck])
    HC --> HR([HealthResult])
    AHC --> HR
```

---

## Sync vs async asymmetry

| | Sync (pika) | Async (aio-pika) |
|---|---|---|
| Reconnection | `ResilientConnection` — our code, exponential backoff | `connect_robust()` — built-in, infinite retry |
| Channel survival | Die on reconnect — caller re-creates via `on_reconnect` | `RobustChannel` auto-restores |
| Retry control | `max_retries`, `base_delay`, `max_delay` | `connect_timeout` (startup only) |
| Thread safety | NOT thread-safe | Async — single event loop |

---

## Exception classification

`ResilientConnection` classifies pika exceptions:

| Classification | Exceptions | Behavior |
|---|---|---|
| **Reconnectable** | `ConnectionClosedByBroker`, `StreamLostError`, `AMQPHeartbeatTimeout`, `ConnectionBlockedTimeout` | Retry with exponential backoff |
| **Terminal** | `AuthenticationError`, `ProbableAuthenticationError`, `ProbableAccessDeniedError`, `IncompatibleProtocolError`, `ConnectionClosedByClient` | Raise immediately, no retry |

---

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `url` | `str` | — | AMQP URI |
| `heartbeat` | `int` | `60` | Heartbeat interval (seconds). 0 disables. |
| `connection_timeout` | `float` | `5.0` | TCP socket timeout (maps to pika `socket_timeout`, aio-pika `timeout`) |

| `max_retries` | `int` | `10` | Max reconnection attempts (sync) |
| `base_delay` | `float` | `1.0` | Initial backoff delay (seconds) |
| `max_delay` | `float` | `60.0` | Maximum backoff delay cap |
| `connect_timeout` | `float` | `30.0` | Startup timeout for async `connect_robust()` |

All tunables are env-configurable via `ConnectionConfig.from_env()`:

| Env var | Config field | Default |
|---|---|---|
| `RABBITMQ_URL` | `url` | _(required)_ |
| `RABBITMQ_HEARTBEAT` | `heartbeat` | `60` |
| `RABBITMQ_CONNECT_TIMEOUT` | `connection_timeout` | `5.0` |
| `RABBITMQ_MAX_RETRIES` | `max_retries` | `10` |
| `RABBITMQ_RETRY_BASE_DELAY` | `base_delay` | `1.0` |
| `RABBITMQ_RETRY_MAX_DELAY` | `max_delay` | `60.0` |
| `RABBITMQ_ASYNC_CONNECT_TIMEOUT` | `connect_timeout` | `30.0` |

### ResilientConnection

| Parameter | Type | Description |
|---|---|---|
| `on_reconnect` | `Callable[[BlockingConnection], None]` | Channel re-creation hook |
| `on_give_up` | `Callable[[Exception], None]` | Informational failure hook |

### AsyncResilientConnection

| Parameter | Type | Description |
|---|---|---|
| `on_reconnect` | `Callable[[], None]` | Reconnection notification |
| `on_give_up` | `Callable[[Exception], None]` | Startup failure hook |

---

## Error handling

| Scenario | Exception |
|---|---|
| Env var unset | `ValueError` from `ConnectionConfig.from_env()` |
| Auth failure | `AuthenticationError` — terminal, no retry |
| Max retries exhausted | `ConnectionError` from `ResilientConnection` |
| Startup timeout (async) | `asyncio.TimeoutError` from `AsyncResilientConnection.connect()` |
| Not connected (async) | `RuntimeError` from `.connection` property |
| Wrong connection type | `TypeError` from `create_async_channel()` |

---

## Knowledge graph

Structural dependency graph generated by graphify:
`graphify-out/GRAPH_REPORT.md`

Run to refresh: `/graphify` in Claude Code from repo root.

---

## References

- HANDOFF-06: `brain/architecture/handoffs/HANDOFF-06-aethon-rabbitmq.md`
- Phase doc: `brain/architecture/epics/HANDOFF-06-phases.md`
- §22 SSOT — transport logic extracted per second-consumer rule


Last verified: 2026-08-24

## License

MIT. See [LICENSE](LICENSE).
