from typing import assert_type

import pytest

from fast_app.core.cache import Cache
from tests.test_cache_security import FakeAsyncRedis


@pytest.mark.asyncio
async def test_remember_preserves_resolved_callback_types(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("fast_app.core.cache.r", FakeAsyncRedis())

    async def labels() -> list[str]:
        return ["one"]

    count = await Cache.remember("count", lambda: 5)
    result = await Cache.remember("labels", labels, expire_in_m=1)
    hit = await Cache.remember("labels", labels)

    assert_type(count, int)
    assert_type(result, list[str])
    assert_type(hit, list[str])
    assert count == 5
    assert result == hit == ["one"]
