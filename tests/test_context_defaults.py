from fast_app.core.context import ContextKey, _ContextStore


def test_context_fallback_is_used_only_for_unset_keys() -> None:
    store = _ContextStore()
    key = store.define(ContextKey[int]("count", default=42))
    assert store.get(key) == 42
    assert store.get("count") == 42
    assert store.get(key, 0) == 0
    assert store.get("count", 0) == 0

    store.set(key, 0)
    assert store.get(key, 1) == 0
    store.set("count", None)
    assert store.get("count", 1) is None
