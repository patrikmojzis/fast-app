from collections.abc import Callable
from typing import assert_type

from fast_app.utils.callable_cache import weak_callable_cache


def test_cached_loader_retains_result_and_management_types() -> None:
    @weak_callable_cache()
    def describe(target: Callable[..., object]) -> tuple[str, int]:
        return target.__name__, 1

    def example() -> None:
        pass

    result = assert_type(describe(example), tuple[str, int])
    assert result == ("example", 1)
    assert assert_type(describe.cache_info().misses, int) == 1
    describe.cache_clear()
    assert describe.cache_info().currsize == 0
