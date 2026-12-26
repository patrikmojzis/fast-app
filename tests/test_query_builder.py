from typing import Any, assert_type
from unittest.mock import AsyncMock

import pytest

from fast_app import Model
from fast_app.utils.query_builder import QueryBuilder


class Item(Model):
    name: str
    active: bool

    @classmethod
    def scope_named(cls, query: dict[str, Any], name: str) -> dict[str, Any]:
        return {**query, "name": name}

    @classmethod
    async def scope_active(cls, query: dict[str, Any]) -> dict[str, Any]:
        return {"active": True}

    @classmethod
    async def exec_find(
        cls, query: dict[str, Any], **kwargs: Any
    ) -> list[dict[str, Any]]:
        return [query]

    @classmethod
    async def exec_find_one(
        cls, query: dict[str, Any], **kwargs: Any
    ) -> dict[str, Any]:
        return query

    @classmethod
    async def exec_count(cls, query: dict[str, Any], **kwargs: Any) -> int:
        return 1 if query["active"] else 0


@pytest.mark.asyncio
async def test_scoped_queries_preserve_the_model_type() -> None:
    query = Item.scope().named("Pencil").active().sort(("name", 1)).skip(0).limit(1)

    rows = await query.find()
    first = await query.find_one()
    total = await query.count()

    assert_type(query, QueryBuilder[Item])
    assert_type(rows, list[Item])
    assert_type(first, Item | None)
    assert_type(total, int)
    assert [(row.name, row.active) for row in rows] == [("Pencil", True)]
    assert first is not None and first.name == "Pencil"
    assert total == 1


@pytest.mark.asyncio
async def test_query_modifiers_do_not_rewrite_a_reusable_scope() -> None:
    class LabelledItem(Item):
        @classmethod
        async def query_modifier(
            cls,
            query: dict[str, Any],
            function_name: str | None = None,
            model_name: str | None = None,
        ) -> dict[str, Any]:
            query["name"] = query.pop("label")
            return query

    filters = {"label": "Pencil", "active": True}
    query = LabelledItem.scope(filters)

    assert [row.name for row in await query.find()] == ["Pencil"]
    first = await query.find_one()
    assert first is not None and first.name == "Pencil"
    assert await query.count() == 1
    assert filters == query.query == {"label": "Pencil", "active": True}


@pytest.mark.asyncio
async def test_async_scope_does_not_change_other_queries_using_the_same_filter() -> None:
    filters = {"name": "Pencil"}
    active = Item.scope(filters).active()
    original = Item.scope(filters)

    assert await active.count() == 1
    assert active.query == {"name": "Pencil", "active": True}
    assert original.query == filters == {"name": "Pencil"}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (("name", -1), (("name", -1),)),
        (([("active", -1), ("name", 1)],), (("active", -1), ("name", 1))),
        ((("active", -1), ("name", 1)), (("active", -1), ("name", 1))),
        (("name", "active"), ("name", "active")),
    ],
)
async def test_scope_sort_preserves_field_direction_pairs(
    monkeypatch: pytest.MonkeyPatch, args: tuple[Any, ...], expected: tuple[Any, ...]
) -> None:
    find = AsyncMock(return_value=[])
    find_one = AsyncMock(return_value=None)
    monkeypatch.setattr(Item, "exec_find", find)
    monkeypatch.setattr(Item, "exec_find_one", find_one)

    scope = Item.scope().sort(*args)
    await scope.find()
    await scope.find_one()

    find.assert_awaited_once_with({}, sort=expected)
    find_one.assert_awaited_once_with({}, sort=expected)
