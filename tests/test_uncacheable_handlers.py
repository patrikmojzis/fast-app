from collections.abc import Callable
from functools import wraps

import pytest

from fast_app.utils.callable_cache import WeakCallableResultCache


class Unhashable:
    def __eq__(self, other: object) -> bool:
        return self is other

    def __call__(self) -> int:
        return 1


class Slotted:
    __slots__ = ()

    def __call__(self) -> int:
        return 2


@pytest.mark.parametrize("target", [Unhashable(), Slotted()])
def test_uncached_metadata_still_uses_the_unwrapped_handler(target: Callable[[], int]) -> None:
    @wraps(target)
    def decorated() -> int:
        return target()

    cache = WeakCallableResultCache(lambda handler: handler is target)
    assert cache.resolve(decorated)
    assert cache.resolve(decorated)
    assert cache.cache_info().currsize == 0

    direct = WeakCallableResultCache(lambda handler: handler is decorated, unwrap_callables=False)
    assert direct.resolve(decorated)
    assert direct.cache_info().currsize == 1
