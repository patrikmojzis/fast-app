import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm import worker


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [asyncio.CancelledError, RuntimeError])
async def test_interrupted_job_start_does_not_leave_an_active_slot(
    monkeypatch: pytest.MonkeyPatch, failure: type[BaseException],
) -> None:
    instance = worker.AsyncFarmWorker()
    job = Mock(asyncio_task=None, run=AsyncMock())
    message = AsyncMock()
    monkeypatch.setattr(worker, "Task", Mock(return_value=job))
    monkeypatch.setattr(instance, "publish_start_task_event", AsyncMock(side_effect=failure))

    with pytest.raises(failure):
        await instance.on_job_message(message)

    assert job not in instance.tasks
    job.run.assert_not_awaited()
    message.ack.assert_not_awaited()
    message.nack.assert_not_awaited()
