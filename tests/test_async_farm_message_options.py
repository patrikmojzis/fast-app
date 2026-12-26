from unittest.mock import AsyncMock

import pytest
from aio_pika import DeliveryMode

from fast_app.integrations.async_farm import publisher
from tests.test_async_farm_publisher import DummyConnection, DummyExchange


@pytest.mark.asyncio
@pytest.mark.parametrize("expiration", [0, 120])
async def test_message_keeps_headers_with_or_without_expiration(
    monkeypatch: pytest.MonkeyPatch, expiration: int,
) -> None:
    exchange = DummyExchange()
    connect = AsyncMock(return_value=DummyConnection(exchange))
    monkeypatch.setattr(publisher.aio_pika, "connect_robust", connect)
    await publisher._close_publisher_pools()
    try:
        headers = {"soft_timeout_s": 30}
        await publisher._publish_pickled({"args": ()}, expiration, headers)
        message, _ = exchange.published[0]
        assert message.delivery_mode == DeliveryMode.PERSISTENT
        assert message.headers == headers
        assert message.expiration == (expiration or None)
    finally:
        await publisher._close_publisher_pools()
