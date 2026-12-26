import json
from unittest.mock import Mock

import pytest

from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_field", [
    {"type": ["failure_task"]},
    {"worker_id": ["job"]},
    {"task": ["error"]},
    {"task": "error"},
])
async def test_malformed_event_does_not_interrupt_task_logs(
    bad_field: dict, capsys: pytest.CaptureFixture[str],
) -> None:
    farm = AsyncFarmSupervisor()
    farm.pending_processes.append(Mock(pid=12))
    await farm.handle_workers_heartbeat({"pid": 12, "worker_id": "job"})
    event = {
        "type": "failure_task", "worker_id": "job",
        "task": {"func_path": "tasks.run", "logs": "failure details"},
    }

    await farm.on_control_message(Mock(body=json.dumps({**event, **bad_field}).encode()))
    assert capsys.readouterr().out == ""
    await farm.on_control_message(Mock(body=json.dumps(event).encode()))
    output = capsys.readouterr().out
    assert "failure_task" in output
    assert "tasks.run" in output
    assert "failure details" in output
