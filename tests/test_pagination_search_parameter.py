from unittest.mock import AsyncMock

import pytest
from quart import Quart

from fast_app import Model, Resource
from fast_app.core import api


class ItemResource(Resource):
    async def to_dict(self, data: Model) -> dict:
        return {}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("query", "term"),
    [
        ("search[]=blue&search[]=red", "blue"),
        ("search[]=blue&search=red", "red"),
        ("search=&search[]=blue", None),
        ("search[]=", None),
        ("page=1", None),
    ],
)
async def test_paginate_selects_the_same_search_value_as_validation(
    monkeypatch: pytest.MonkeyPatch, query: str, term: str | None,
) -> None:
    listing = AsyncMock(return_value=[])
    searching = AsyncMock(return_value={"meta": {}, "data": []})
    monkeypatch.setattr(Model, "count", AsyncMock(return_value=0))
    monkeypatch.setattr(Model, "find", listing)
    monkeypatch.setattr(Model, "search", searching)
    app = Quart(__name__)
    async with app.test_request_context(f"/?{query}"):
        await api.paginate(Model, ItemResource)
        if term is None:
            listing.assert_awaited_once()
            searching.assert_not_awaited()
        else:
            assert (await api.validate_query(api.SearchQuery)).search == term
            searching.assert_awaited_once()
            assert searching.await_args is not None
            assert searching.await_args.args[0] == term
            listing.assert_not_awaited()
