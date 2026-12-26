import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.core import scheduler


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [OSError, asyncio.CancelledError])
async def test_failed_scheduler_ping_releases_client_and_allows_retry(
    monkeypatch: pytest.MonkeyPatch, failure: type[BaseException],
) -> None:
    first, second = AsyncMock(), AsyncMock()
    first.ping.side_effect = failure("offline")
    first.aclose.side_effect = RuntimeError("close failed")
    monkeypatch.setattr(scheduler, "_redis", None)
    monkeypatch.setattr(scheduler.aioredis.Redis, "from_url", Mock(side_effect=[first, second]))

    with pytest.raises(failure, match="offline"):
        await scheduler._get_redis()

    first.aclose.assert_awaited_once_with()
    assert await scheduler._get_redis() is second
    assert await scheduler._get_redis() is second
    second.ping.assert_awaited_once_with()
    second.aclose.assert_not_awaited()


@pytest.mark.asyncio
async def test_scheduler_releases_disconnected_client_before_replacing_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stale, fresh = AsyncMock(), AsyncMock()
    stale.ping.side_effect = OSError("offline")
    monkeypatch.setattr(scheduler, "_redis", stale)
    monkeypatch.setattr(scheduler.aioredis.Redis, "from_url", Mock(return_value=fresh))
    sleep = AsyncMock(side_effect=asyncio.CancelledError)
    monkeypatch.setattr(scheduler.asyncio, "sleep", sleep)

    with pytest.raises(asyncio.CancelledError):
        await scheduler.run_scheduler([])

    stale.aclose.assert_awaited_once_with()
    assert await scheduler._get_redis() is fresh
    fresh.aclose.assert_not_awaited()


@pytest.mark.asyncio
async def test_scheduler_does_not_share_an_unchecked_client(monkeypatch: pytest.MonkeyPatch) -> None:
    slow, ready = AsyncMock(), AsyncMock()
    release = asyncio.Event()
    slow.ping.side_effect = release.wait
    monkeypatch.setattr(scheduler, "_redis", None)
    monkeypatch.setattr(scheduler.aioredis.Redis, "from_url", Mock(side_effect=[slow, ready]))

    pending = asyncio.create_task(scheduler._get_redis())
    await asyncio.sleep(0)
    try:
        assert await scheduler._get_redis() is ready
    finally:
        release.set()
        result = await pending

    assert result is ready
    slow.aclose.assert_awaited_once_with()
    ready.aclose.assert_not_awaited()
