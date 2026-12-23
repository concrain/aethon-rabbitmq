# aethon-rabbitmq

A stateless RabbitMQ transport layer: one config object, connection and channel factories, a reconnecting connection for pika with exponential backoff, a thin wrapper over aio-pika's robust connection, and health checks. It knows how to stay connected; it knows nothing about your messages.

![Python 3.13](https://img.shields.io/badge/python-3.13-blue) ![pixi](https://img.shields.io/badge/built%20with-pixi-yellow) ![MIT](https://img.shields.io/badge/license-MIT-green)

## What this solves

Every service that talks to RabbitMQ writes its own connect-retry-reconnect loop, and they all differ in the ways that matter at 3 a.m.: which exceptions mean "try again" and which mean "your password is wrong", how long to back off, what happens to channels after a reconnect. This package answers those once, for both the blocking (`pika`) and asyncio (`aio-pika`) clients, with the same `ConnectionConfig` on both sides.

## Install

```toml
# pixi.toml
[pypi-dependencies]
aethon-rabbitmq = { path = "../rabbitmq", editable = true, extras = ["all"] }
```

Extras: `sync` (pika), `async` (aio-pika), `all`. Part of the [aethon sidecar family](https://github.com/concrain/aethon-chassis); the chassis README has a one-command bootstrap that clones every package into the expected layout. Depends on [aethon-resilience](https://github.com/concrain/aethon-resilience) for the backoff policy.

## Quick start

```python
from aethon.rabbitmq import ConnectionConfig, ResilientConnection, create_channel

config = ConnectionConfig.from_env()            # RABBITMQ_URL and friends

def setup(conn):                                # channels die on reconnect; rebuild them here
    ch = create_channel(conn, prefetch=1)
    ch.queue_declare(queue="orders")
    ch.basic_consume(queue="orders", on_message_callback=handle)

with ResilientConnection(config, on_reconnect=setup) as conn:
    setup(conn.connection)
    conn.connection.process_data_events(time_limit=None)
```

asyncio:

```python
from aethon.rabbitmq import AsyncResilientConnection, ConnectionConfig, create_async_channel

async with AsyncResilientConnection(ConnectionConfig.from_env()) as conn:
    ch = await create_async_channel(conn.connection, prefetch=1)
    queue = await ch.declare_queue("orders")
    await queue.consume(handle)                 # RobustChannel survives reconnects by itself
```

Health, for a `/health` endpoint:

```python
from aethon.rabbitmq import healthcheck, async_healthcheck
r = healthcheck(conn.connection)                # r.healthy, r.latency_ms, r.details
```

## How it works

```mermaid
flowchart TD
    cfg["ConnectionConfig · url, heartbeat, timeouts"] --> which{client}
    which -- pika --> rc["ResilientConnection"]
    rc --> conn["BlockingConnection"]
    conn -- dies --> cls{exception class}
    cls -- reconnectable --> back["back off · retry (max_retries)"] --> conn
    back -. new connection .-> hook["on_reconnect(conn) → recreate channels"]
    cls -- terminal --> raise["raise · auth, protocol, closed by client"]
    which -- aio-pika --> arc["AsyncResilientConnection · connect_robust"]
    arc --> robust["RobustConnection + RobustChannel · auto-recover"]
```

The two sides are deliberately asymmetric: pika has no built-in recovery, so `ResilientConnection` owns the retry loop and hands you the new connection to rebuild channels on; aio-pika already recovers connections and channels, so the async wrapper only adds the shared config, a startup timeout and hooks.

## Configuration

`ConnectionConfig(url, heartbeat=60, connection_timeout=5.0, max_retries=10, base_delay=1.0, max_delay=60.0, connect_timeout=30.0)`, or `from_env()`:

| Env var | Field | Default |
|---|---|---|
| `RABBITMQ_URL` | `url` | required |
| `RABBITMQ_HEARTBEAT` | `heartbeat` | `60` (0 disables) |
| `RABBITMQ_CONNECT_TIMEOUT` | `connection_timeout` | `5.0` |
| `RABBITMQ_MAX_RETRIES` | `max_retries` (pika) | `10` |
| `RABBITMQ_RETRY_BASE_DELAY` | `base_delay` (pika) | `1.0` |
| `RABBITMQ_RETRY_MAX_DELAY` | `max_delay` (pika) | `60.0` |
| `RABBITMQ_ASYNC_CONNECT_TIMEOUT` | `connect_timeout` (aio-pika startup) | `30.0` |

## Exceptions

| Class | pika exceptions | Behaviour |
|---|---|---|
| reconnectable | `ConnectionClosedByBroker`, `StreamLostError`, `AMQPHeartbeatTimeout`, `ConnectionBlockedTimeout` | retried with backoff |
| terminal | `AuthenticationError`, `ProbableAuthenticationError`, `ProbableAccessDeniedError`, `IncompatibleProtocolError`, `ConnectionClosedByClient` | raised at once |

`reconnectable_exceptions()` returns the first tuple so your publish code can catch exactly those and re-fetch `.connection`. When retries run out, `ResilientConnection` raises `ConnectionError`; the async side raises `asyncio.TimeoutError` if the broker is not reachable within `connect_timeout`.

## API

| Symbol | Kind | Notes |
|---|---|---|
| `ConnectionConfig` | dataclass | shared by both clients; `from_env(var="RABBITMQ_URL", **overrides)` |
| `create_connection(config)` / `create_channel(conn, prefetch)` | functions | pika factories |
| `ResilientConnection(config, on_reconnect, on_give_up)` | class, context manager | `.connection` is the live `BlockingConnection` |
| `reconnectable_exceptions()` | function | tuple for `except` |
| `AsyncResilientConnection(config, on_reconnect, on_give_up)` | class, async context manager | `.connection` is a `RobustConnection` |
| `create_async_channel(conn, prefetch)` | coroutine | `RobustChannel` |
| `healthcheck(conn)` / `async_healthcheck(conn)` | functions | `HealthResult(healthy, latency_ms, details)` |

## Development

```bash
pixi install
pixi run test               # unit tests, no broker
pixi run broker-up          # RabbitMQ in Docker on :5673
pixi run test-integration
pixi run broker-down
pixi run lint && pixi run typecheck
```

## License

MIT. See [LICENSE](LICENSE).
