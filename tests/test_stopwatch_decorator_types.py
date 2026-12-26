import logging
from typing import assert_type

import pytest

from fast_app.decorators.stopwatch_decorator import stopwatch


@pytest.mark.asyncio
async def test_timing_preserves_return_types() -> None:
    @stopwatch
    def add(number: int, *, delta: int) -> int:
        return number + delta

    @stopwatch(logger=logging.getLogger(__name__))
    async def label(value: int) -> str:
        return str(value)

    result = assert_type(add(4, delta=2), int)
    assert assert_type(await label(result), str) == "6"
