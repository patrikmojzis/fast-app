from unittest.mock import AsyncMock, call

import pytest

from fast_app.decorators.retry_decorator import retry


def test_retry_decorator_eventually_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    delays: list[float] = []
    monkeypatch.setattr("time.sleep", delays.append)
    calls = {"count": 0}

    @retry([ValueError], max_retries=2)
    def flaky() -> str:
        calls["count"] += 1
        if calls["count"] < 3:
            raise ValueError("fail")
        return "ok"

    assert flaky() == "ok"
    assert calls["count"] == 3
    assert delays == [1.0, 2.0]


@pytest.mark.asyncio
async def test_async_retry_stops_waiting_after_the_last_attempt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sleep = AsyncMock()
    monkeypatch.setattr("asyncio.sleep", sleep)
    calls = 0

    @retry([ValueError], max_retries=2, delay=0.25, backoff_multiplier=3)
    async def failing() -> None:
        nonlocal calls
        calls += 1
        raise ValueError("failed")

    with pytest.raises(ValueError, match="failed"):
        await failing()

    assert calls == 3
    assert sleep.await_args_list == [call(0.25), call(0.75)]
