from typing import assert_type
from unittest.mock import AsyncMock

import pytest
from aio_pika import abc

from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor


@pytest.mark.asyncio
async def test_supervisor_exposes_the_broker_interfaces() -> None:
    farm = AsyncFarmSupervisor(verbose=False)
    assert assert_type(farm.connection, abc.AbstractRobustConnection | None) is None
    assert assert_type(farm.channel, abc.AbstractChannel | None) is None
    assert assert_type(farm.jobs_queue, abc.AbstractQueue | None) is None
    assert assert_type(farm.supervisor_queue, abc.AbstractQueue | None) is None
    assert assert_type(farm.worker_to_supervisor_exchange, abc.AbstractExchange | None) is None
    assert assert_type(farm.supervisor_to_workers_exchange, abc.AbstractExchange | None) is None

    with pytest.raises(AttributeError):
        await farm.setup_connections()
    await farm.publish_to_workers({"type": "heartbeat"})

    connection = AsyncMock()
    farm.connection = connection
    await farm.setup_connections()

    channel = connection.channel.return_value
    assert farm.channel is channel
    queue = channel.declare_queue.return_value
    queue.bind.assert_awaited_once_with(
        farm.worker_to_supervisor_exchange, routing_key=f"supervisor.{farm.supervisor_id}"
    )
    queue.consume.assert_awaited_once_with(farm.on_control_message, no_ack=True)
