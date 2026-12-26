import pytest
from pydantic import AliasChoices, BaseModel, ConfigDict, Field
from quart import Quart, g

from fast_app import validate_query


class Filter(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    page_size: int = Field(alias="pageSize")
    item_ids: list[int] | None = Field(default=None, validation_alias="itemIds")


@pytest.mark.asyncio
async def test_query_accepts_pydantic_aliases_for_lists_and_scalars() -> None:
    app = Quart(__name__)
    async with app.test_request_context("/?pageSize=2&itemIds=1,2&itemIds[]=3"):
        params = await validate_query(Filter)
        assert params.page_size == 2
        assert params.item_ids == [1, 2, 3]
        assert g.validated_query == {"page_size": 2, "item_ids": [1, 2, 3]}


@pytest.mark.asyncio
async def test_query_prefers_alias_and_keeps_field_name_fallback() -> None:
    app = Quart(__name__)
    async with app.test_request_context("/?page_size=4&pageSize=8&item_ids=6"):
        params = await validate_query(Filter)
        assert params.page_size == 8
        assert params.item_ids == [6]


@pytest.mark.asyncio
async def test_query_checks_alias_choices_in_declaration_order() -> None:
    class Options(BaseModel):
        size: int = Field(validation_alias=AliasChoices("limit", "pageSize"))
        ids: list[int] = Field(validation_alias=AliasChoices("items", "itemIds"))

    app = Quart(__name__)
    async with app.test_request_context("/?pageSize=2&itemIds=1,2&itemIds[]=3"):
        options = await validate_query(Options)
        assert options.size == 2
        assert options.ids == [1, 2, 3]
        assert g.validated_query == {"size": 2, "ids": [1, 2, 3]}

    async with app.test_request_context("/?pageSize=2&limit=5&itemIds=1&items[]=4"):
        options = await validate_query(Options)
        assert options.size == 5
        assert options.ids == [4]
