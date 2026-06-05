# aethon-rabbitmq

RabbitMQ connection management, channel lifecycle, and reconnection logic.
Pure transport layer — knows how to connect, create channels, recover from
failures, and report health. Knows nothing about message patterns (dedup,
guard, snapshot).

**Status:** Phase A — skeleton + config only. Full API coming in Phases B–E.

---

## Local development

```bash
cd infra/api/rabbitmq
pixi install -e dev
pixi run -e dev test       # unit tests
pixi run -e dev lint       # ruff
pixi run -e dev typecheck  # pyright
```

---

## Install

```toml
# pixi.toml
[pypi-dependencies]
aethon-rabbitmq = { version = "==0.1.0", extras = ["all"] }
```

Extras: `[sync]` (pika only), `[async]` (aio-pika only), `[all]` (both).

---

## Usage

```python
from aethon.rabbitmq import ConnectionConfig

# From URL directly
config = ConnectionConfig(url="amqp://user:pass@host:5672/vhost")

# From environment variable (raises ValueError if unset)
config = ConnectionConfig.from_env()  # reads RABBITMQ_URL
config = ConnectionConfig.from_env("CUSTOM_RMQ_URL")  # custom var name
```

---

## References

- HANDOFF-06: `brain/architecture/handoffs/HANDOFF-06-aethon-rabbitmq.md`
- Phase doc: `brain/architecture/epics/HANDOFF-06-phases.md`
