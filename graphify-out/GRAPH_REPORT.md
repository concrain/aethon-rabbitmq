# Graph Report - rabbitmq  (2026-06-06)

## Corpus Check
- 23 files · ~5,717 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 264 nodes · 371 edges · 25 communities (17 shown, 8 thin omitted)
- Extraction: 68% EXTRACTED · 32% INFERRED · 0% AMBIGUOUS · INFERRED: 120 edges (avg confidence: 0.7)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c98f641a`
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
- [[_COMMUNITY_Namespace Init|Namespace Init]]
- [[_COMMUNITY_Community 20|Community 20]]
- [[_COMMUNITY_Community 21|Community 21]]
- [[_COMMUNITY_Community 22|Community 22]]
- [[_COMMUNITY_Community 23|Community 23]]
- [[_COMMUNITY_Community 24|Community 24]]

## God Nodes (most connected - your core abstractions)
1. `ConnectionConfig` - 50 edges
2. `ResilientConnection` - 34 edges
3. `AsyncResilientConnection` - 28 edges
4. `aethon-rabbitmq` - 12 edges
5. `HealthResult` - 10 edges
6. `TestFromEnv` - 9 edges
7. `TestConnectionConfig` - 8 edges
8. `create_channel()` - 8 edges
9. `TestBuildParams` - 7 edges
10. `TestCreateChannel` - 7 edges

## Surprising Connections (you probably didn't know these)
- `TestCreateConnection` --uses--> `ConnectionConfig`  [INFERRED]
  tests/unit/test_sync_factory.py → src/aethon/rabbitmq/config.py
- `test_creates_blocking_connection()` --calls--> `ConnectionConfig`  [INFERRED]
  tests/unit/test_sync_factory.py → src/aethon/rabbitmq/config.py
- `TestBuildParams` --uses--> `ConnectionConfig`  [INFERRED]
  tests/unit/test_sync_factory.py → src/aethon/rabbitmq/config.py
- `TestCreateChannel` --uses--> `ConnectionConfig`  [INFERRED]
  tests/unit/test_sync_factory.py → src/aethon/rabbitmq/config.py
- `test_connection_property_connects()` --calls--> `ResilientConnection`  [INFERRED]
  tests/unit/test_resilient.py → src/aethon/rabbitmq/resilient.py

## Communities (25 total, 8 thin omitted)

### Community 0 - "Async Resilient Connection"
Cohesion: 0.08
Nodes (38): ConnectionConfig, RabbitMQ connection configuration. URL-first — matches RABBITMQ_URL env var., Reconnecting pika wrapper with exponential backoff.      Channels die when the c, Reconnecting pika wrapper with exponential backoff.      Channels die when the c, ResilientConnection, ConnectionConfig dataclass tests., TestConnectionConfig, Tests for ResilientConnection — sync reconnection wrapper. (+30 more)

### Community 1 - "Sync Resilient Connection"
Cohesion: 0.07
Nodes (24): AsyncResilientConnection, AsyncResilientConnection — thin wrapper around aio-pika connect_robust().  Requi, Close the connection if open., Thin wrapper around aio_pika.connect_robust().      Adds startup timeout + on_gi, Thin wrapper around aio_pika.connect_robust().      Adds startup timeout + on_gi, Connect to broker. Raises asyncio.TimeoutError after timeout.          Raises Ru, Callback for aio-pika reconnection events., Close the connection if open. (+16 more)

### Community 2 - "Health Checks"
Cohesion: 0.09
Nodes (21): _build_params(), create_channel(), create_connection(), Sync connection and channel factories for pika.  Requires the [sync] extra. Lazy, Build pika URLParameters from config. Single construction site (§22).      Maps, Create a bare pika BlockingConnection from config.      No reconnection logic —, Create a channel with QoS prefetch on a raw pika connection.      Accepts raw pi, Create a channel with QoS prefetch on a raw pika connection.      Accepts raw pi (+13 more)

### Community 3 - "Roundtrip Integration Tests"
Cohesion: 0.07
Nodes (26): aethon-rabbitmq, Async — AsyncResilientConnection, AsyncResilientConnection, code:bash (cd infra/api/rabbitmq), code:bash (pixi run -e dev broker-up         # start RabbitMQ on port 5), code:toml (# pixi.toml), code:python (from aethon.rabbitmq import ConnectionConfig), code:python (from aethon.rabbitmq import ConnectionConfig, ResilientConne) (+18 more)

### Community 4 - "Config + Sync Factory"
Cohesion: 0.12
Nodes (14): async_healthcheck(), healthcheck(), HealthResult, Health check for RabbitMQ connections.  Duck-typed — works with both pika and ai, RabbitMQ health check result. Binary healthy/unhealthy.      Attributes:, Sync health probe. Opens and immediately closes a temporary channel.      Readin, Async health probe. Opens and immediately closes a temporary channel.      Readi, Tests for health check module. (+6 more)

### Community 5 - "Async Channel Factory"
Cohesion: 0.16
Nodes (11): connection(), ResilientConnection — sync pika wrapper with reconnection.  Requires the [sync], Connect with retry logic and exception classification., Close the connection if open., Close the connection if open., Pika exceptions that warrant reconnection with backoff., All exceptions callers should catch for TOCTOU retry.      Includes pika reconne, Pika exceptions that are terminal — no reconnection. (+3 more)

### Community 6 - "Config Unit Tests"
Cohesion: 0.19
Nodes (7): create_async_channel(), Async channel factory for aio-pika.  Requires the [async] extra. Lazy import — a, Create a RobustChannel with QoS prefetch on a raw aio-pika connection.      Acce, Tests for async channel factory., create_async_channel() tests., prefetch=0 means unlimited — valid aio-pika config., TestCreateAsyncChannel

### Community 7 - "Reconnection Integration Tests"
Cohesion: 0.2
Nodes (7): Integration tests — publish/consume round trip, both sync and async., Sync pika publish/consume round trip., Sync pika publish/consume round trip., Async aio-pika publish/consume round trip., Async round trip using AsyncResilientConnection + create_async_channel., TestAsyncRoundTrip, TestSyncRoundTrip

### Community 8 - "Exception Classification"
Cohesion: 0.2
Nodes (3): Tests for ConnectionConfig — URL construction, from_env, immutability., ConnectionConfig.from_env() tests., TestFromEnv

### Community 9 - "Integration Test Fixtures"
Cohesion: 0.24
Nodes (7): _kill_connections(), Integration tests — reconnection after broker kills all connections., Kill all connections on the test broker via rabbitmqctl., ResilientConnection reconnects after broker kills connections., AsyncResilientConnection reconnects after broker kills connections., TestAsyncReconnection, TestSyncReconnection

### Community 10 - "Auth Failure Tests"
Cohesion: 0.25
Nodes (7): [0.1.0] — 2026-06-05, [0.2.0] — 2026-06-06, Added, Added, Changed, Changelog, Fixed

### Community 11 - "Package Init"
Cohesion: 0.33
Nodes (5): config(), queue_name(), Shared fixtures for integration tests., Test ConnectionConfig pointing at the test broker., Unique queue name per test to avoid cross-test interference.

### Community 12 - "Test Root"
Cohesion: 0.33
Nodes (4): Integration test — AuthenticationError is terminal, no retry., Terminal exceptions must fail fast, not retry., Terminal exceptions must fail fast, not retry., TestAuthFailure

## Knowledge Gaps
- **102 isolated node(s):** `Tests for sync connection and channel factories.`, `create_connection() tests.`, `Factory returns pika.BlockingConnection with config params.`, `Heartbeat from config is set on URLParameters.`, `blocked_connection_timeout is NOT set — that was the L1 bug.` (+97 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ConnectionConfig` connect `Async Resilient Connection` to `Sync Resilient Connection`, `Health Checks`, `Reconnection Integration Tests`, `Exception Classification`, `Integration Test Fixtures`, `Package Init`, `Test Root`, `Sync Factory Rationale`?**
  _High betweenness centrality (0.352) - this node is a cross-community bridge._
