# Graph Report - rabbitmq  (2026-06-15)

## Corpus Check
- 23 files · ~6,607 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 336 nodes · 525 edges · 33 communities (22 shown, 11 thin omitted)
- Extraction: 75% EXTRACTED · 25% INFERRED · 0% AMBIGUOUS · INFERRED: 130 edges (avg confidence: 0.68)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `34d527e3`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- [[_COMMUNITY_Async Resilient Connection|Async Resilient Connection]]
- [[_COMMUNITY_Sync Resilient Connection|Sync Resilient Connection]]
- [[_COMMUNITY_Health Checks|Health Checks]]
- [[_COMMUNITY_Roundtrip Integration Tests|Roundtrip Integration Tests]]
- [[_COMMUNITY_Config + Sync Factory|Config + Sync Factory]]
- [[_COMMUNITY_Async Channel Factory|Async Channel Factory]]
- [[_COMMUNITY_Config Unit Tests|Config Unit Tests]]
- [[_COMMUNITY_Reconnection Integration Tests|Reconnection Integration Tests]]
- [[_COMMUNITY_Exception Classification|Exception Classification]]
- [[_COMMUNITY_Integration Test Fixtures|Integration Test Fixtures]]
- [[_COMMUNITY_Auth Failure Tests|Auth Failure Tests]]
- [[_COMMUNITY_Package Init|Package Init]]
- [[_COMMUNITY_Test Root|Test Root]]
- [[_COMMUNITY_Sync Factory Rationale|Sync Factory Rationale]]
- [[_COMMUNITY_Unit Test Root|Unit Test Root]]
- [[_COMMUNITY_Integration Test Root|Integration Test Root]]
- [[_COMMUNITY_Async Resilient Rationale|Async Resilient Rationale]]
- [[_COMMUNITY_Config Rationale|Config Rationale]]
- [[_COMMUNITY_Resilient Rationale|Resilient Rationale]]
- [[_COMMUNITY_Community 21|Community 21]]
- [[_COMMUNITY_Community 24|Community 24]]
- [[_COMMUNITY_Community 25|Community 25]]
- [[_COMMUNITY_Community 26|Community 26]]
- [[_COMMUNITY_Community 31|Community 31]]
- [[_COMMUNITY_Community 32|Community 32]]

## God Nodes (most connected - your core abstractions)
1. `ConnectionConfig` - 57 edges
2. `ResilientConnection` - 38 edges
3. `AsyncResilientConnection` - 30 edges
4. `TestFromEnvTunables` - 13 edges
5. `aethon-rabbitmq` - 12 edges
6. `TestFromEnvDefaults` - 11 edges
7. `HealthResult` - 11 edges
8. `TestFromEnv` - 10 edges
9. `TestConnectionConfig` - 9 edges
10. `create_channel()` - 9 edges

## Surprising Connections (you probably didn't know these)
- `Terminal exceptions must not trigger retry.` --rationale_for--> `TestTerminalExceptions`  [EXTRACTED]
  tests/unit/test_resilient.py → /Users/concrain/aethon/infra/api/rabbitmq/tests/unit/test_resilient.py
- `on_reconnect callback registration.` --rationale_for--> `TestAsyncReconnectCallback`  [EXTRACTED]
  tests/unit/test_async_resilient.py → /Users/concrain/aethon/infra/api/rabbitmq/tests/unit/test_async_resilient.py
- `Terminal exceptions must fail fast, not retry.` --rationale_for--> `TestAuthFailure`  [EXTRACTED]
  tests/integration/test_auth_failure.py → /Users/concrain/aethon/infra/api/rabbitmq/tests/integration/test_auth_failure.py
- `Sync pika publish/consume round trip.` --rationale_for--> `TestSyncRoundTrip`  [EXTRACTED]
  tests/integration/test_roundtrip.py → /Users/concrain/aethon/infra/api/rabbitmq/tests/integration/test_roundtrip.py
- `Async aio-pika publish/consume round trip.` --rationale_for--> `TestAsyncRoundTrip`  [EXTRACTED]
  tests/integration/test_roundtrip.py → /Users/concrain/aethon/infra/api/rabbitmq/tests/integration/test_roundtrip.py

