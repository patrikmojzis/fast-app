import json
from unittest.mock import Mock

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
