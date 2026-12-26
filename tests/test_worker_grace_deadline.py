from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fast_app.utils import async_farm_utils


@pytest.mark.asyncio
async def test_last_poll_is_limited_by_remaining_time(monkeypatch: pytest.MonkeyPatch) -> None:
    elapsed = 0.0
    delays: list[float] = []

    async def sleep(delay: float) -> None:
        nonlocal elapsed
        delays.append(delay)
        elapsed += delay
        if len(delays) == 1:
            elapsed += 0.15

    monkeypatch.setattr(async_farm_utils, "time", SimpleNamespace(monotonic=lambda: elapsed))
    monkeypatch.setattr(async_farm_utils, "asyncio", SimpleNamespace(sleep=sleep))
    process = Mock()
    process.is_alive.return_value = True
    await async_farm_utils.await_processes_death([process], grace_s=1)
    assert delays == pytest.approx([0.2, 0.2, 0.2, 0.2, 0.05])
    assert elapsed == pytest.approx(1.0)

    process.is_alive.return_value = False
    await async_farm_utils.await_processes_death([process], grace_s=1)
    assert elapsed == pytest.approx(1.0)
