from fast_app.core.context import ContextKey, _ContextStore


def test_reading_a_string_key_first_keeps_the_later_typed_default() -> None:
    store = _ContextStore()
    assert store.get("offset") is None
    key = store.define(ContextKey[int]("offset", default=0))

    assert store.get(key) == store.get("offset") == 0
    assert store.snapshot() == {"offset": 0}
    assert store.snapshot(include_defaults=False) == {}
    store.set(key, 3)
    store.clear("offset")
    assert store.get(key) == 0


def test_late_default_does_not_replace_an_installed_value_or_an_earlier_default() -> None:
    store = _ContextStore()
    store.install({"language": "fr"})
    key = store.define(ContextKey[str]("language", default="en"))
    store.define(ContextKey[str]("language", default="de"))
    assert store.get(key) == "fr"
    store.clear("language")
    assert store.get(key) == "en"
