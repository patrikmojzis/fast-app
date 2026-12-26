import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm.task import Task
from tests.test_async_farm_task import _payload_for


@pytest.mark.asyncio
async def test_soft_timeout_still_cancels_the_wrapper_when_notification_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    message = Mock(body=_payload_for("builtins.len"), headers={"soft_timeout_s": 1})
    notify = AsyncMock(side_effect=RuntimeError("notification failed"))
    task = Task(message, on_soft_timeout=notify)
    job = asyncio.create_task(asyncio.Event().wait())
    task.asyncio_task = job
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())

    try:
        task._start_timeouts()
        assert task.soft_t is not None
        with pytest.raises(RuntimeError, match="notification failed"):
            await task.soft_t
        notify.assert_awaited_once_with(task)
        assert task.status == "soft_timeout"
        assert job.cancelling() or job.cancelled()
    finally:
        job.cancel()
        await asyncio.gather(job, return_exceptions=True)
