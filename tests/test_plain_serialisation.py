from datetime import datetime

from bson import ObjectId

from fast_app.application import Application
from fast_app.utils.serialisation import serialise


def test_plain_values_observe_later_registrations_and_removal() -> None:
    app = Application()
    original = app.get_serialisers()
    key = ObjectId()
    stamp = datetime(2025, 6, 1)
    data = {"rows": [1, True, None, key, stamp]}
    expected = {"rows": [1, True, None, str(key), stamp.isoformat()]}
    try:
        app.configure_serialisers({})
        assert serialise(data) == expected
        app.configure_serialisers({int: str, bool: lambda value: "bool"})
        assert serialise(data) == {"rows": ["1", "True", None, str(key), stamp.isoformat()]}
        app.configure_serialisers({})
        assert serialise(data) == expected
    finally:
        app.configure_serialisers(original)
