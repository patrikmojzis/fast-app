from fast_app import Event, EventListener
from fast_app.application import Application


def test_editing_event_snapshot_keeps_registered_listeners() -> None:
    app = Application()
    provider = {Event: [EventListener]}
    app.configure_events(provider)
    try:
        snapshot = app.get_all_events()
        snapshot[Event].clear()
        assert app.get_listeners_for_event(Event) == [EventListener]
        assert provider[Event] == [EventListener]
    finally:
        app.reset()
