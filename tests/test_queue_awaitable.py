import asyncio
from collections.abc import Generator
from typing import Any

import pytest

from fast_app import queue


@pytest.mark.asyncio
async def test_sync_queue_starts_a_custom_awaitable_once(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUEUE_DRIVER", "sync")
    calls: list[str] = []

    class Delivery:
        def __await__(self) -> Generator[Any, None, None]:
            calls.append("started")
            return asyncio.sleep(0).__await__()

    await queue(Delivery)
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    assert calls == ["started"]


@pytest.mark.asyncio
async def test_sync_queue_leaves_owned_futures_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUEUE_DRIVER", "sync")
    result: asyncio.Future[int] = asyncio.get_running_loop().create_future()
    before = asyncio.all_tasks()
    await queue(lambda: result)
    assert asyncio.all_tasks() == before
    result.set_result(42)
    assert await result == 42
