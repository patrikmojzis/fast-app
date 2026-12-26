from typing import assert_type

import pytest

from fast_app import deprecated


@pytest.mark.asyncio
async def test_deprecation_keeps_inferred_call_results() -> None:
    @deprecated
    def total(value: int, *, fee: int) -> int:
        return value + fee

    @deprecated("Use a new label")
    async def label(value: int) -> str:
        return str(value)

    @deprecated()
    class Example:
        pass

    with pytest.warns(DeprecationWarning):
        amount = assert_type(total(10, fee=2), int)
        assert assert_type(await label(amount), str) == "12"
        assert isinstance(assert_type(Example(), Example), Example)
