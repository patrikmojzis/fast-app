import json
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor


@pytest.mark.asyncio
async def test_late_snapshot_does_not_restore_a_forgotten_worker() -> None:
    supervisor = AsyncFarmSupervisor(verbose=False)
    worker_id = "worker-1"
    supervisor.workers[worker_id] = Mock()
    tasks = [{"func_path": "app.tasks.example"}]
    body = json.dumps(
        {"type": "tasks_snapshot", "worker_id": worker_id, "tasks": tasks}
    ).encode()
    message = Mock(body=body)

    await supervisor.on_control_message(message)
    assert supervisor.tasks_snapshots[worker_id] == tasks

    supervisor._forget_worker(worker_id)
    await supervisor.on_control_message(message)
    assert worker_id not in supervisor.tasks_snapshots


@pytest.mark.asyncio
async def test_snapshot_refresh_ignores_out_of_order_replies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    supervisor = AsyncFarmSupervisor(verbose=False)
    supervisor.workers["one"] = Mock()
    monkeypatch.setattr(supervisor, "publish_to_workers", AsyncMock())

    async def reply(request_id: str | None, name: str) -> None:
        body = json.dumps({
            "type": "tasks_snapshot",
            "worker_id": "one",
            "request_id": request_id,
            "tasks": [{"func_path": name}],
        }).encode()
        await supervisor.on_control_message(Mock(body=body))

    first = await supervisor.request_tasks_snapshot()
    await reply(first, "old")
    second = await supervisor.request_tasks_snapshot()
    assert supervisor.tasks_snapshots == {}

    await reply(second, "current")
    await reply(first, "late")
    assert supervisor.tasks_snapshots["one"] == [{"func_path": "current"}]

    await supervisor.request_tasks_snapshot()
    await reply(None, "legacy")
    assert supervisor.tasks_snapshots["one"] == [{"func_path": "legacy"}]
