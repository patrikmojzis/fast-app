from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from fast_app.integrations.async_farm import supervisor


@pytest.mark.asyncio
async def test_supervisor_ids_are_unique_with_identical_pids_and_start_times(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(supervisor, "time", SimpleNamespace(time=lambda: 12345))
    first = supervisor.AsyncFarmSupervisor(verbose=False)
    second = supervisor.AsyncFarmSupervisor(verbose=False)
    assert first.supervisor_id != second.supervisor_id

    for instance in (first, second):
        publish = AsyncMock()
        monkeypatch.setattr(instance, "publish_to_workers", publish)
        await instance.publish_heartbeat()
        assert publish.await_args is not None
        assert publish.await_args.args[0]["supervisor_id"] == instance.supervisor_id
