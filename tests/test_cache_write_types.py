from typing import Any, Coroutine, assert_type
from unittest.mock import ANY, AsyncMock

import pytest

from fast_app import Cache


@pytest.mark.asyncio
async def test_cache_mutations_discard_redis_replies(monkeypatch: pytest.MonkeyPatch) -> None:
    redis = AsyncMock()
    monkeypatch.setattr("fast_app.core.cache.r", redis)

    write = assert_type(Cache.set("value", 3), Coroutine[Any, Any, None])
    delete = assert_type(Cache.delete("value"), Coroutine[Any, Any, None])
    flush = assert_type(Cache.flush(), Coroutine[Any, Any, None])
    await write
    await delete
    await flush

    redis.set.assert_awaited_once_with("value", ANY)
    redis.delete.assert_awaited_once_with("value")
    redis.flushdb.assert_awaited_once_with()
