import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm import worker


@pytest.mark.asyncio
async def test_loop_failure_stops_siblings_before_disconnect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    instance = worker.AsyncFarmWorker()
    connection = AsyncMock()
    monkeypatch.setattr(worker.aio_pika, "connect_robust", AsyncMock(return_value=connection))
    monkeypatch.setattr(asyncio.get_running_loop(), "add_signal_handler", Mock())
    monkeypatch.setattr(instance, "setup_control", AsyncMock())
    monkeypatch.setattr(instance, "setup_job_listener", AsyncMock())
    release = asyncio.Event()
    events: list[str] = []

    async def blocked() -> None:
        try:
            await release.wait()
        finally:
            events.append("stopped")

    async def fail() -> None:
        await asyncio.sleep(0)
        raise RuntimeError("drain failed")

    connection.close.side_effect = lambda: events.append("closed")
    monkeypatch.setattr(instance, "heartbeat_loop", blocked)
    monkeypatch.setattr(instance, "keep_alive_loop", fail)
    monkeypatch.setattr(instance, "supervisor_watchdog_loop", blocked)

    try:
        with pytest.raises(RuntimeError, match="drain failed"):
            await instance.start()
        assert events == ["stopped", "stopped", "closed"]
    finally:
        release.set()
        await asyncio.sleep(0)
