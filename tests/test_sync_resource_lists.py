import asyncio
import warnings
from typing import Any

import pytest

from fast_app import Model, Resource


@pytest.mark.asyncio
async def test_sync_row_failure_does_not_leave_unawaited_wrappers() -> None:
    first, second = Model(), Model()

    class Rows(Resource):
        def to_dict(self, data: Model) -> Any:
            if data is second:
                raise ValueError("invalid row")
            return {"value": 1}

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", RuntimeWarning)
        with pytest.raises(ValueError, match="invalid row"):
            await Rows([first, second]).dump()
    assert not [w for w in caught if "was never awaited" in str(w.message)]


@pytest.mark.asyncio
async def test_mixed_rows_still_resolve_awaitables_in_order() -> None:
    first, second = Model(), Model()

    class Rows(Resource):
        def to_dict(self, data: Model) -> Any:
            if data is first:
                return asyncio.sleep(0, result={"value": 1})
            return {"value": asyncio.sleep(0, result=2)}

    assert await Rows([first, second]).dump() == [{"value": 1}, {"value": 2}]
