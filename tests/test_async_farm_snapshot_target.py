import json
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor
from fast_app.integrations.async_farm.worker import AsyncFarmWorker


@pytest.mark.asyncio
async def test_snapshot_is_requested_only_from_the_owning_workers(monkeypatch: pytest.MonkeyPatch) -> None:
    supervisor = AsyncFarmSupervisor(verbose=False)
    publish = AsyncMock()
    monkeypatch.setattr(supervisor, "publish_to_workers", publish)
    request_id = await supervisor.request_tasks_snapshot()
    assert publish.await_args is not None
    request = publish.await_args.args[0]

    for owner in (supervisor.supervisor_id, "another-supervisor"):
        worker = AsyncFarmWorker(owner)
        reply = AsyncMock()
        monkeypatch.setattr(worker, "publish_tasks_snapshot", reply)
        await worker.on_control_message(Mock(body=json.dumps(request).encode()))
        if owner == supervisor.supervisor_id:
            reply.assert_awaited_once_with(request_id)
        else:
            reply.assert_not_awaited()


@pytest.mark.asyncio
async def test_legacy_snapshot_request_still_works(monkeypatch: pytest.MonkeyPatch) -> None:
    worker = AsyncFarmWorker("worker-owner")
    reply = AsyncMock()
    monkeypatch.setattr(worker, "publish_tasks_snapshot", reply)
    await worker.on_control_message(Mock(body=b'{"type":"tasks_snapshot_request","request_id":"old"}'))
    reply.assert_awaited_once_with("old")
