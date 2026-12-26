from unittest.mock import AsyncMock

import pytest

from fast_app import Model
from fast_app.decorators import register_search_relation


@pytest.mark.asyncio
@pytest.mark.parametrize("fields", [None, [], ["title"]])
async def test_search_deduplicates_only_when_combining_sources(
    monkeypatch: pytest.MonkeyPatch, fields: list[str] | None,
) -> None:
    class Item(Model):
        name: str

    if fields is not None:
        register_search_relation("book_id", "Book", fields)(Item)
    aggregate = AsyncMock(return_value=[])
    monkeypatch.setattr(Item, "aggregate", aggregate)
    await Item.search("story", sort=[("name", 1)], base_filter={"active": True})

    assert aggregate.await_args is not None
    pipeline = aggregate.await_args.args[0]
    assert pipeline[0]["$match"]["$and"][0] == {"active": True}
    assert pipeline[-2] == {"$sort": {"name": 1}}
    assert "$facet" in pipeline[-1]
    if fields:
        assert "$unionWith" in pipeline[1]
        assert pipeline[2]["$group"]["_id"] == "$_id"
        assert "$replaceRoot" in pipeline[3]
    else:
        assert len(pipeline) == 3
