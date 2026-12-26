import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.utils import versioned_cache


@pytest.mark.asyncio
async def test_concurrent_reads_after_loop_change_share_the_replacement(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    old = AsyncMock()
    started = asyncio.Event()
    release = asyncio.Event()

    async def close() -> None:
        started.set()
        await release.wait()

    old.aclose.side_effect = close
    create = Mock(side_effect=[AsyncMock(), AsyncMock()])
    monkeypatch.setattr(versioned_cache, "_aredis", old)
    monkeypatch.setattr(versioned_cache, "_aredis_loop", Mock())
    monkeypatch.setattr(versioned_cache.aioredis.Redis, "from_url", create)

    first = asyncio.create_task(versioned_cache._get_async_redis())
    await asyncio.wait_for(started.wait(), timeout=1)
    second = asyncio.create_task(versioned_cache._get_async_redis())
    await asyncio.sleep(0)
    release.set()

    left, right = await asyncio.gather(first, second)
    assert left is right
    assert await versioned_cache._get_async_redis() is left
    create.assert_called_once()
    old.aclose.assert_awaited_once_with()
