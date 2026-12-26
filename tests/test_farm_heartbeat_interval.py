import asyncio
import runpy
from unittest.mock import AsyncMock

import pytest

from fast_app.integrations.async_farm import worker
from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor


@pytest.mark.asyncio
@pytest.mark.parametrize(("setting", "delay"), [("0", 1), ("-2", 1), ("3", 3)])
async def test_heartbeat_publishers_sleep_between_messages(
    monkeypatch: pytest.MonkeyPatch, setting: str, delay: int,
) -> None:
    monkeypatch.setenv("HEARTBEAT_INTERVAL_S", setting)
    # The worker reads settings when its module loads. Leave the imported copy intact.
    worker_class = runpy.run_path(worker.__file__)["AsyncFarmWorker"]
    farm = AsyncFarmSupervisor(verbose=False)
    instance = worker_class(supervisor_id=farm.supervisor_id)
    sleep = AsyncMock(side_effect=asyncio.CancelledError)
    monkeypatch.setattr(asyncio, "sleep", sleep)

    for publisher in (farm, instance):
        publish = AsyncMock()
        monkeypatch.setattr(publisher, "publish_heartbeat", publish)
        with pytest.raises(asyncio.CancelledError):
            await publisher.heartbeat_loop()
        publish.assert_awaited_once_with()
    assert [call.args[0] for call in sleep.await_args_list] == [delay, delay]
