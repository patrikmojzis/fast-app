import asyncio
import gc
from typing import Any

import pytest
from bson import ObjectId

from fast_app import Model, ModelBatchCache


@pytest.mark.asyncio
@pytest.mark.parametrize("another_reader", [False, True])
async def test_failed_fetch_after_first_reader_cancels(another_reader: bool) -> None:
    started = asyncio.Event()
    release = asyncio.Event()
    finished = asyncio.Event()

    class Item(Model):
        @classmethod
        async def find(cls, query: dict[str, Any], **kwargs: Any) -> list["Item"]:
            started.set()
            await release.wait()
            finished.set()
            raise ConnectionError("lookup failed")

    loop = asyncio.get_running_loop()
    previous = loop.get_exception_handler()
    errors: list[str] = []
    loop.set_exception_handler(lambda loop, context: errors.append(context["message"]))
    try:
        with ModelBatchCache._request_scope():
            key = ObjectId()
            first = asyncio.create_task(Item.find_by_id(key))
            await started.wait()
            other = asyncio.create_task(Item.find_by_id(key)) if another_reader else None
            first.cancel()
            with pytest.raises(asyncio.CancelledError):
                await first
            del first
            release.set()
            await finished.wait()
            if other is not None:
                with pytest.raises(ConnectionError, match="lookup failed"):
                    await other
            await asyncio.sleep(0)
        gc.collect()
        assert errors == []
    finally:
        loop.set_exception_handler(previous)
