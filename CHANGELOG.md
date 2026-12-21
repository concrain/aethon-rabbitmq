# Changelog

## [Unreleased]

## [0.2.1] — 2026-12-21

### Added

- 21 new unit tests covering edge cases: async close exception, healthcheck
  channel-close failures, terminal exception variants, reconnect double-fault,
  env-var validation errors, config immutability, from_env override precedence
- Tests: 63 -> 84, coverage: 96% -> 100%
- Coverage gate raised to `--cov-fail-under=100`

## [0.2.0] — 2026-06-06

### Fixed

- **P0: `_build_params()` + socket_timeout** — `connection_timeout` was mapped to `blocked_connection_timeout` (wrong pika param). Now maps to `socket_timeout`. Extracted `_build_params()` as single param construction site (§22 SSOT). Async side passes `timeout=` to `connect_robust()`. (L1, N1, N2, S2, S5)
- **P0: Catch-all exception handling** — `ConnectionRefusedError` and `OSError` now retry with backoff instead of propagating raw. Unknown exceptions fire `on_give_up` and re-raise. (L2)
- **P1: `on_reconnect` failure safety** — failing callback now closes the new connection and resets `_connection` to None. (L3)
- **P1: `connect()` idempotency** — double `AsyncResilientConnection.connect()` raises `RuntimeError`. (L4)
- **P2: Async exception cleanup** — simplified redundant `except (TimeoutError, Exception)`. `_handle_reconnect` now detects async callables via `inspect.isawaitable()`. (L5, L6)

### Changed

- **§29 env var tunables** — `max_retries`, `base_delay`, `max_delay`, `connect_timeout` moved from constructor args to `ConnectionConfig` fields. `from_env()` reads `RABBITMQ_HEARTBEAT`, `RABBITMQ_CONNECT_TIMEOUT`, `RABBITMQ_MAX_RETRIES`, `RABBITMQ_RETRY_BASE_DELAY`, `RABBITMQ_RETRY_MAX_DELAY`, `RABBITMQ_ASYNC_CONNECT_TIMEOUT`. (S6, S7, S8)
- `ResilientConnection` and `AsyncResilientConnection` constructors no longer accept tunable kwargs — read from config only.

### Added

- `reconnectable_exceptions()` — returns pika reconnectable + OSError tuple for caller TOCTOU retry pattern. Exported from `__init__.py`. (N3, S4)
- 11 new unit tests: OSError retry, on_reconnect failure, _build_params SSOT, double-connect guard, terminal exception regression guard
- Tests: 52 → 63, coverage: 90% → 96%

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
