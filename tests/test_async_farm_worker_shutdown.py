from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fast_app.integrations.async_farm import worker


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("timeouts", "expected"), [([None], 3), ([None, 5], 5), ([None, 1], 3), ([2, 1], 2)]
)
async def test_worker_drains_jobs_without_a_soft_timeout(
    monkeypatch: pytest.MonkeyPatch, timeouts: list[int | None], expected: int
) -> None:
    instance = worker.AsyncFarmWorker()
    instance.request_shutdown()
    instance.tasks = {Mock(soft_timeout_s=value) for value in timeouts}
    elapsed = 0

    async def tick(delay: float) -> None:
        nonlocal elapsed
        elapsed += 1

    monkeypatch.setattr(worker, "WORKER_SHUTDOWN_GRACE_S", 3)
    clock = SimpleNamespace(time=lambda: elapsed, monotonic=lambda: elapsed)
    monkeypatch.setattr(worker, "time", clock)
    monkeypatch.setattr(worker, "asyncio", SimpleNamespace(sleep=tick))

    await instance.keep_alive_loop()

    assert elapsed == expected
    assert not instance.keep_alive


@pytest.mark.asyncio
async def test_wall_clock_jump_does_not_skip_drain_grace(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    instance = worker.AsyncFarmWorker()
    instance.request_shutdown()
    instance.tasks = {Mock(soft_timeout_s=3)}
    elapsed = 0

    async def tick(delay: float) -> None:
        nonlocal elapsed
        elapsed += 1
        assert elapsed <= 3

    clock = SimpleNamespace(time=lambda: elapsed * 600, monotonic=lambda: elapsed)
    monkeypatch.setattr(worker, "time", clock)
    monkeypatch.setattr(worker, "asyncio", SimpleNamespace(sleep=tick))

    await instance.keep_alive_loop()
    assert elapsed == 3
