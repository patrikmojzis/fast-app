from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from fast_app.integrations.async_farm import worker


@pytest.mark.asyncio
async def test_exclusive_control_queues_distinguish_workers_started_together(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(worker, "time", SimpleNamespace(time=lambda: 12345))
    names: list[str] = []
    for supervisor in ("first", "second"):
        instance = worker.AsyncFarmWorker(supervisor_id=supervisor)
        connection = AsyncMock()
        instance.connection = connection
        await instance.setup_control()

        channel = connection.channel.return_value
        declared = channel.declare_queue.await_args
        assert declared is not None
        name = declared.args[0]
        assert name.startswith(f"async_farm.control.worker.{instance.worker_id}")
        assert declared.kwargs == {"exclusive": True, "auto_delete": True}
        channel.declare_queue.return_value.bind.assert_awaited_once_with(
            instance.supervisor_to_workers_exchange
        )
        names.append(name)

    assert names[0] != names[1]
