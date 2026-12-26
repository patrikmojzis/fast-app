import pytest
from pydantic import create_model
from quart import Quart

from fast_app.core.api import get_query, validate_query


@pytest.mark.asyncio
async def test_rebuilt_query_does_not_keep_an_unresolved_field_shape() -> None:
    filters = create_model("Filters", ids=("LateList", ...))
    initially_complete = filters.__pydantic_complete__
    assert not initially_complete
    app = Quart(__name__)
    async with app.test_request_context("/?ids=1&ids=2&ids[]=3"):
        assert get_query(filters) == {"ids": "1"}

    filters.model_rebuild(_types_namespace={"LateList": list[int]})
    assert filters.__pydantic_complete__
    async with app.test_request_context("/?ids=1&ids=2&ids[]=3"):
        assert get_query(filters) == {"ids": ["1", "2", "3"]}
        result = await validate_query(filters)
        assert result.model_dump() == {"ids": [1, 2, 3]}
