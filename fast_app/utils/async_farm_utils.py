import asyncio
import time
from multiprocessing import Process
from typing import Optional
import json
import logging
import math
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
    """Release partially initialized resources without masking the setup failure."""
    for resource in resources:
        if resource is not None:
            try:
                await resource.close()
            except Exception:
                logging.exception("Failed to close an Async Farm resource after setup")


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
    if payload.get("type") == "heartbeat":
        for key in ("timestamp", "start_timestamp"):
            value = payload.get(key)
            if value is None:
                continue
            try:
                timestamp = float(value)
            except (TypeError, ValueError, OverflowError):
                payload.pop(key)
                continue
            if isinstance(value, bool) or not math.isfinite(timestamp):
                payload.pop(key)
            else:
                payload[key] = timestamp
    return payload