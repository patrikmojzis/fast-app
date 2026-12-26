import pytest
from pydantic import BaseModel
from quart import Quart, g

from fast_app import validate_query, validate_request
from fast_app.exceptions.http_exceptions import UnprocessableEntityException


class Patch(BaseModel):
    title: str | None = None
    amount: int = 1


@pytest.mark.asyncio
async def test_partial_body_distinguishes_explicit_null_from_omission() -> None:
    app = Quart(__name__)
    async with app.test_request_context("/", method="PATCH", json={"title": None}):
        body = await validate_request(Patch, partial=True)
        assert body.amount == 1
        assert body.model_dump(exclude_unset=True) == g.validated == {"title": None}


@pytest.mark.asyncio
async def test_partial_query_preserves_zero() -> None:
    app = Quart(__name__)
    async with app.test_request_context("/?amount=0"):
        query = await validate_query(Patch, partial=True)
        assert query.title is None
        assert query.model_dump(exclude_unset=True) == g.validated_query == {"amount": 0}


@pytest.mark.asyncio
async def test_partial_still_checks_required_fields() -> None:
    class Required(BaseModel):
        title: str

    app = Quart(__name__)
    async with app.test_request_context("/", method="PATCH", json={}):
        with pytest.raises(UnprocessableEntityException):
            await validate_request(Required, partial=True)
        with pytest.raises(UnprocessableEntityException):
            await validate_query(Required, partial=True)
