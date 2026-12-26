import logging
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm import task as task_module
from tests.test_async_farm_task import _payload_for


@pytest.mark.asyncio
async def test_worker_preserves_job_import_error_and_finishes_once(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture,
) -> None:
    cause = ModuleNotFoundError("missing example dependency")
    monkeypatch.setattr(task_module, "import_from_path", Mock(side_effect=cause))
    message = Mock(body=_payload_for("reports.daily", 123), headers={}, ack=AsyncMock())
    done = AsyncMock()

    with caplog.at_level(logging.ERROR):
        job = task_module.Task(message, on_done=done)
        await job.run()

    errors = [record for record in caplog.records if "reports.daily" in record.getMessage()]
    assert len(errors) == 1
    assert errors[0].exc_info and errors[0].exc_info[1] is cause
    message.ack.assert_awaited_once_with()
    done.assert_awaited_once_with(job)


@pytest.mark.asyncio
async def test_worker_runs_a_callable_with_a_false_truth_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Job:
        def __bool__(self) -> bool:
            return False

        async def __call__(self) -> int:
            return 42

    monkeypatch.setattr(task_module, "import_from_path", lambda name: Job())
    message = Mock(body=_payload_for("reports.daily"), headers={}, ack=AsyncMock())
    job = task_module.Task(message)
    await job.run()

    assert job.asyncio_task is not None
    assert await job.asyncio_task == 42
