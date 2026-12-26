from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from fast_app.utils.callable_cache import WeakCallableResultCache


def test_clear_during_a_lookup_preserves_the_new_result() -> None:
    started = Event()
    finish = Event()

    def handler() -> None:
        pass

    def load(target: Callable[..., object]) -> str:
        if started.is_set():
            return "new"
        started.set()
        assert finish.wait(timeout=5)
        return "old"

    cache = WeakCallableResultCache(load)
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(cache.resolve, handler)
        try:
            assert started.wait(timeout=5)
            cache.cache_clear()
            assert cache.resolve(handler) == "new"
        finally:
            finish.set()
        assert first.result() == "old"

    assert cache.resolve(handler) == "new"
    assert cache.cache_info() == (1, 1, None, 1)
