import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm import worker
from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor


@pytest.mark.asyncio
@pytest.mark.parametrize("role", ["worker", "supervisor"])
@pytest.mark.parametrize("failure", [OSError, asyncio.CancelledError])
async def test_failed_channel_close_still_disconnects(
    monkeypatch: pytest.MonkeyPatch, role: str, failure: type[BaseException],
) -> None:
    monkeypatch.setattr(asyncio.get_running_loop(), "add_signal_handler", Mock())
    connection = AsyncMock()
    monkeypatch.setattr(worker.aio_pika, "connect_robust", AsyncMock(return_value=connection))
    channel = AsyncMock()
    channel.close.side_effect = failure("close failed")
    jobs = AsyncMock()

    if role == "worker":
        instance = worker.AsyncFarmWorker()
        instance.control_channel = channel
        instance.jobs_channel = jobs
        jobs.close.side_effect = RuntimeError("secondary error")
        for method in ("setup_control", "setup_job_listener", "heartbeat_loop",
                       "keep_alive_loop", "supervisor_watchdog_loop"):
            monkeypatch.setattr(instance, method, AsyncMock())
        run = instance.start
    else:
        farm = AsyncFarmSupervisor(verbose=False)
        farm.min_workers = 0
        farm.channel = channel
        for method in ("setup_connections", "heartbeat_loop", "scaling_loop",
                       "keep_alive_loop", "monitor_workers_heartbeat_loop"):
            monkeypatch.setattr(farm, method, AsyncMock())
        run = farm.run

    with pytest.raises(failure, match="close failed"):
        await run()

    if role == "worker":
        jobs.close.assert_awaited_once_with()
    connection.close.assert_awaited_once_with()
