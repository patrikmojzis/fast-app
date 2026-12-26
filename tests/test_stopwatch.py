import asyncio
import logging
import time

import pytest

from fast_app import Stopwatch
from fast_app.decorators.stopwatch_decorator import stopwatch


def test_stopwatch_measures_time():
    with Stopwatch() as sw:
        time.sleep(0.05)
    assert sw.stop() >= 0.05


def test_stopwatch_decorator_returns_result(capsys: pytest.CaptureFixture[str]) -> None:
    @stopwatch
    def add_one(value: int) -> int:
        return value + 1

    assert add_one(41) == 42
    assert "Time taken" in capsys.readouterr().out


@pytest.mark.asyncio
async def test_stopwatch_logs_after_async_failure(
    caplog: pytest.LogCaptureFixture,
) -> None:
    logger = logging.getLogger("test.timer")

    @stopwatch(logger=logger)
    async def fail() -> None:
        await asyncio.sleep(0)
        assert not caplog.records
        raise ValueError("expected")

    with caplog.at_level(logging.INFO, logger=logger.name):
        with pytest.raises(ValueError, match="expected"):
            await fail()

    assert [record.name for record in caplog.records] == [logger.name]


@pytest.mark.asyncio
async def test_stopwatch_times_async_callable_instances(
    capsys: pytest.CaptureFixture[str],
) -> None:
    class Task:
        async def __call__(self, value: str) -> str:
            await asyncio.sleep(0)
            assert "Time taken" not in capsys.readouterr().out
            return value

    timed = stopwatch(Task())
    assert await timed("done") == "done"
    assert capsys.readouterr().out.count("Time taken") == 1
