from unittest.mock import AsyncMock

import pytest

from fast_app.core.context import _ContextStore
from fast_app.integrations.async_farm import publisher
from fast_app.integrations.async_farm.task import Task
from tests.test_async_farm_publisher import DummyConnection, DummyExchange


def echo(text: str, *, label: str) -> str:
    return label + text


@pytest.mark.asyncio
async def test_publisher_requires_an_importable_function(monkeypatch: pytest.MonkeyPatch) -> None:
    publish = AsyncMock()
    monkeypatch.setattr(publisher, "_publish_pickled", publish)
    with pytest.raises(ValueError, match="top-level"):
        await publisher.enqueue_callable(lambda: None)
    publish.assert_not_awaited()


@pytest.mark.asyncio
async def test_compressed_job_restores_picklable_context(monkeypatch: pytest.MonkeyPatch) -> None:
    context = _ContextStore()
    context.set("locale", "sk")
    with pytest.warns(RuntimeWarning, match="not picklable"):
        context.set("callback", lambda: None)
    monkeypatch.setattr(publisher, "context", context)
    exchange = DummyExchange()
    connect = AsyncMock(return_value=DummyConnection(exchange))
    monkeypatch.setattr(publisher.aio_pika, "connect_robust", connect)
    await publisher._close_publisher_pools()
    text, label = "x" * 9000, "y" * 9000
    try:
        await publisher.enqueue_callable(echo, text, label=label)
        message, _ = exchange.published[0]
        task = Task(message)
        assert task.args == (text,)
        assert task.kwargs == {"label": label}
        assert task.context_snapshot == {"locale": "sk"}
    finally:
        await publisher._close_publisher_pools()
