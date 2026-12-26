from typing import get_type_hints

from fast_app import Event, EventListener, dispatch, dispatch_now
from fast_app.application import Application
from fast_app.boot import boot
from fast_app.utils.autodiscovery.event_autodiscovery import autodiscover_events
from fast_app.utils.event_utils import process_event_listener


def test_event_hooks_and_dispatch_annotations_resolve() -> None:
    for func in (EventListener.handle, dispatch, dispatch_now):
        assert get_type_hints(func)["event"] is Event
    assert get_type_hints(process_event_listener)["event_instance"] is Event


def test_event_registry_annotations_resolve() -> None:
    app = Application()
    registry = get_type_hints(app.configure_events)["events"]
    assert get_type_hints(app.get_all_events)["return"] == registry
    assert get_type_hints(boot)["events"] == registry | None
    assert get_type_hints(autodiscover_events)["return"] == registry | None