## Communities (33 total, 11 thin omitted)

### Community 0 - "Async Resilient Connection"
Cohesion: 0.09
Nodes (47): ConnectionConfig, RabbitMQ connection configuration. URL-first — matches RABBITMQ_URL env var., Reconnecting pika wrapper with exponential backoff.      Channels die when the c, Reconnecting pika wrapper with exponential backoff.      Channels die when the c, ResilientConnection, Tests for ResilientConnection — sync reconnection wrapper., Basic connection lifecycle tests., Terminal exceptions must not trigger retry. (+39 more)

### Community 1 - "Sync Resilient Connection"
Cohesion: 0.07
Nodes (30): AsyncResilientConnection, connection(), AsyncResilientConnection — thin wrapper around aio-pika connect_robust().  Requi, Close the connection if open., Thin wrapper around aio_pika.connect_robust().      Adds startup timeout + on_gi, Thin wrapper around aio_pika.connect_robust().      Adds startup timeout + on_gi, Connect to broker. Raises asyncio.TimeoutError after timeout.          Raises Ru, Callback for aio-pika reconnection events. (+22 more)

### Community 2 - "Health Checks"
Cohesion: 0.06
Nodes (14): Tests for ConnectionConfig — URL construction, from_env, immutability., ConnectionConfig dataclass tests., from_env() default fallback tests (Story 1.2).      Verifies: defaults when only, All tunables use dataclass defaults when no tunable env vars are set., Non-integer RABBITMQ_HEARTBEAT raises ValueError., Non-float RABBITMQ_CONNECT_TIMEOUT raises ValueError., Non-integer RABBITMQ_MAX_RETRIES raises ValueError., Non-float RABBITMQ_RETRY_BASE_DELAY raises ValueError. (+6 more)

### Community 3 - "Roundtrip Integration Tests"
Cohesion: 0.09
Nodes (21): _build_params(), create_channel(), create_connection(), Sync connection and channel factories for pika.  Requires the [sync] extra. Lazy, Build pika URLParameters from config. Single construction site (§22).      Maps, Create a bare pika BlockingConnection from config.      No reconnection logic —, Create a channel with QoS prefetch on a raw pika connection.      Accepts raw pi, Create a channel with QoS prefetch on a raw pika connection.      Accepts raw pi (+13 more)

