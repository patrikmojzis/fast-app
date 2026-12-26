from unittest.mock import AsyncMock

import pytest

from fast_app.integrations.async_farm import publisher
from fast_app.integrations.async_farm.task import Task
from tests.test_async_farm_publisher import DummyConnection, DummyExchange


def render(template: str, *, notes: str) -> str:
    return template + notes


@pytest.mark.asyncio
@pytest.mark.parametrize("large_args", [False, True])
@pytest.mark.parametrize("large_kwargs", [False, True])
async def test_job_sections_round_trip_independently(
    monkeypatch: pytest.MonkeyPatch, large_args: bool, large_kwargs: bool,
) -> None:
    exchange = DummyExchange()
    connect = AsyncMock(return_value=DummyConnection(exchange))
    monkeypatch.setattr(publisher.aio_pika, "connect_robust", connect)
    monkeypatch.setenv("ASYNC_FARM_MAX_PAYLOAD_BYTES", "4096")
    template = "A" * (12000 if large_args else 1)
    notes = "B" * (12000 if large_kwargs else 1)

    await publisher._close_publisher_pools()
    try:
        await publisher.enqueue_callable(render, template, notes=notes)
        (message, _), = exchange.published
        task = Task(message)
        assert task.payload["args_compressed"] is large_args
        assert task.payload["kwargs_compressed"] is large_kwargs
        assert task.args == (template,)
        assert task.kwargs == {"notes": notes}
    finally:
        await publisher._close_publisher_pools()
