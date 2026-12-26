from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor


@pytest.mark.asyncio
async def test_shutdown_stops_additional_heartbeat_terminations(monkeypatch: pytest.MonkeyPatch) -> None:
    farm = AsyncFarmSupervisor(verbose=False)
    farm.heartbeat_interval_s = 0
    for pid, name in enumerate(("first", "second"), 1):
        farm.pending_processes.append(Mock(pid=pid))
        await farm.handle_workers_heartbeat({"worker_id": name, "pid": pid, "timestamp": 1})

    async def terminate(name: str) -> None:
        farm.workers.pop(name)
        farm.request_shutdown()

    stop = AsyncMock(side_effect=terminate)
    monkeypatch.setattr(farm, "terminate_worker", stop)
    await farm.monitor_workers_heartbeat_loop()

    stop.assert_awaited_once_with("first")
    assert list(farm.workers) == ["second"]
