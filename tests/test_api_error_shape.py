import pytest
from pydantic import BaseModel, Field
from quart import Quart

from fast_app import validate_query, validate_request
from fast_app.exceptions.http_exceptions import UnprocessableEntityException


class Page(BaseModel):
    limit: int = Field(gt=0)
    ids: list[int]
    category: str


@pytest.mark.asyncio
@pytest.mark.parametrize("body", [False, True])
async def test_validation_retains_only_public_error_fields(body: bool) -> None:
    app = Quart(__name__)
    if body:
        context = app.test_request_context("/", method="POST", json={"limit": 0, "ids": [1, "bad"]})
    else:
        context = app.test_request_context("/?limit=0&ids=1,bad")
    async with context:
        with pytest.raises(UnprocessableEntityException) as exc:
            if body:
                await validate_request(Page)
            else:
                await validate_query(Page)

    assert exc.value.status_code == 422
    errors = exc.value.dict()["data"]
    assert [error["loc"] for error in errors] == [("limit",), ("ids", 1), ("category",)]
    assert [error["type"] for error in errors] == ["greater_than", "int_parsing", "missing"]
    assert all(set(error) == {"type", "loc", "msg"} and error["msg"] for error in errors)
