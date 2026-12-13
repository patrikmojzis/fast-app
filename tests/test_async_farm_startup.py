import asyncio
from unittest.mock import AsyncMock

import pytest

from fast_app.integrations.async_farm import worker
from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor
from fast_app.integrations.async_farm.worker import AsyncFarmWorker


@pytest.mark.asyncio
@pytest.mark.parametrize("close_fails", [False, True])
@pytest.mark.parametrize("role", ["supervisor", "worker"])
@pytest.mark.parametrize("failure", [RuntimeError, asyncio.CancelledError])
async def test_failed_setup_closes_channel_and_connection(
    monkeypatch: pytest.MonkeyPatch,
    role: str,
    failure: type[BaseException],
    close_fails: bool,
) -> None:
    connection = AsyncMock()
    channel = connection.channel.return_value
    channel.declare_queue.side_effect = failure("setup stopped")
    if close_fails:
        channel.close.side_effect = OSError("channel already closed")
    monkeypatch.setattr(
        worker.aio_pika, "connect_robust", AsyncMock(return_value=connection)
    )

    with pytest.raises(failure, match="setup stopped"):
        if role == "supervisor":
            await AsyncFarmSupervisor(verbose=False).run()
        else:
            await AsyncFarmWorker().start()

    channel.close.assert_awaited_once_with()
    connection.close.assert_awaited_once_with()
