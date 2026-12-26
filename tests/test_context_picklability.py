import pickle

import pytest

from fast_app.core.context import ContextKey, _ContextStore


def test_context_pickling_example() -> None:
    store = _ContextStore()
    plain = object()
    store.set("plain", plain)
    assert pickle.dumps(plain)
    assert store.snapshot()["plain"] is plain

    def callback() -> None:
        pass

    with pytest.warns(RuntimeWarning, match="not picklable"):
        store.set("callback", callback)
    assert "callback" not in store.snapshot()

    with pytest.raises(TypeError, match="must be picklable"):
        store.set(ContextKey[object]("strict", require_picklable=True), callback)
