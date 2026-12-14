from typing import Annotated

import pytest
from pydantic import BaseModel, Field
from quart import Quart

from fast_app import validate_query
from fast_app.exceptions import UnprocessableEntityException


class Filters(BaseModel):
    ids: Annotated[list[int], Field(max_length=3)] | None = None


@pytest.mark.asyncio
async def test_optional_annotated_list_collects_all_query_values() -> None:
    app = Quart(__name__)
    async with app.test_request_context("/?ids=1,2&ids[]=3"):
        assert (await validate_query(Filters)).ids == [1, 2, 3]
    async with app.test_request_context("/"):
        assert (await validate_query(Filters)).ids is None
    async with app.test_request_context("/?ids=1,2,3,4"):
        with pytest.raises(UnprocessableEntityException) as exc:
            await validate_query(Filters)
        assert exc.value.dict()["data"][0]["type"] == "too_long"
