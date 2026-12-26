import inspect
from functools import partial

import pytest

from fast_app import deprecated


def test_deprecated_partial_runs_and_warns_once() -> None:
    original = partial(int, base=16)
    wrapped = deprecated("Use a parser.")(original)

    with pytest.warns(DeprecationWarning, match="partial.*Use a parser") as caught:
        assert wrapped("ff") == 255
    assert len(caught) == 1


@pytest.mark.asyncio
async def test_deprecated_async_instance_stays_async() -> None:
    class Loader:
        async def __call__(self) -> int:
            return 42

    wrapped = deprecated(Loader())
    assert inspect.iscoroutinefunction(wrapped)
    with pytest.warns(DeprecationWarning, match="Loader") as caught:
        assert await wrapped() == 42
    assert len(caught) == 1


def test_read_only_callable_keeps_deprecation_metadata_on_wrapper() -> None:
    class Parser:
        __slots__ = ()

        def __call__(self) -> int:
            return 7

    parse = deprecated("Use parse_v2.")(Parser())
    assert getattr(parse, "__deprecated__") == "Use parse_v2."
    with pytest.warns(DeprecationWarning, match="Parser") as caught:
        assert parse() == 7
    assert len(caught) == 1
