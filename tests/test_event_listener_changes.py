from typing import Any

import pytest

from fast_app import Event, EventListener
from fast_app.application import Application
from fast_app.core import events


@pytest.mark.asyncio
@pytest.mark.parametrize("queued", [False, True])
async def test_removing_first_listener_does_not_skip_the_next(
    monkeypatch: pytest.MonkeyPatch, queued: bool,
) -> None:
    calls: list[str] = []

    class First(EventListener):
        async def handle(self, event: Event) -> None:
            calls.append("first")
            listeners.remove(First)

    class Second(EventListener):
        async def handle(self, event: Event) -> None:
            calls.append("second")

    listeners: list[type[EventListener]] = [First, Second]

    async def run_inline(callback: Any, *args: Any) -> None:
        await callback(*args)

    monkeypatch.setattr(events, "queue", run_inline)
    app = Application()
    monkeypatch.setattr(app, "_event_registry", {Event: listeners})
    monkeypatch.setattr(app, "_are_events_configured", True)
    dispatch = events.dispatch if queued else events.dispatch_now
    await dispatch(Event())
    await dispatch(Event())
    assert calls == ["first", "second", "second"]
