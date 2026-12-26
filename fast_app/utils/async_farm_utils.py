import asyncio
import time
from multiprocessing import Process
from typing import Optional
import json
import logging
from aio_pika import IncomingMessage
from aio_pika.abc import AbstractChannel, AbstractConnection
from dataclasses import dataclass

class AckGuard:
    def __init__(self, message: IncomingMessage):
        self.message = message
        self.acked: bool = False
        self._lock = asyncio.Lock()

    async def ack(self) -> None:
        async with self._lock:
            if self.acked:
                return

            await self.message.ack()
            self.acked = True


async def close_after_setup_failure(
    *resources: AbstractChannel | AbstractConnection | None,
) -> None:
    """Release remaining resources without masking an earlier failure."""
    for resource in resources:
        if resource is not None:
            try:
                await resource.close()
            except Exception:
                logging.exception("Failed to close an Async Farm resource during cleanup")


async def close_farm_resources(
    *resources: AbstractChannel | AbstractConnection | None,
) -> None:
    for index, resource in enumerate(resources):
        if resource is not None:
            try:
                await resource.close()
            except (Exception, asyncio.CancelledError):
                await close_after_setup_failure(*resources[index + 1:])
                raise


async def await_processes_death(processes: list[Process], grace_s: int = 2) -> None:
    deadline = time.monotonic() + grace_s
    while time.monotonic() < deadline and any(p.is_alive() for p in processes):
        await asyncio.sleep(0.2)

def decode_message(body: bytes) -> Optional[dict]:
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        payload = None

    if not isinstance(payload, dict):
        logging.warning("[decode_message] Invalid message body")
        return None
    return payload