from typing import Any
from unittest.mock import AsyncMock

import pytest

from fast_app import Model


class Item(Model):
    code: str
    status: str | None = None

    @classmethod
    async def query_modifier(
        cls,
        query: dict[str, Any],
        function_name: str | None = None,
        model_name: str | None = None,
    ) -> dict[str, Any]:
        if function_name == "find_one":
            query["status"] = {"$ne": "retired"}
        return query


@pytest.mark.asyncio
@pytest.mark.parametrize("method", [Item.first_or_create, Item.update_or_create])
async def test_lookup_conditions_stay_out_of_new_records(
    monkeypatch: pytest.MonkeyPatch, method: Any
) -> None:
    lookup = AsyncMock(return_value=None)
    create = AsyncMock(return_value=Item(code="A"))
    monkeypatch.setattr(Item, "exec_find_one", lookup)
    monkeypatch.setattr(Item, "create", create)
    query = {"code": "A"}

    await method(query, {})

    lookup.assert_awaited_once_with({"code": "A", "status": {"$ne": "retired"}})
    create.assert_awaited_once_with({"code": "A"})
    assert query == {"code": "A"}
