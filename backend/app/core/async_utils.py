"""Safe async task spawning for mixed sync/async contexts.

FastAPI executes `def` endpoints in threadpool threads with no running event
loop, so `asyncio.create_task(...)` would raise RuntimeError. `safe_spawn`
uses the running loop when present and otherwise runs the coroutine on a
daemon thread with its own loop, so fire-and-forget fan-out never crashes the
caller (telemetry ingest, alerts, notifications).
"""
import asyncio
import threading
from typing import Awaitable, Callable


def safe_spawn(coro_factory: Callable[[], Awaitable[None]]) -> None:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        threading.Thread(target=lambda: asyncio.run(coro_factory()), daemon=True).start()
    else:
        asyncio.create_task(coro_factory())
