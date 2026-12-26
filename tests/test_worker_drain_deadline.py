from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fast_app.integrations.async_farm import worker


@pytest.mark.asyncio
@pytest.mark.parametrize(("grace", "expected"), [(0.05, [0.05]), (0.25, [0.2, 0.05])])
async def test_worker_drain_sleeps_only_until_deadline(
    monkeypatch: pytest.MonkeyPatch, grace: float, expected: list[float],
) -> None:
    instance = worker.AsyncFarmWorker()
    instance.request_shutdown()
    instance.tasks = {Mock(soft_timeout_s=grace)}
    delays: list[float] = []

    async def tick(delay: float) -> None:
        delays.append(delay)
        assert len(delays) <= len(expected)

    clock = SimpleNamespace(time=lambda: sum(delays), monotonic=lambda: sum(delays))
    monkeypatch.setattr(worker, "time", clock)
    monkeypatch.setattr(worker, "asyncio", SimpleNamespace(sleep=tick))

    await instance.keep_alive_loop()

    assert delays == pytest.approx(expected)
    assert not instance.keep_alive
