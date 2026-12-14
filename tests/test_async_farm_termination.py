import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm import supervisor


@pytest.mark.asyncio
@pytest.mark.parametrize("reason", ["missed heartbeat", "idle"])
async def test_worker_updates_during_termination_are_respected(
    monkeypatch: pytest.MonkeyPatch, reason: str
) -> None:
    farm = supervisor.AsyncFarmSupervisor(verbose=False)
    farm.min_workers = 0
    farm.scale_down_batch_size = 2
    farm.jobs_queue = Mock()
    monkeypatch.setattr(farm, "_poll_queue_depth", AsyncMock(return_value=0))
    for pid, name in enumerate(["first", "second"], 1):
        farm.pending_processes.append(Mock(pid=pid))
        await farm.handle_workers_heartbeat(
            {"worker_id": name, "pid": pid, "timestamp": 1}
        )

    async def terminate(name: str) -> None:
        farm.workers.pop(name)
        if name == "first":
            await farm.handle_workers_heartbeat(
                {"worker_id": "second", "timestamp": time.time(), "active_tasks": 1}
            )

    async def end_tick(delay: float) -> None:
        farm.request_shutdown()

    monkeypatch.setattr(farm, "terminate_worker", terminate)
    monkeypatch.setattr(supervisor, "asyncio", SimpleNamespace(sleep=end_tick))
    if reason == "idle":
        await farm.scaling_loop()
    else:
        await farm.monitor_workers_heartbeat_loop()

    assert list(farm.workers) == ["second"]
