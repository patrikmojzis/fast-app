from decimal import Decimal

from fast_app import Event, EventListener
from fast_app.application import Application
from fast_app.utils.serialisation import serialise


def test_reset_clears_custom_serialisers() -> None:
    app = Application()
    value = Decimal("1.50")
    app.configure_serialisers({Decimal: str})
    assert serialise(value) == "1.50"

    app.reset()

    assert serialise(value) is value


def test_reset_preserves_the_event_provider_mapping() -> None:
    app = Application()
    events = {Event: [EventListener]}
    app.configure_events(events)

    app.reset()

    assert app.get_all_events() == {}
    assert events == {Event: [EventListener]}


def test_serialise_calls_a_false_valued_handler() -> None:
    class Formatter:
        def __len__(self) -> int:
            return 0

        def __call__(self, value: Decimal) -> str:
            return f"{value:.2f}"

    app = Application()
    previous = app.get_serialisers()
    try:
        app.configure_serialisers({Decimal: Formatter()})
        assert serialise({"price": Decimal("1.5")}) == {"price": "1.50"}
    finally:
        app.configure_serialisers(previous)