### Community 4 - "Config + Sync Factory"
Cohesion: 0.07
Nodes (26): aethon-rabbitmq, Async — AsyncResilientConnection, AsyncResilientConnection, code:bash (cd infra/sidecar/rabbitmq), code:bash (pixi run -e dev broker-up         # start RabbitMQ on port 5), code:toml (# pixi.toml), code:python (from aethon.rabbitmq import ConnectionConfig), code:python (from aethon.rabbitmq import ConnectionConfig, ResilientConne) (+18 more)

### Community 5 - "Async Channel Factory"
Cohesion: 0.13
Nodes (14): async_healthcheck(), healthcheck(), HealthResult, Health check for RabbitMQ connections.  Duck-typed — works with both pika and ai, RabbitMQ health check result. Binary healthy/unhealthy.      Attributes:, Sync health probe. Opens and immediately closes a temporary channel.      Readin, Async health probe. Opens and immediately closes a temporary channel.      Readi, Tests for health check module. (+6 more)

### Community 6 - "Config Unit Tests"
Cohesion: 0.17
Nodes (11): connection(), ResilientConnection — sync pika wrapper with reconnection.  Requires the [sync], Connect with retry logic and exception classification., Close the connection if open., Close the connection if open., Pika exceptions that warrant reconnection with backoff., All exceptions callers should catch for TOCTOU retry.      Includes pika reconne, Pika exceptions that are terminal — no reconnection. (+3 more)

### Community 7 - "Reconnection Integration Tests"
Cohesion: 0.18
Nodes (7): create_async_channel(), Async channel factory for aio-pika.  Requires the [async] extra. Lazy import — a, Create a RobustChannel with QoS prefetch on a raw aio-pika connection.      Acce, Tests for async channel factory., create_async_channel() tests., prefetch=0 means unlimited — valid aio-pika config., TestCreateAsyncChannel

### Community 8 - "Exception Classification"
Cohesion: 0.14
Nodes (5): All 6 tunables set via env vars simultaneously., kwargs beat env vars — overrides take precedence., Env vars beat dataclass defaults., from_env() resilience tunable env var coverage (Story 1.1).      Verifies: all 6, TestFromEnvTunables

### Community 9 - "Integration Test Fixtures"
Cohesion: 0.18
Nodes (10): [0.1.0] — 2026-06-05, [0.2.0] — 2026-06-06, Added, Added, Added, Added, Changed, Changelog (+2 more)

### Community 10 - "Auth Failure Tests"
Cohesion: 0.22
Nodes (7): Integration tests — publish/consume round trip, both sync and async., Sync pika publish/consume round trip., Sync pika publish/consume round trip., Async aio-pika publish/consume round trip., Async round trip using AsyncResilientConnection + create_async_channel., TestAsyncRoundTrip, TestSyncRoundTrip

### Community 11 - "Package Init"
Cohesion: 0.27
Nodes (7): _kill_connections(), Integration tests — reconnection after broker kills all connections., Kill all connections on the test broker via rabbitmqctl., ResilientConnection reconnects after broker kills connections., AsyncResilientConnection reconnects after broker kills connections., TestAsyncReconnection, TestSyncReconnection

### Community 12 - "Test Root"
Cohesion: 0.38
Nodes (5): config(), queue_name(), Shared fixtures for integration tests., Test ConnectionConfig pointing at the test broker., Unique queue name per test to avoid cross-test interference.

### Community 13 - "Sync Factory Rationale"
Cohesion: 0.33
Nodes (4): Integration test — AuthenticationError is terminal, no retry., Terminal exceptions must fail fast, not retry., Terminal exceptions must fail fast, not retry., TestAuthFailure

## Knowledge Gaps
- **106 isolated node(s):** `create_connection() tests.`, `Factory returns pika.BlockingConnection with config params.`, `Heartbeat from config is set on URLParameters.`, `blocked_connection_timeout is NOT set — that was the L1 bug.`, `create_connection() delegates to _build_params() (NT1 SSOT).` (+101 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **11 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ConnectionConfig` connect `Async Resilient Connection` to `Sync Resilient Connection`, `Health Checks`, `Roundtrip Integration Tests`, `Exception Classification`, `Auth Failure Tests`, `Package Init`, `Test Root`, `Sync Factory Rationale`, `Unit Test Root`?**
  _High betweenness centrality (0.399) - this node is a cross-community bridge._
- **Why does `ResilientConnection` connect `Async Resilient Connection` to `Package Init`, `Sync Factory Rationale`, `Config Unit Tests`?**
  _High betweenness centrality (0.115) - this node is a cross-community bridge._
- **Why does `AsyncResilientConnection` connect `Sync Resilient Connection` to `Async Resilient Connection`, `Auth Failure Tests`, `Package Init`?**
  _High betweenness centrality (0.110) - this node is a cross-community bridge._
- **Are the 54 inferred relationships involving `ConnectionConfig` (e.g. with `test_creates_blocking_connection()` and `.test_passes_heartbeat_to_params()`) actually correct?**
  _`ConnectionConfig` has 54 INFERRED edges - model-reasoned connections that need verification._
- **Are the 29 inferred relationships involving `ResilientConnection` (e.g. with `TestResilientConnectionBasic` and `test_connection_property_connects()`) actually correct?**
  _`ResilientConnection` has 29 INFERRED edges - model-reasoned connections that need verification._
- **Are the 20 inferred relationships involving `AsyncResilientConnection` (e.g. with `TestAsyncResilientBasic` and `.test_not_connected_raises()`) actually correct?**
  _`AsyncResilientConnection` has 20 INFERRED edges - model-reasoned connections that need verification._
- **What connects `create_connection() tests.`, `Factory returns pika.BlockingConnection with config params.`, `Heartbeat from config is set on URLParameters.` to the rest of the system?**
  _106 weakly-connected nodes found - possible documentation gaps or missing edges._