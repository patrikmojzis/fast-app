from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm import supervisor


@pytest.mark.asyncio
@pytest.mark.parametrize("shutdown", [False, True])
async def test_scale_down_rechecks_the_batch_after_each_wait(
    monkeypatch: pytest.MonkeyPatch, shutdown: bool,
) -> None:
    farm = supervisor.AsyncFarmSupervisor(verbose=False)
    farm.min_workers = 1
    farm.scale_down_batch_size = 2
    farm.jobs_queue = Mock()
    monkeypatch.setattr(farm, "_poll_queue_depth", AsyncMock(return_value=0))
    for pid, name in enumerate(("first", "second", "third"), 1):
        farm.pending_processes.append(Mock(pid=pid))
        await farm.handle_workers_heartbeat({"worker_id": name, "pid": pid})

    stopped: list[str] = []

    async def terminate(name: str) -> None:
        stopped.append(name)
        farm._forget_worker(name)
        if shutdown:
            farm.request_shutdown()
        else:
            farm._forget_worker("third")

    async def end_tick(delay: float) -> None:
        farm.request_shutdown()

    monkeypatch.setattr(farm, "terminate_worker", terminate)
    monkeypatch.setattr(supervisor, "asyncio", SimpleNamespace(sleep=end_tick))
    await farm.scaling_loop()
    assert stopped == ["first"]
    assert "second" in farm.workers
