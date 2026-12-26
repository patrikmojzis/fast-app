from datetime import datetime

from bson import ObjectId

from fast_app.application import Application
from fast_app.utils.serialisation import serialise


def test_serialisers_use_the_first_matching_registration() -> None:
    class Label(str):
        pass

    app = Application()
    previous = app.get_serialisers()
    value = Label("Hello")
    try:
        app.configure_serialisers({str: str.lower, Label: str.upper})
        assert serialise([value]) == ["hello"]
        app.configure_serialisers({Label: str.upper, str: str.lower})
        assert serialise([value]) == ["HELLO"]

        key = ObjectId()
        date = datetime(2026, 1, 2)
        app.configure_serialisers({object: repr})
        assert serialise(key) == str(key)
        assert serialise(date) == date.isoformat()
    finally:
        app.configure_serialisers(previous)
