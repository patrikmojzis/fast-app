from unittest.mock import Mock

import pytest

from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor


@pytest.mark.asyncio
async def test_partial_heartbeats_preserve_worker_counts_until_replaced() -> None:
    farm = AsyncFarmSupervisor(verbose=False)
    farm.pending_processes.append(Mock(pid=123))
    await farm.handle_workers_heartbeat({
        "worker_id": "job",
        "pid": 123,
        "timestamp": 1,
        "active_tasks": 2,
        "task_success_count": 8,
        "task_failure_count": 1,
    })
    await farm.handle_workers_heartbeat({"worker_id": "job", "timestamp": 2})
    state = farm.workers["job"]
    assert state["last_heartbeat_timestamp"] == 2
    assert state["active_tasks"] == 2
    assert state["task_success_count"] == 8
    assert state["task_failure_count"] == 1

    await farm.handle_workers_heartbeat({
        "worker_id": "job", "active_tasks": 0, "task_success_count": 0, "task_failure_count": 0
    })
    assert state["active_tasks"] == 0
    assert state["task_success_count"] == 0
    assert state["task_failure_count"] == 0
