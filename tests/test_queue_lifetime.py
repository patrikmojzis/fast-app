import asyncio
import gc
import weakref
from typing import Any

import pytest

from fast_app.core.queue import queue


@pytest.mark.asyncio
async def test_queue_keeps_a_suspended_job_until_it_finishes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("QUEUE_DRIVER", "sync")
    ready = asyncio.Event()
    finished = asyncio.Event()
    waiters: list[weakref.ReferenceType[asyncio.Future[None]]] = []

    jobs: list[weakref.ReferenceType[asyncio.Task[Any]]] = []

    async def job() -> None:
        task = asyncio.current_task()
        assert task is not None
        jobs.append(weakref.ref(task))
        waiter: asyncio.Future[None] = asyncio.get_running_loop().create_future()
        waiters.append(weakref.ref(waiter))
        ready.set()
        await waiter
        finished.set()

    await queue(job)
    await asyncio.wait_for(ready.wait(), timeout=1)
    gc.collect()
    waiter = waiters[0]()
    assert waiter is not None
    waiter.set_result(None)
    del waiter
    await asyncio.wait_for(finished.wait(), timeout=1)
    await asyncio.sleep(0)
    gc.collect()
    assert waiters[0]() is None
    assert jobs[0]() is None
