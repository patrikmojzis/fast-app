from typing import Any

import pytest

from fast_app import Index, Model
from fast_app.utils.index_manager import apply_index_sync_plan, build_index_sync_plan
from tests.test_index_manager import FakeCollection, FakeDb


class Article(Model):
    indexes = [
        Index([("group", 1), ("title", "text"), ("body", "text"), ("date", -1)], "search"),
        Index([("code", 1)], "code", collation={"locale": "simple"}),
    ]


def search_index() -> dict[str, Any]:
    return {
        "name": "search",
        "key": {"group": 1, "_fts": "text", "_ftsx": 1, "date": -1},
        "weights": {"body": 1, "title": 1},
        "default_language": "english",
        "language_override": "language",
        "textIndexVersion": 3,
    }


@pytest.mark.asyncio
async def test_second_sync_does_not_rebuild_matching_indexes() -> None:
    collection = FakeCollection([search_index(), {"name": "code", "key": {"code": 1}}])
    db = FakeDb(article=collection)
    plan = await build_index_sync_plan(db, [Article])
    assert plan.collections[0].unchanged == ["code", "search"]
    await apply_index_sync_plan(db, plan)
    assert collection.created == []
    assert collection.dropped == []
    assert collection.indexes[0] == search_index()


@pytest.mark.asyncio
@pytest.mark.parametrize("change", [
    {"weights": {"body": 2, "title": 1}},
    {"weights": {"body": 1, "name": 1}},
    {"default_language": "german"},
    {"language_override": "lang"},
    {"key": {"group": -1, "_fts": "text", "_ftsx": 1, "date": -1}},
    {"key": {"group": 1, "_fts": "text", "_ftsx": 1, "date": 1}},
    {"hidden": True},
])
async def test_index_differences_still_require_a_change(change: dict[str, Any]) -> None:
    db = FakeDb(article=FakeCollection([
        {**search_index(), **change},
        {"name": "code", "key": {"code": 1}, "collation": {"locale": "en"}},
    ]))
    plan = await build_index_sync_plan(db, [Article])
    assert [index.name for index, _ in plan.collections[0].changed] == ["code", "search"]
