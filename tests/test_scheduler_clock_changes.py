import asyncio
from datetime import datetime, timezone, tzinfo
from unittest.mock import AsyncMock

import pytest

from fast_app.core import scheduler
from tests.test_scheduler import MemoryRedis


def test_spring_gap_has_no_local_0230() -> None:
    cron = scheduler._parse_cron_schedule("30 2 * * *", "Europe/Prague")
    for minute in range(3 * 60):
        instant = datetime(2026, 3, 29, minute // 60, minute % 60, tzinfo=timezone.utc)
        matched, _ = scheduler._cron_matches(cron, instant)
        assert not matched


@pytest.mark.asyncio
async def test_repeated_local_minute_gets_distinct_locks(monkeypatch: pytest.MonkeyPatch) -> None:
    times = iter(datetime(2026, 10, 25, hour, 30, tzinfo=timezone.utc) for hour in (0, 1))
    redis = MemoryRedis()
    enqueue = AsyncMock()

    def now(tz: tzinfo | None = None) -> datetime:
        if tz is not None:
            return next(times)
        return datetime(2026, 10, 25, tzinfo=timezone.utc)

    async def job() -> None:
        pass

    monkeypatch.setattr(scheduler, "now", now)
    monkeypatch.setattr(scheduler, "_get_redis", AsyncMock(return_value=redis))
    monkeypatch.setattr(scheduler, "queue", enqueue)
    monkeypatch.setattr(scheduler.asyncio, "sleep", AsyncMock(side_effect=[None, asyncio.CancelledError()]))
    with pytest.raises(asyncio.CancelledError):
        await scheduler.run_scheduler([{
            "function": job, "identifier": "clock", "cron": "30 2 * * *", "timezone": "Europe/Prague",
        }])

    assert enqueue.await_count == 2
    assert "scheduler:lock:clock:cron:202610250230:+0200" in redis.keys
    assert "scheduler:lock:clock:cron:202610250230:+0100" in redis.keys
