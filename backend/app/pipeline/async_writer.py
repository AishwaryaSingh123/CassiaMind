"""Async write pipeline for CaissaMinds live-game loop.

Uses an ``asyncio.Queue`` as a lightweight, in-process message bus to decouple
WebSocket move handlers from slow database writes.

Architecture
------------
The live WebSocket handler calls ``enqueue_write()`` (non-blocking, O(1)).
A long-running ``drain_loop()`` coroutine consumes the queue and performs the
actual DB / Neo4j writes without blocking any WebSocket message handling.

Kafka Migration Path
--------------------
To replace this queue with Apache Kafka:
1. Add ``aiokafka>=0.10`` to requirements.txt.
2. Replace ``asyncio.Queue`` with ``aiokafka.AIOKafkaProducer``.
3. Replace ``drain_loop`` with ``aiokafka.AIOKafkaConsumer`` running in a
   dedicated asyncio task or separate worker process.
4. Update ``docker-compose.yml`` to include a Kafka + ZooKeeper (or
   Kafka KRaft) service.
The rest of the application code does not need to change.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Awaitable, Callable

logger = logging.getLogger(__name__)

WriteHandler = Callable[[dict[str, Any]], Awaitable[None]]

# Module-level queue; initialised once at startup by ``start_drain_loop()``.
_write_queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=10_000)
_drain_task: asyncio.Task | None = None


async def enqueue_write(payload: dict[str, Any]) -> None:
    """Push *payload* onto the async write queue (non-blocking).

    If the queue is at capacity, the oldest item is discarded with a warning
    rather than blocking the caller (back-pressure prevention for bullet games).
    """
    try:
        _write_queue.put_nowait(payload)
    except asyncio.QueueFull:
        logger.warning(
            "Write queue full (%d items); discarding oldest item.", _write_queue.maxsize
        )
        _write_queue.get_nowait()  # discard head
        _write_queue.put_nowait(payload)


async def drain_loop(handler: WriteHandler, *, batch_size: int = 50) -> None:
    """Continuously drain the queue, calling *handler* for each payload.

    This coroutine is designed to run as a persistent ``asyncio.Task``.
    It processes up to *batch_size* items per iteration, then yields to
    the event loop.

    Args:
        handler:    Async callable invoked with each dequeued payload.
        batch_size: Max items to process before yielding (default 50).
    """
    logger.info("Async write drain_loop started.")
    while True:
        processed = 0
        while not _write_queue.empty() and processed < batch_size:
            payload = await _write_queue.get()
            try:
                await handler(payload)
            except Exception as exc:
                logger.error("Write handler error for payload=%s: %s", payload, exc)
            finally:
                _write_queue.task_done()
            processed += 1
        await asyncio.sleep(0.01)  # 10 ms yield between batches


async def start_drain_loop(handler: WriteHandler) -> asyncio.Task:
    """Create and return the background drain task.

    Call once during application startup; store the returned task so it can
    be cancelled on shutdown.
    """
    global _drain_task
    _drain_task = asyncio.create_task(drain_loop(handler), name="write-drain")
    return _drain_task


async def stop_drain_loop() -> None:
    """Cancel the drain task and wait for it to finish."""
    global _drain_task
    if _drain_task and not _drain_task.done():
        _drain_task.cancel()
        try:
            await _drain_task
        except asyncio.CancelledError:
            pass
    _drain_task = None
    logger.info("Async write drain_loop stopped.")


def queue_size() -> int:
    """Return the current number of pending write items (for monitoring)."""
    return _write_queue.qsize()
