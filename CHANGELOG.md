# Changelog

## [0.1.0] — 2026-06-05

### Added

- `ConnectionConfig` — URL-first frozen dataclass with `from_env()`
- `create_connection(config)` — bare pika `BlockingConnection` factory
- `create_channel(connection, *, prefetch=1)` — sync channel with QoS
- `create_async_channel(connection, *, prefetch=1)` — async `RobustChannel` with QoS
- `ResilientConnection` — sync reconnection wrapper with exponential backoff, exception classification, `on_reconnect`/`on_give_up` callbacks
- `AsyncResilientConnection` — async wrapper around `connect_robust()` with startup timeout, `on_reconnect`/`on_give_up` callbacks
- `healthcheck(connection)` — sync health probe (channel open/close RTT)
- `async_healthcheck(connection)` — async health probe
- `HealthResult` — frozen dataclass (healthy, latency_ms, details)
- Optional extras: `[sync]` (pika), `[async]` (aio-pika), `[all]` (both)
- Unit tests (52, 98% coverage) + integration tests (5, requires broker)
