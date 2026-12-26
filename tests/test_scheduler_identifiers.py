import asyncio
from unittest.mock import AsyncMock

import pytest

from fast_app.core import scheduler
from tests.test_scheduler import MemoryRedis


@pytest.mark.asyncio
async def test_two_intervals_for_one_function_use_separate_locks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    redis = MemoryRedis()
    enqueue = AsyncMock()
    monkeypatch.setattr(scheduler, "_get_redis", AsyncMock(return_value=redis))
    monkeypatch.setattr(scheduler, "queue", enqueue)
    monkeypatch.setattr(scheduler.asyncio, "sleep", AsyncMock(side_effect=asyncio.CancelledError))

    async def refresh() -> None:
        pass

    with pytest.raises(asyncio.CancelledError):
        await scheduler.run_scheduler([
            {"run_every_s": 60, "function": refresh, "identifier": "refresh-minute"},
            {"run_every": "1h30m", "function": refresh, "identifier": "refresh-90m"},
        ])

    assert enqueue.await_count == 2
    assert "scheduler:lock:refresh-minute" in redis.keys
    assert "scheduler:lock:refresh-90m" in redis.keys
