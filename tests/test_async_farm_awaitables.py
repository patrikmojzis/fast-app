import asyncio
from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm.task import Task
from tests.test_async_farm_task import _payload_for


@pytest.mark.asyncio
async def test_worker_resolves_awaitable_before_acknowledging() -> None:
    events: list[str] = []
    finished = asyncio.Event()

    class Result:
        def __await__(self) -> Generator[Any, Any, int]:
            yield from asyncio.sleep(0).__await__()
            events.append("resolved")
            return 42

    async def ack() -> None:
        events.append("ack")

    async def success(task: Task, value: Any) -> None:
        events.append(f"result {value}")
        finished.set()

    message = Mock(body=_payload_for("tests.test_async_farm_task._sync_ok"), headers={})
    message.ack = AsyncMock(side_effect=ack)
    task = Task(message, on_success=success)
    task.func = Result

    await task.run()
    await asyncio.wait_for(finished.wait(), timeout=1)
    assert events == ["resolved", "ack", "result 42"]
