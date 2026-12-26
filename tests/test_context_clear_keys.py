from fast_app.core.context import ContextKey, _ContextStore


def test_clear_accepts_typed_and_string_keys_together() -> None:
    store = _ContextStore()
    page = store.define(ContextKey[int]("page", default=1))
    title = store.define(ContextKey[str]("title"))
    store.set(page, 4)
    store.set(title, "Current")
    store.set("other", "kept")

    store.clear(page, "title")

    assert store.get(page) == 1
    assert store.get(title) is None
    assert store.get("other") == "kept"
    store.clear()
    assert store.get("other") is None
