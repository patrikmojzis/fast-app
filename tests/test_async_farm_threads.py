import asyncio
from unittest.mock import AsyncMock

import pytest

from fast_app.integrations.async_farm import supervisor, worker


@pytest.mark.asyncio
@pytest.mark.parametrize("role", ["supervisor", "worker"])
async def test_background_farm_does_not_install_process_signals(
    monkeypatch: pytest.MonkeyPatch, role: str,
) -> None:
    connection = AsyncMock()
    monkeypatch.setattr(worker.aio_pika, "connect_robust", AsyncMock(return_value=connection))

    async def start() -> None:
        if role == "supervisor":
            farm = supervisor.AsyncFarmSupervisor(verbose=False)
            farm.min_workers = 0
            monkeypatch.setattr(farm, "setup_connections", AsyncMock())
            for method in (
                "scaling_loop", "keep_alive_loop", "heartbeat_loop", "monitor_workers_heartbeat_loop",
            ):
                monkeypatch.setattr(farm, method, AsyncMock())
            await farm.run()
        else:
            instance = worker.AsyncFarmWorker(supervisor_id="farm")
            for method in (
                "setup_control", "setup_job_listener", "keep_alive_loop", "heartbeat_loop",
                "supervisor_watchdog_loop",
            ):
                monkeypatch.setattr(instance, method, AsyncMock())
            await instance.start()

    await asyncio.to_thread(lambda: asyncio.run(start()))
    connection.close.assert_awaited_once_with()