- **Why does `ResilientConnection` connect `Async Resilient Connection` to `Integration Test Fixtures`, `Test Root`, `Async Channel Factory`?**
  _High betweenness centrality (0.133) - this node is a cross-community bridge._
- **Why does `AsyncResilientConnection` connect `Sync Resilient Connection` to `Async Resilient Connection`, `Integration Test Fixtures`, `Reconnection Integration Tests`?**
  _High betweenness centrality (0.129) - this node is a cross-community bridge._
- **Are the 48 inferred relationships involving `ConnectionConfig` (e.g. with `TestCreateConnection` and `TestBuildParams`) actually correct?**
  _`ConnectionConfig` has 48 INFERRED edges - model-reasoned connections that need verification._
- **Are the 26 inferred relationships involving `ResilientConnection` (e.g. with `TestResilientConnectionBasic` and `TestReconnection`) actually correct?**
  _`ResilientConnection` has 26 INFERRED edges - model-reasoned connections that need verification._
- **Are the 19 inferred relationships involving `AsyncResilientConnection` (e.g. with `TestAsyncResilientBasic` and `TestDoubleConnect`) actually correct?**
  _`AsyncResilientConnection` has 19 INFERRED edges - model-reasoned connections that need verification._
- **Are the 6 inferred relationships involving `HealthResult` (e.g. with `TestHealthResult` and `TestSyncHealthcheck`) actually correct?**
  _`HealthResult` has 6 INFERRED edges - model-reasoned connections that need verification._