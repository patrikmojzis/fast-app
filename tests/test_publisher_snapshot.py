from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest

from fast_app.integrations.async_farm import publisher
from fast_app.integrations.async_farm.task import Task
from tests.test_async_farm_publisher import DummyConnection, DummyExchange, sample


@pytest.mark.asyncio
async def test_publication_uses_the_size_checked_snapshot(monkeypatch: pytest.MonkeyPatch) -> None:
    exchange = DummyExchange()
    tags = ["initial"]
    context = SimpleNamespace(snapshot=lambda **kwargs: {"tags": tags})
    monkeypatch.setattr(publisher, "context", context)

    async def connect(*args: Any, **kwargs: Any) -> DummyConnection:
        tags.append("later")
        return DummyConnection(exchange)

    monkeypatch.setattr(publisher.aio_pika, "connect_robust", connect)
    await publisher._close_publisher_pools()
    try:
        await publisher.enqueue_callable(sample, 41)
        message, _ = exchange.published[0]
        task = Task(message)
        assert task.context_snapshot == {"tags": ["initial"]}
        assert task.args == (41,)
    finally:
        await publisher._close_publisher_pools()


@pytest.mark.asyncio
async def test_oversized_job_is_rejected_before_connection_setup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pools = AsyncMock()
    monkeypatch.setattr(publisher, "_ensure_pools", pools)
    monkeypatch.setenv("ASYNC_FARM_MAX_PAYLOAD_BYTES", "1")
    with pytest.raises(ValueError, match="payload too large"):
        await publisher.enqueue_callable(sample, 1)
    pools.assert_not_awaited()
