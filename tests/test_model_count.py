from typing import Any
from unittest.mock import AsyncMock

import pytest

from fast_app import Model


class CountedItem(Model):
    @classmethod
    async def query_modifier(
        cls,
        query: dict[str, Any],
        function_name: str | None = None,
        model_name: str | None = None,
    ) -> dict[str, Any]:
        assert function_name == "count"
        query["active"] = True
        return query


@pytest.mark.asyncio
async def test_count_provides_a_filter_to_the_modifier(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    count = AsyncMock(return_value=4)
    monkeypatch.setattr(CountedItem, "exec_count", count)

    assert await CountedItem.count() == 4
    count.assert_awaited_once_with({"active": True})

    await CountedItem.count({"category": "book"}, limit=2)
    count.assert_awaited_with({"category": "book", "active": True}, limit=2)


@pytest.mark.asyncio
@pytest.mark.parametrize("matches", [0, 1])
async def test_exists_stops_at_the_first_scoped_match(
    matches: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    count = AsyncMock(return_value=matches)
    monkeypatch.setattr(CountedItem, "exec_count", count)

    assert await CountedItem.exists({"category": "book"}) is bool(matches)
    count.assert_awaited_once_with({"category": "book", "active": True}, limit=1)
