import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm.task import Task
from tests.test_async_farm_task import _payload_for


@pytest.mark.asyncio
@pytest.mark.parametrize("fails", [False, True])
async def test_worker_acknowledges_before_reporting_job_outcome(fails: bool) -> None:
    order: list[str] = []
    reported = asyncio.Event()
    error = ValueError("job failed")
    message = Mock(body=_payload_for("tests.test_async_farm_task._sync_ok", 21), headers={})
    message.ack = AsyncMock(side_effect=lambda: order.append("ack"))

    async def done(task: Task) -> None:
        order.append("done")

    async def report(task: Task, result: object) -> None:
        order.append(task.status)
        results.append(result)
        reported.set()

    results: list[object] = []
    task = Task(message, on_success=report, on_failure=report, on_done=done)
    if fails:
        task.func = Mock(side_effect=error)
    await task.run()
    await asyncio.wait_for(reported.wait(), timeout=1)

    message.ack.assert_awaited_once_with()
    assert order == ["ack", "done", "failure" if fails else "success"]
    assert results == [error if fails else 42]
