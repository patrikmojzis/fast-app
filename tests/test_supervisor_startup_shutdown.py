import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm import supervisor


@pytest.mark.asyncio
@pytest.mark.parametrize("stop_during_setup", [True, False])
async def test_stop_request_prevents_more_baseline_launches(
    monkeypatch: pytest.MonkeyPatch, stop_during_setup: bool,
) -> None:
    farm = supervisor.AsyncFarmSupervisor(verbose=False)
    farm.min_workers = 3
    connection = AsyncMock()
    monkeypatch.setattr(supervisor.aio_pika, "connect_robust", AsyncMock(return_value=connection))
    monkeypatch.setattr(asyncio.get_running_loop(), "add_signal_handler", Mock())

    async def setup() -> None:
        farm.jobs_queue = Mock()
        if stop_during_setup:
            farm.request_shutdown()

    monkeypatch.setattr(farm, "setup_connections", setup)
    spawn = AsyncMock(side_effect=farm.request_shutdown)
    monkeypatch.setattr(farm, "spawn_worker", spawn)
    await farm.run()

    assert spawn.await_count == (0 if stop_during_setup else 1)
    connection.close.assert_awaited_once()
