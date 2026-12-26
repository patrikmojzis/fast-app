import asyncio

import pytest

from fast_app import Event, EventListener, dispatch, dispatch_now
from fast_app.application import Application


@pytest.mark.asyncio
async def test_sync_queue_dispatch_and_dispatch_now_completion(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUEUE_DRIVER", "sync")
    started = asyncio.Event()
    release = asyncio.Event()
    finished = asyncio.Event()

    class Listener(EventListener):
        async def handle(self, event: Event) -> None:
            started.set()
            await release.wait()
            finished.set()

    app = Application()
    monkeypatch.setattr(app, "_event_registry", {Event: [Listener]})
    monkeypatch.setattr(app, "_are_events_configured", True)

    await asyncio.wait_for(dispatch(Event()), timeout=1)
    await asyncio.wait_for(started.wait(), timeout=1)
    assert not finished.is_set()
    release.set()
    await asyncio.wait_for(finished.wait(), timeout=1)

    finished.clear()
    await dispatch_now(Event())
    assert finished.is_set()
