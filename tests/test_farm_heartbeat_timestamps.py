import json
import time
from unittest.mock import Mock

import pytest

from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor
from fast_app.integrations.async_farm.worker import AsyncFarmWorker


@pytest.mark.asyncio
@pytest.mark.parametrize("value", ["unknown", "nan", True, {}, float("inf"), 10**400])
async def test_bad_heartbeat_times_use_existing_fallbacks(value: object) -> None:
    worker = AsyncFarmWorker(supervisor_id="farm")
    farm = AsyncFarmSupervisor(verbose=False)
    farm.pending_processes.append(Mock(pid=123))
    message = Mock(body=json.dumps({
        "type": "heartbeat", "supervisor_id": "farm", "worker_id": "job",
        "pid": 123, "timestamp": value, "start_timestamp": value,
    }).encode())

    before = time.time()
    await worker.on_control_message(message)
    await farm.on_control_message(message)
    state = farm.workers["job"]
    received = worker.last_supervisors_heartbeat_timestamp
    assert received is not None and before <= received <= time.time()
    last = state["last_heartbeat_timestamp"]
    assert last is not None and before <= last <= time.time()
    assert not state["start_timestamp"]


@pytest.mark.asyncio
@pytest.mark.parametrize("value", [123.25, "123.25"])
async def test_worker_keeps_finite_sender_time(value: object) -> None:
    worker = AsyncFarmWorker(supervisor_id="farm")
    await worker.on_control_message(Mock(body=json.dumps({
        "type": "heartbeat", "supervisor_id": "farm", "timestamp": value,
    }).encode()))
    received = worker.last_supervisors_heartbeat_timestamp
    assert received is not None and received + 7 == 130.25
