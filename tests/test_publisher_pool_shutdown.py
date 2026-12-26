import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from fast_app.integrations.async_farm import publisher


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("channel_failure", "connection_failure"),
    [
        (RuntimeError("channel"), None),
        (asyncio.CancelledError(), None),
        (RuntimeError("channel"), OSError("connection")),
        (None, OSError("connection")),
    ],
)
async def test_pool_shutdown_preserves_first_failure(
    monkeypatch: pytest.MonkeyPatch,
    channel_failure: BaseException | None,
    connection_failure: BaseException | None,
) -> None:
    channels = SimpleNamespace(is_closed=False, close=AsyncMock(side_effect=channel_failure))
    connections = SimpleNamespace(is_closed=False, close=AsyncMock(side_effect=connection_failure))
    monkeypatch.setattr(publisher, "_channel_pool", channels)
    monkeypatch.setattr(publisher, "_connection_pool", connections)
    monkeypatch.setattr(publisher, "_pool_loop", asyncio.get_running_loop())

    first = channel_failure or connection_failure
    assert first is not None
    with pytest.raises(type(first)) as caught:
        await publisher._close_publisher_pools()

    assert caught.value is first
    channels.close.assert_awaited_once()
    connections.close.assert_awaited_once()
    assert publisher._connection_pool is None
    assert publisher._channel_pool is None
    assert publisher._pool_loop is None
