from unittest.mock import AsyncMock

import pytest

from fast_app import Model
from fast_app.decorators import register_search_relation


@pytest.mark.asyncio
@pytest.mark.parametrize(("term", "join"), [("", False), ("a - ", False), ("7", True), ("ab", True)])
async def test_search_skips_unfiltered_joins_and_preserves_scope_hooks(
    term: str, join: bool, monkeypatch: pytest.MonkeyPatch,
) -> None:
    @register_search_relation("book_id", "Book", ["label"])
    class Note(Model):
        title: str

    aggregate = AsyncMock(return_value=[])
    modifier = AsyncMock(side_effect=[{"active": True}, {"published": True}])
    monkeypatch.setattr(Note, "aggregate", aggregate)
    monkeypatch.setattr(Note, "query_modifier", modifier)

    await Note.search(term, base_filter={"public": True})

    assert [call.args[2] for call in modifier.await_args_list] == ["note", "book"]
    assert aggregate.await_args is not None
    pipeline = aggregate.await_args.args[0]
    assert any("$unionWith" in stage for stage in pipeline) is join
    if not join:
        assert pipeline[0] == {"$match": {"$and": [{"active": True}, {"public": True}]}}
