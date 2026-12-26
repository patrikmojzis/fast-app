from typing import assert_type
from unittest.mock import AsyncMock

import pytest
from aio_pika.abc import AbstractChannel

from fast_app.integrations.async_farm.worker import AsyncFarmWorker


@pytest.mark.asyncio
async def test_control_channel_is_the_channel_used_for_binding() -> None:
    worker = AsyncFarmWorker("supervisor")
    assert assert_type(worker.control_channel, AbstractChannel | None) is None
    assert assert_type(worker.jobs_consumer_tag, str | None) is None
    assert assert_type(worker.last_supervisors_heartbeat_timestamp, float | None) is None

    connection = AsyncMock()
    worker.connection = connection
    await worker.setup_control()

    channel = connection.channel.return_value
    assert worker.control_channel is channel
    queue = channel.declare_queue.return_value
    queue.bind.assert_awaited_once_with(worker.supervisor_to_workers_exchange)
    queue.consume.assert_awaited_once_with(worker.on_control_message, no_ack=True)
