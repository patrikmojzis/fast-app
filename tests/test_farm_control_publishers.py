import json
from unittest.mock import AsyncMock

import aio_pika
import pytest

from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor
from fast_app.integrations.async_farm.worker import AsyncFarmWorker


@pytest.mark.asyncio
async def test_control_publishers_send_encoded_messages_with_their_routing_keys() -> None:
    farm = AsyncFarmSupervisor(verbose=False)
    worker = AsyncFarmWorker(supervisor_id="farm")
    to_workers = AsyncMock()
    to_supervisor = AsyncMock()
    farm.supervisor_to_workers_exchange = to_workers
    worker.worker_to_supervisor_exchange = to_supervisor
    payload = {"type": "heartbeat", "name": "čítač"}
    expected = json.dumps(payload).encode("utf-8")

    await farm.publish_to_workers(payload=payload)
    await worker.publish_to_supervisor(body=payload)

    to_workers.publish.assert_awaited_once()
    outgoing = to_workers.publish.await_args
    assert outgoing.args[0].body == expected
    assert outgoing.kwargs == {"routing_key": ""}
    to_supervisor.publish.assert_awaited_once()
    incoming = to_supervisor.publish.await_args
    assert incoming.args[0].body == expected
    assert incoming.args[0].delivery_mode == aio_pika.DeliveryMode.PERSISTENT
    assert incoming.kwargs == {"routing_key": "supervisor.farm"}
