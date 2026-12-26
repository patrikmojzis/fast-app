import asyncio
import gc
import weakref
from typing import Any
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm.task import Task
from tests.test_async_farm_task import _payload_for


@pytest.mark.asyncio
async def test_worker_keeps_suspended_result_processing_alive() -> None:
    started = asyncio.Event()
    finished = asyncio.Event()
    waiters: list[weakref.ReferenceType[asyncio.Future[None]]] = []
    finalizers: list[weakref.ReferenceType[asyncio.Task[Any]]] = []

    async def success(task: Task, result: int) -> None:
        current = asyncio.current_task()
        assert current is not None
        finalizers.append(weakref.ref(current))
        future: asyncio.Future[None] = asyncio.get_running_loop().create_future()
        waiters.append(weakref.ref(future))
        started.set()
        await future
        finished.set()

    message = Mock(body=_payload_for("tests.test_async_farm_task._async_ok", 1), headers={})
    message.ack = AsyncMock()
    task = Task(message, on_success=success)
    await task.run()
    await asyncio.wait_for(started.wait(), timeout=1)
    gc.collect()

    waiter = waiters[0]()
    assert waiter is not None
    waiter.set_result(None)
    del waiter
    await asyncio.wait_for(finished.wait(), timeout=1)
    await asyncio.sleep(0)
    gc.collect()
    assert finalizers[0]() is None
    message.ack.assert_awaited_once()
