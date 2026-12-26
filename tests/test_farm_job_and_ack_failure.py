import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm.task import Task
from tests.test_async_farm_task import _payload_for


@pytest.mark.asyncio
@pytest.mark.parametrize("outcome", ["failure", "cancelled", "success"])
async def test_ack_error_keeps_the_job_error_visible(
    caplog: pytest.LogCaptureFixture, outcome: str,
) -> None:
    ack_error = ConnectionError("lost broker")
    job_error = ValueError("job failed")
    message = Mock(body=_payload_for("builtins.len"), headers={}, ack=AsyncMock(side_effect=ack_error))
    done = AsyncMock()
    task = Task(message, on_done=done)

    async def run() -> None:
        if outcome == "failure":
            raise job_error
        if outcome == "cancelled":
            raise asyncio.CancelledError

    completed = asyncio.create_task(run())
    await asyncio.wait({completed})
    with pytest.raises(ConnectionError) as raised:
        await task._on_asyncio_task_done(completed)

    assert raised.value is ack_error
    done.assert_awaited_once_with(task)
    message.ack.assert_awaited_once_with()
    errors = [record.exc_info[1] for record in caplog.records if record.exc_info]
    assert errors == ([job_error] if outcome == "failure" else [])
    if outcome == "failure":
        assert "builtins.len" in caplog.text
