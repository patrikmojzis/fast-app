import asyncio
import gc
import weakref
from typing import Any

import pytest
from bson import ObjectId

from fast_app.contracts.model import Model
from fast_app.core.model_batch_cache import ModelBatchCache


@pytest.mark.asyncio
async def test_batch_keeps_a_suspended_fetch_alive_until_it_returns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    started = asyncio.Event()
    waiters: list[weakref.ReferenceType[asyncio.Future[None]]] = []

    async def find(query: dict[str, Any]) -> list[Model]:
        waiter: asyncio.Future[None] = asyncio.get_running_loop().create_future()
        waiters.append(weakref.ref(waiter))
        started.set()
        await waiter
        return []

    monkeypatch.setattr(Model, "find", staticmethod(find))
    with ModelBatchCache._request_scope():
        reader = asyncio.create_task(ModelBatchCache.load(Model, ObjectId()))
        try:
            await asyncio.wait_for(started.wait(), timeout=1)
            gc.collect()
            waiter = waiters[0]()
            assert waiter is not None
            waiter.set_result(None)
            del waiter
            assert await asyncio.wait_for(reader, timeout=1) is None
            await asyncio.sleep(0)
            gc.collect()
            assert waiters[0]() is None
        finally:
            reader.cancel()
            await asyncio.gather(reader, return_exceptions=True)
