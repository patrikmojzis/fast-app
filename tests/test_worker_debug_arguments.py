import asyncio
import logging
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm.task import Task
from tests.test_async_farm_task import _payload_for


class Payload:
    def __repr__(self) -> str:
        raise RuntimeError("unexpected formatting")


async def process(value: Payload) -> bool:
    return isinstance(value, Payload)


@pytest.mark.asyncio
async def test_worker_does_not_format_arguments_for_disabled_debug(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    message = Mock(body=_payload_for(f"{__name__}.process", Payload()), headers={})
    message.ack = AsyncMock()
    finished = asyncio.Event()
    success = AsyncMock()

    async def done(task: Task) -> None:
        finished.set()

    task = Task(message, on_success=success, on_done=done)
    await task.run()
    await asyncio.wait_for(finished.wait(), timeout=1)
    success.assert_awaited_once_with(task, True)
    message.ack.assert_awaited_once()
